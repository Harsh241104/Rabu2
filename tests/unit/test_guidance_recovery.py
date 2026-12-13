"""Regression tests for mixed-quality provider output."""

import base64
import json

import pytest

from rabu.config import ProviderConfig
from rabu.desktop.window import RabuWindow
from rabu.domain.models import AnalysisRequest
from rabu.providers.guidance import GuidanceError, parse_guidance
from rabu.providers.online import RESPONSE_SCHEMA, OnlineProvider, ProviderError

IMAGE = b"\x89PNG\r\n\x1a\nsynthetic-image"
BOX = {"x": 12, "y": 20, "width": 100, "height": 30}


def workflow(count=10):
    return {
        "mode": "workflow",
        "title": "A task",
        "summary": "Practice",
        "steps": [
            {"number": i, "title": f"Step {i}", "explanation": "Do it", "highlight_target": BOX}
            for i in range(1, count + 1)
        ],
        "ignored_features": ["advanced settings"],
    }


@pytest.mark.parametrize(
    ("goal", "roadmap"),
    [
        ("Learn loops", True),
        ("Please walk me through loops", False),
        ("Could you give me a 10-step roadmap for loops?", False),
    ],
)
def test_ollama_compatible_fallback_preserves_explicit_workflow(goal, roadmap):
    calls = []

    def transport(req, timeout):
        calls.append(req.full_url)
        if len(calls) == 1:
            raise TimeoutError()
        assert req.get_header("X-goog-api-key") is None
        assert req.get_header("Authorization") is None
        data = json.loads(req.data)
        props = data["response_format"]["json_schema"]["schema"]["properties"]
        assert props["mode"]["enum"] == ["workflow"]
        assert props["steps"]["minItems"] == props["steps"]["maxItems"] == 10
        assert "highlight_target" not in props
        assert "highlight_target" not in props["steps"]["items"]["properties"]
        assert data["temperature"] == 0
        assert goal in data["messages"][0]["content"][0]["text"]
        return json.dumps({"choices": [{"message": {"content": json.dumps(workflow())}}]}).encode()

    provider = OnlineProvider(
        ProviderConfig(
            "https://example.test/generateContent",
            "test",
            fallback_endpoint="http://localhost:11434/v1/chat/completions",
            fallback_model="test",
        ),
        transport,
    )
    response = provider.analyze(AnalysisRequest(IMAGE, goal=goal, roadmap=roadmap))
    assert provider.used_fallback and len(response.steps) == 10
    assert "highlight_target" in RESPONSE_SCHEMA["properties"]


def test_incidental_roadmap_mentions_do_not_force_workflow():
    def transport(req, timeout):
        schema = json.loads(req.data)["format"]
        assert schema["properties"]["mode"]["enum"] == ["bug", "workflow"]
        return json.dumps({"message": {"content": json.dumps(workflow())}}).encode()

    provider = OnlineProvider(ProviderConfig("http://localhost/api/chat", model="test"), transport)
    provider.analyze(
        AnalysisRequest(
            IMAGE,
            goal="Why does my roadmap app crash?",
            uia_metadata=({"name": "Walk me through loops"},),
        )
    )


@pytest.mark.parametrize(
    "invalid",
    [
        dict(BOX, x=950),
        dict(BOX, width=0),
        {"x": 0},
        dict(BOX, x=-1),
        dict(BOX, x=0.4),
        "bad",
        None,
    ],
)
def test_bad_optional_highlights_do_not_invalidate_guidance(invalid):
    data = workflow()
    data["highlight_target"] = invalid
    data["steps"][0]["highlight_target"] = invalid
    response = parse_guidance(data)
    assert response.highlight_target is None
    assert response.steps[0].highlight_target is None
    assert response.steps[1].highlight_target.width == 100
    response.validate()


def test_hint_gate_kept_when_optional_box_is_invalid():
    draft = {
        "mode": "bug",
        "title": "Test",
        "summary": "Summary",
        "hints": [{"level": i, "title": "Hint", "text": "Think"} for i in range(1, 5)],
        "highlight_target": dict(BOX, width=0),
    }
    assert len(parse_guidance(draft).hints) == 4
    draft["hints"][0]["level"] = 4
    with pytest.raises(GuidanceError, match="in order"):
        parse_guidance(draft)


@pytest.mark.parametrize("path", ["/generateContent", "/api/chat", "/v1/chat/completions"])
def test_one_text_only_repair_at_original_endpoint(path):
    calls = []
    endpoint = "https://provider.test" + path

    def transport(request, timeout):
        assert request.full_url == endpoint
        if not calls:
            request.add_unredirected_header("Content-length", str(len(request.data)))
        else:
            assert not request.has_header("Content-length")
            assert request.has_header("X-goog-api-key") or request.has_header("Authorization")
        calls.append(json.loads(request.data))
        text = json.dumps(workflow(3 if len(calls) == 1 else 10))
        if path == "/generateContent":
            envelope = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
        elif path == "/api/chat":
            envelope = {"message": {"content": text}}
        else:
            envelope = {"choices": [{"message": {"content": text}}]}
        return json.dumps(envelope).encode()

    provider = OnlineProvider(ProviderConfig(endpoint, "test", model="example"), transport)
    response = provider.analyze(AnalysisRequest(IMAGE, goal="unique private input"))
    assert len(response.steps) == 10
    assert len(calls) == 2
    repair = json.dumps(calls[1])
    assert base64.b64encode(IMAGE).decode() not in repair
    assert "unique private input" not in repair
    assert "Received 3 steps" in repair
    assert RESPONSE_SCHEMA["properties"]["steps"]["maxItems"] == 20


def test_invalid_correction_stops_and_reports_only_safe_reason():
    calls = []

    def transport(request, timeout):
        calls.append(request)
        draft = workflow(3)
        draft["title"] = "private-data"
        return json.dumps({"message": {"content": json.dumps(draft)}}).encode()

    provider = OnlineProvider(ProviderConfig("http://localhost/api/chat", model="test"), transport)
    with pytest.raises(ProviderError, match="Received 3 steps") as exc:
        provider.analyze(AnalysisRequest(IMAGE))
    assert len(calls) == 2
    assert "private-data" not in str(exc.value)


def test_guidance_error_in_window_is_actionable(qtbot):
    window = RabuWindow(demo_mode=True)
    qtbot.addWidget(window)
    window._analysis_failed("Invalid guidance: Received 3 steps. Expected 10 to 20.")
    assert "3 steps" in window._guidance.text()
    assert "settings" not in window._guidance.text()
    assert window._analyze.isEnabled()
