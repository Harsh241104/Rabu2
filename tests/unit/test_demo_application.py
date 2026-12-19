from __future__ import annotations

from pathlib import Path

from rabu.app import DemoApplication
from rabu.desktop.capture import DemoCapture
from rabu.desktop.overlay import InMemoryOverlay
from rabu.domain.enums import GuidanceMode
from rabu.providers.demo import DemoProvider
from scripts.export_web_lessons import lesson_script

FIXTURES = Path(__file__).parents[2] / "demo" / "fixtures"


def make_application(mode: GuidanceMode) -> tuple[DemoApplication, InMemoryOverlay]:
    fixture = "bug_case.json" if mode is GuidanceMode.BUG else "workflow_case.json"
    overlay = InMemoryOverlay()
    application = DemoApplication(
        DemoCapture((FIXTURES / fixture).read_bytes()),
        DemoProvider(FIXTURES, mode),
        overlay,
    )
    return application, overlay


def test_demo_application_shows_bug_without_marking_unrelated_windows() -> None:
    application, overlay = make_application(GuidanceMode.BUG)

    run = application.analyze()

    assert run.session.current_hint.level == 1
    assert "return score > 50" in run.response.summary
    assert "passed(50)" in run.session.current_hint.text
    assert overlay.current is None


def test_demo_application_next_updates_workflow_progress() -> None:
    application, overlay = make_application(GuidanceMode.WORKFLOW)

    application.analyze()
    application.next()

    assert application.run is not None
    assert application.run.session.current_step.number == 2
    assert "Timeline" in application.run.session.current_step.explanation
    assert len({step.explanation for step in application.run.response.steps}) == 12
    assert overlay.current is None


def test_demo_application_reveal_is_explicit_for_bug() -> None:
    application, _ = make_application(GuidanceMode.BUG)
    application.analyze()
    application.next()
    application.next()

    assert application.run is not None
    hints = application.run.response.hints
    assert all(">=" not in hint.text for hint in hints[:3])
    assert "return score >= 50" in application.reveal().text


def test_offline_website_matches_validated_desktop_lessons() -> None:
    export = FIXTURES.parents[1] / "website" / "lessons.js"
    assert export.read_text(encoding="utf-8") == lesson_script()
