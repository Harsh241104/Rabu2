from __future__ import annotations

from pathlib import Path

from rabu.app import DemoApplication
from rabu.desktop.capture import DemoCapture
from rabu.desktop.overlay import InMemoryOverlay
from rabu.domain.enums import GuidanceMode
from rabu.providers.demo import DemoProvider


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


def test_demo_application_analyze_updates_overlay_for_bug() -> None:
    application, overlay = make_application(GuidanceMode.BUG)

    run = application.analyze()

    assert run.session.current_hint.level == 1
    assert overlay.current is not None
    assert overlay.current.instruction


def test_demo_application_next_updates_workflow_progress() -> None:
    application, overlay = make_application(GuidanceMode.WORKFLOW)

    application.analyze()
    application.next()

    assert application.run is not None
    assert application.run.session.current_step.number == 2
    assert overlay.current is not None
    assert overlay.current.instruction == "Complete this basic setup step."


def test_demo_application_reveal_is_explicit_for_bug() -> None:
    application, _ = make_application(GuidanceMode.BUG)
    application.analyze()
    application.next()
    application.next()

    assert application.reveal().level == 4
