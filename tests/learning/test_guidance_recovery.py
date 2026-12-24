"""Regression tests for mixed-quality provider output."""

import base64
import json

import pytest

from rabu.domain.models import AnalysisRequest
from rabu.features.learning.tutor import RabuWindow
from rabu.features.settings.config import ProviderConfig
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


@pytest.mark.parametrize("roadmap", [True, False])
@pytest.mark.parametrize("repairs", [True, False])
def test_repetitive_drafts_get_one_text_only_correction(roadmap, repairs):
    calls = []

    def transport(request, timeout):
        calls.append(json.loads(request.data))
        fixed = repairs and len(calls) == 2
        if roadmap:
            draft = workflow()
            for i, step in enumerate(draft["steps"]):
                step["explanation"] = f"Check value {i if fixed else i % 3}"
        else:
            draft = {
                "mode": "bug",
                "title": "Debug a loop",
                "summary": "Inspect the boundary",
                "hints": [
                    {"level": i, "title": "Loop", "text": f"What happens at {i}?"}
                    for i in range(1, 5)
                ],
            }
            if fixed:
                draft["hints"][-1]["text"] = "Use range(5) to include 4."
        return json.dumps({"message": {"content": json.dumps(draft)}}).encode()

    provider = OnlineProvider(ProviderConfig("http://localhost/api/chat", model="test"), transport)
    request = AnalysisRequest(IMAGE, goal="Help me debug a loop", roadmap=roadmap)
    if repairs:
        response = provider.analyze(request)
        assert len(response.steps) == 10 if roadmap else len(response.hints) == 4
    else:
        with pytest.raises(ProviderError, match="repeated sequence|Four questions"):
            provider.analyze(request)
    assert len(calls) == 2
    assert "images" not in calls[1]["messages"][0]
    assert request.goal not in json.dumps(calls[1])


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


@pytest.mark.parametrize(
    "outcome", ["complete", "broken", "cancel", "close", "sse", "cancel_repair", "truncated_sse"]
)
def test_live_step_preview_waits_for_valid_plan(qtbot, monkeypatch, tmp_path, outcome):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Event, Thread

    from rabu.application.service import RabuApplication
    from rabu.desktop.capture import DemoCapture

    monkeypatch.chdir(tmp_path)
    release = Event()
    repair_started = Event()
    repair_release = Event()
    calls = []
    saved = []
    doc = json.dumps(workflow())
    split = doc.index(', {"number": 2')

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            calls.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()

            def chunk(text, done):
                if outcome in ("sse", "truncated_sse"):
                    return (
                        b"event: message\nid: 1\ndata: "
                        + json.dumps(
                            {
                                "choices": [
                                    {
                                        "delta": {"content": text},
                                        "finish_reason": (
                                            "length"
                                            if outcome == "truncated_sse" and len(calls) == 1
                                            else "stop"
                                        )
                                        if done
                                        else None,
                                    }
                                ]
                            }
                        ).encode()
                        + b"\n\n"
                    )
                return json.dumps({"message": {"content": text}, "done": done}).encode() + b"\n"

            if len(calls) > 1:
                if outcome == "cancel_repair":
                    repair_started.set()
                    repair_release.wait(8)
                    return
                self.wfile.write(chunk(doc, True))
                return
            self.wfile.write(chunk(doc[: split - 2], False) + chunk(doc[split - 2 : split], False))
            release.wait(8)
            if outcome not in ("cancel", "close"):
                self.wfile.write(
                    chunk("broken" if outcome in ("broken", "cancel_repair") else doc[split:], True)
                )

    class Cache:
        def save(self, plan_id, response, progress=0):
            saved.append(response)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
    thread.start()
    endpoint = f"http://127.0.0.1:{server.server_port}" + (
        "/v1/chat/completions" if outcome in ("sse", "truncated_sse") else "/api/chat"
    )
    provider = OnlineProvider(ProviderConfig(endpoint, model="test"))
    service = RabuApplication(DemoCapture(IMAGE), provider, cache=Cache())
    w = RabuWindow(demo_mode=True)
    qtbot.addWidget(w)
    monkeypatch.setattr(w._factory, "create", lambda **kw: service)
    w.show()
    try:
        w._start_analysis()
        qtbot.waitUntil(lambda: "Step 1 (preview)" in w._guidance.text(), timeout=3000)
        assert "Do it" in w._guidance.text() and not saved and w._run is None
        assert calls[0]["stream"] is True
        if outcome in ("cancel", "close", "cancel_repair"):
            if outcome == "cancel_repair":
                release.set()
                qtbot.waitUntil(repair_started.is_set, timeout=3000)
            if outcome == "close":
                w.close()
            else:
                w._shortcut("Esc")
            qtbot.waitUntil(lambda: w._thread is None, timeout=2000)
            assert not saved and len(calls) == (2 if outcome == "cancel_repair" else 1)
        else:
            release.set()
            qtbot.waitUntil(lambda: w._thread is None, timeout=3000)
            assert len(saved) == 1 and len(saved[0].steps) == 10
            if outcome in ("broken", "truncated_sse"):
                assert len(calls) == 2 and "images" not in calls[1]["messages"][0]
                assert base64.b64encode(IMAGE).decode() not in json.dumps(calls[1])
    finally:
        release.set()
        repair_release.set()
        server.shutdown()
        server.server_close()
        qtbot.waitUntil(lambda: w._thread is None, timeout=5000)


def test_preview_rejects_bad_or_nested_step():
    from rabu.providers.guidance import first_step

    doc = workflow()
    doc["steps"][0]["explanation"] = ""
    assert first_step(json.dumps(doc), requested=True) is None
    assert first_step(json.dumps({"nested": workflow()}), requested=True) is None
    assert first_step(json.dumps(dict(workflow(), mode="bug")), requested=True) is None


@pytest.mark.parametrize(
    "goal,explicit,strict",
    [
        ("Walk me through setting up an editor", False, True),
        ("I am learning loops", True, True),
        ("Why does my roadmap app crash?", False, False),
        ("", False, False),
    ],
)
@pytest.mark.parametrize("route", ["/api/chat", "/v1/chat/completions"])
def test_compact_plan_orders_first_step_before_summary(goal, explicit, strict, route):
    def transport(req, timeout):
        body = json.loads(req.data)
        schema = body.get("format") or body["response_format"]["json_schema"]["schema"]
        properties = schema["properties"]
        if strict:
            assert list(properties)[:2] == ["mode", "steps"]
            assert "highlight_target" not in properties["steps"]["items"]["properties"]
        else:
            assert properties["mode"]["enum"] == ["bug", "workflow"]
            assert "highlight_target" in properties["steps"]["items"]["properties"]
        message = {"content": json.dumps(workflow())}
        return json.dumps({"message": message, "choices": [{"message": message}]}).encode()

    provider = OnlineProvider(
        ProviderConfig("http://127.0.0.1:11434" + route, model="synthetic"), transport
    )
    provider.analyze(
        AnalysisRequest(
            IMAGE,
            goal=goal,
            roadmap=explicit,
            uia_metadata=({"name": "Walk me through a different task"},),
        )
    )


def test_correction_budget_and_primary_failure_do_not_leak_data(monkeypatch):
    now = [0.0]
    monkeypatch.setattr("rabu.providers.online.time.monotonic", lambda: now[0])
    calls = []

    def transport(req, timeout):
        calls.append((req.full_url, timeout))
        if len(calls) == 1:
            now[0] += 29
            return json.dumps({"message": {"content": json.dumps(workflow(2))}}).encode()
        if len(calls) == 2:
            assert base64.b64encode(IMAGE) not in req.data
            assert b"private goal" not in req.data
            raise TimeoutError()
        return json.dumps({"message": {"content": json.dumps(workflow())}}).encode()

    primary = "https://primary.test/api/chat"
    fallback = "http://localhost:11434/api/chat"
    provider = OnlineProvider(
        ProviderConfig(
            primary,
            "synthetic",
            30,
            "local",
            fallback_endpoint=fallback,
            fallback_timeout_seconds=120,
        ),
        transport,
    )
    response = provider.analyze(AnalysisRequest(IMAGE, goal="private goal", roadmap=True))
    assert provider.used_fallback and len(response.steps) == 10
    assert calls == [(primary, 30), (primary, 1), (fallback, 120)]


def test_explicit_hints_require_four_and_reject_workflow():
    def transport(req, timeout):
        schema = json.loads(req.data)["format"]["properties"]
        assert schema["mode"]["enum"] == ["bug"]
        assert schema["hints"]["minItems"] == schema["hints"]["maxItems"] == 4
        assert schema["steps"]["maxItems"] == 0
        return json.dumps({"message": {"content": json.dumps(workflow())}}).encode()

    adapter = OnlineProvider(
        ProviderConfig("http://localhost:11434/api/chat", model="test"), transport
    )
    with pytest.raises(ProviderError, match="Requested hints"):
        adapter.analyze(
            AnalysisRequest(IMAGE, goal="Help me debug Python division by zero with hints.")
        )
    assert RESPONSE_SCHEMA["properties"]["mode"]["enum"] == ["bug", "workflow"]
