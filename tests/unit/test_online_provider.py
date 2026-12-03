from __future__ import annotations

import base64
import json
from urllib.request import Request

import pytest

from rabu.config import ProviderConfig
from rabu.domain.models import AnalysisRequest
from rabu.providers.online import OnlineProvider, ProviderError


def test_online_provider_sends_redacted_bytes_and_parses_response() -> None:
    captured: dict[str, object] = {}

    def transport(request: Request, timeout: float) -> bytes:
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["auth"] = request.get_header("Authorization")
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return json.dumps(
            {
                "mode": "bug",
                "title": "Inspect the condition",
                "summary": "The condition differs from the goal.",
                "hints": [
                    {"level": level, "title": f"Hint {level}", "text": "Check it."}
                    for level in range(1, 5)
                ],
            }
        ).encode()

    provider = OnlineProvider(
        ProviderConfig("https://provider.test/analyze", "secret", 4.5), transport
    )
    response = provider.analyze(AnalysisRequest(b"redacted", source="screen"))

    assert response.title == "Inspect the condition"
    assert captured == {
        "url": "https://provider.test/analyze",
        "timeout": 4.5,
        "auth": "Bearer secret",
        "body": {
            "source": "screen",
            "image_base64": base64.b64encode(b"redacted").decode("ascii"),
        },
    }


def test_online_provider_rejects_invalid_response() -> None:
    provider = OnlineProvider(ProviderConfig("https://provider.test"), lambda *_: b"{}")

    with pytest.raises(ProviderError, match="invalid analysis response"):
        provider.analyze(AnalysisRequest(b"image"))


def test_online_provider_wraps_transport_failure() -> None:
    def transport(*_: object) -> bytes:
        raise TimeoutError("slow")

    provider = OnlineProvider(ProviderConfig("https://provider.test"), transport)

    with pytest.raises(ProviderError, match="request failed"):
        provider.analyze(AnalysisRequest(b"image"))
