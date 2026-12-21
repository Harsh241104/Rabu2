from __future__ import annotations

from pathlib import Path

from rabu.app import DemoApplication
from rabu.desktop.capture import DemoCapture
from rabu.domain.enums import GuidanceMode
from rabu.features.history.renderer import render_summary
from rabu.providers.demo import DemoProvider
from rabu.storage.repository import SessionEvent, SessionRepository

FIXTURES = Path(__file__).parents[2] / "demo" / "fixtures"


def test_session_repository_round_trips_structured_events_without_screenshot_data(
    tmp_path: Path,
) -> None:
    repository = SessionRepository(tmp_path / "sessions.sqlite3")
    session_id = repository.start(GuidanceMode.BUG, "Bug practice", "demo")
    repository.record(session_id, SessionEvent("hint", "Inspect the condition", 1))

    record, events = repository.finish(session_id)

    assert record.mode is GuidanceMode.BUG
    assert record.ended_at is not None
    assert events == (SessionEvent("hint", "Inspect the condition", 1),)
    database_text = (tmp_path / "sessions.sqlite3").read_bytes()
    assert b"screenshot" not in database_text


def test_demo_application_generates_local_summary(tmp_path: Path) -> None:
    repository = SessionRepository(tmp_path / "sessions.sqlite3")
    application = DemoApplication(
        DemoCapture((FIXTURES / "bug_case.json").read_bytes()),
        DemoProvider(FIXTURES, GuidanceMode.BUG),
        sessions=repository,
    )

    application.analyze()
    application.next()
    summary = application.end_session()

    assert "Session summary: Broken Python function" in summary
    assert "flowchart LR" in summary
    assert "Inspect the condition" in summary


def test_summary_renderer_does_not_render_event_text_as_markup(tmp_path: Path) -> None:
    repository = SessionRepository(tmp_path / "sessions.sqlite3")
    session_id = repository.start(GuidanceMode.WORKFLOW, "Workflow", "demo")
    repository.record(session_id, SessionEvent("step", "<script>alert(1)</script>", 1))
    record, events = repository.finish(session_id)

    summary = render_summary(record, events)

    assert "<script>" not in summary
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in summary
