from __future__ import annotations

import base64
import json
from io import BytesIO
from urllib.error import HTTPError
from urllib.request import Request

import pytest

from rabu.domain.models import AnalysisRequest
from rabu.features.settings.config import ProviderConfig
from rabu.providers.online import RESPONSE_SCHEMA, OnlineProvider, ProviderError


def test_transient_retries_share_one_budget(monkeypatch):
    clock = 0.0
    budgets = []

    def advance(seconds):
        nonlocal clock
        clock += seconds

    def unavailable(request, timeout):
        budgets.append(timeout)
        advance(2)
        raise HTTPError(request.full_url, 503, "unavailable", {}, None)

    monkeypatch.setattr("rabu.providers.online.time.monotonic", lambda: clock)
    provider = OnlineProvider(
        ProviderConfig("https://example.test/generateContent", "test", 6),
        unavailable,
        backoff_seconds=1,
        sleeper=advance,
    )
    with pytest.raises(ProviderError, match="budget exhausted"):
        provider.analyze(AnalysisRequest(b"BMtest"))
    assert budgets == [6, 3]
    assert clock == 5


def test_online_provider_sends_redacted_bytes_and_parses_response() -> None:
    captured: dict[str, object] = {}

    def transport(request: Request, timeout: float) -> bytes:
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["auth"] = request.get_header("X-goog-api-key")
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return json.dumps(
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "mode": "bug",
                                            "title": "Inspect the condition",
                                            "summary": "The condition differs from the goal.",
                                            "hints": [
                                                {
                                                    "level": level,
                                                    "title": f"Hint {level}",
                                                    "text": "Check it.",
                                                }
                                                for level in range(1, 5)
                                            ],
                                            "steps": [],
                                            "ignored_features": [],
                                            "highlight_target": None,
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ]
            }
        ).encode()

    provider = OnlineProvider(
        ProviderConfig("https://provider.test/analyze", "secret", 4.5), transport
    )
    image = b"\x89PNG\r\n\x1a\nredacted"
    response = provider.analyze(
        AnalysisRequest(image, source="screen", goal="Find my syntax error")
    )

    assert response.title == "Inspect the condition"
    assert "Find my syntax error" in captured["body"]["contents"][0]["parts"][0]["text"]
    assert captured["url"] == "https://provider.test/analyze"
    assert captured["timeout"] == 4.5
    assert captured["auth"] == "secret"
    assert captured["body"]["contents"][0]["parts"][1]["inlineData"]["data"] == base64.b64encode(
        image
    ).decode("ascii")
    assert captured["body"]["contents"][0]["parts"][1]["inlineData"]["mimeType"] == "image/png"
    assert "responseSchema" in captured["body"]["generationConfig"]
    assert captured["body"]["generationConfig"]["responseSchema"] == RESPONSE_SCHEMA


def test_online_provider_rejects_invalid_response() -> None:
    provider = OnlineProvider(ProviderConfig("https://provider.test", "secret"), lambda *_: b"{}")

    with pytest.raises(ProviderError, match="invalid analysis response"):
        provider.analyze(AnalysisRequest(b"\x89PNG\r\n\x1a\nimage"))


def test_online_provider_wraps_transport_failure() -> None:
    def transport(*_: object) -> bytes:
        raise TimeoutError("slow")

    provider = OnlineProvider(ProviderConfig("https://provider.test", "secret"), transport)

    with pytest.raises(ProviderError, match="request failed: slow"):
        provider.analyze(AnalysisRequest(b"\x89PNG\r\n\x1a\nimage"))


def test_online_provider_surfaces_safe_gemini_http_detail() -> None:
    def transport(*_: object) -> bytes:
        raise HTTPError(
            "https://provider.test",
            400,
            "Bad Request",
            {},
            BytesIO(b'{"error":{"message":"model is unavailable"}}'),
        )

    provider = OnlineProvider(
        ProviderConfig("https://provider.test", "secret"), transport, max_retries=0
    )

    with pytest.raises(ProviderError, match="HTTP 400.*model is unavailable"):
        provider.analyze(AnalysisRequest(b"\x89PNG\r\n\x1a\nimage"))


def test_online_provider_supports_openai_compatible_and_localhost_endpoints() -> None:
    captured: dict[str, object] = {}

    def transport(request: Request, _timeout: float) -> bytes:
        captured["auth"] = request.get_header("Authorization")
        captured["body"] = json.loads((request.data or b"{}").decode("utf-8"))  # type: ignore[union-attr]
        return json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "mode": "bug",
                                    "title": "Check condition",
                                    "summary": "Review branch.",
                                    "hints": [
                                        {"level": level, "title": f"H{level}", "text": "Look here."}
                                        for level in range(1, 5)
                                    ],
                                    "steps": [],
                                    "ignored_features": [],
                                    "highlight_target": None,
                                }
                            )
                        }
                    }
                ]
            }
        ).encode("utf-8")

    provider = OnlineProvider(
        ProviderConfig(
            "http://localhost:11434/v1/chat/completions",
            api_key=None,
            model="qwen2.5vl:3b",
        ),
        transport,
    )
    response = provider.analyze(AnalysisRequest(b"\x89PNG\r\n\x1a\nimage"))

    assert response.title == "Check condition"
    assert captured["auth"] is None
    body = captured["body"]
    assert isinstance(body, dict)
    schema = body["response_format"]["json_schema"]["schema"]
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert schema["properties"]["highlight_target"]["type"] == ["object", "null"]
    step = schema["properties"]["steps"]["items"]
    assert set(step["required"]) == set(step["properties"])
    assert RESPONSE_SCHEMA["type"] == "OBJECT"
    assert body["model"] == "qwen2.5vl:3b"
    assert body["messages"][0]["content"][1]["image_url"]["url"].startswith(
        "data:image/png;base64,"
    )


def test_online_provider_retries_503_and_uses_fallback_endpoint() -> None:
    calls: list[str] = []

    def transport(request: Request, _timeout: float) -> bytes:
        calls.append(request.full_url)
        if "primary" in request.full_url:
            raise HTTPError(
                request.full_url,
                503,
                "Service Unavailable",
                {},  # type: ignore[arg-type]
                BytesIO(b'{"error":{"message":"high demand"}}'),
            )
        return json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "mode": "bug",
                                    "title": "Fallback worked",
                                    "summary": "Switched cleanly.",
                                    "hints": [
                                        {"level": level, "title": f"H{level}", "text": "Check."}
                                        for level in range(1, 5)
                                    ],
                                    "steps": [],
                                    "ignored_features": [],
                                    "highlight_target": None,
                                }
                            )
                        }
                    }
                ]
            }
        ).encode("utf-8")

    provider = OnlineProvider(
        ProviderConfig(
            "https://primary.test/generateContent",
            api_key="primary-key",
            fallback_endpoint="https://fallback.test/openai/v1/chat/completions",
            fallback_api_key="fallback-key",
            fallback_model="llama-4-scout",
        ),
        transport,
        max_retries=1,
        backoff_seconds=0.0,
    )
    response = provider.analyze(AnalysisRequest(b"\x89PNG\r\n\x1a\nimage"))

    assert provider.used_fallback
    assert response.title == "Fallback worked"
    assert calls == [
        "https://primary.test/generateContent",
        "https://primary.test/generateContent",
        "https://fallback.test/openai/v1/chat/completions",
    ]


def test_online_provider_reports_primary_and_fallback_failures() -> None:
    def transport(request: Request, _timeout: float) -> bytes:
        raise TimeoutError("slow")

    provider = OnlineProvider(
        ProviderConfig(
            "https://primary.test/generateContent",
            api_key="primary-key",
            fallback_endpoint="http://localhost:11434/v1/chat/completions",
            fallback_model="qwen2.5vl:3b",
        ),
        transport,
        max_retries=0,
    )

    with pytest.raises(ProviderError, match="primary.test.*localhost:11434"):
        provider.analyze(AnalysisRequest(b"\x89PNG\r\n\x1a\nimage"))


def test_http_errors_never_display_arbitrary_response_text() -> None:
    def transport(*_: object) -> bytes:
        raise HTTPError(
            "https://provider.test",
            400,
            "Bad Request",
            {},
            BytesIO(b'{"error":{"message":"sensitive input from user"}}'),
        )

    provider = OnlineProvider(ProviderConfig("https://provider.test", "secret"), transport)
    with pytest.raises(ProviderError, match="HTTP 400") as error:
        provider.analyze(AnalysisRequest(b"\x89PNG\r\n\x1a\nimage"))
    assert "sensitive" not in str(error.value)
