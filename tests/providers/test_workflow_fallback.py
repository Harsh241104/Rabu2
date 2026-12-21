"""Local companion checks. No external requests or screen capture."""

import json

import pytest

from rabu.domain.models import AnalysisRequest
from rabu.features.settings.config import ProviderConfig
from rabu.providers.online import RESPONSE_SCHEMA, OnlineProvider, ProviderError


def test_workflow_fallback_uses_strict_schema_and_rejects_wrong_mode():
    calls = []

    def transport(req, timeout):
        calls.append(req.full_url)
        if len(calls) == 1:
            raise TimeoutError()
        assert req.get_header("X-goog-api-key") is None
        props = json.loads(req.data)["format"]["properties"]
        assert props["mode"]["enum"] == ["workflow"]
        assert props["steps"]["minItems"] == props["steps"]["maxItems"] == 10
        return json.dumps({"message": {"content": json.dumps({"mode": "bug"})}}).encode()

    provider = OnlineProvider(
        ProviderConfig(
            "https://provider.invalid/generateContent",
            "test",
            fallback_endpoint="http://localhost:11434/api/chat",
            fallback_model="example",
        ),
        transport,
    )
    with pytest.raises(ProviderError, match="Requested a roadmap"):
        provider.analyze(AnalysisRequest(b"BMsynthetic", goal="Learn loops", roadmap=True))
    assert len(calls) == 2
    assert RESPONSE_SCHEMA["properties"]["mode"]["enum"] == ["bug", "workflow"]


def test_approved_roadmap_reaches_ollama_fallback_without_changing_goal():
    calls = []

    def transport(req, timeout):
        payload = json.loads(req.data)
        calls.append(payload)
        if len(calls) == 1:
            raise TimeoutError()
        assert req.get_header("X-goog-api-key") is None
        assert payload["format"]["properties"]["steps"]["minItems"] == 10
        assert (
            "highlight_target"
            not in payload["format"]["properties"]["steps"]["items"]["properties"]
        )
        assert payload["options"]["temperature"] == 0
        assert "a" * 500 in payload["messages"][0]["content"]
        plan = {
            "mode": "workflow",
            "title": "Practice",
            "summary": "Try these exercises",
            "hints": [],
            "steps": [
                {"number": i, "title": str(i), "explanation": "Predict the output."}
                for i in range(1, 11)
            ],
            "ignored_features": ["libraries"],
        }
        return json.dumps({"message": {"content": json.dumps(plan)}}).encode()

    provider = OnlineProvider(
        ProviderConfig(
            "https://example.invalid/generateContent",
            "test",
            fallback_endpoint="http://localhost:11434/api/chat",
            fallback_model="example",
        ),
        transport,
    )
    response = provider.analyze(AnalysisRequest(b"BMsynthetic", goal="a" * 500, roadmap=True))
    assert provider.used_fallback and len(response.steps) == 10 and len(calls) == 2
