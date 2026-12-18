from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QFileDialog, QWidget

from rabu.bootstrap import ApplicationFactory
from rabu.desktop.capture import ApprovedFileCapture
from rabu.desktop.pet import create_pet_widget
from rabu.desktop.window import RabuWindow, _default_image_directory
from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisResponse, HighlightTarget, Hint, RoadmapStep


def test_default_image_directory_points_to_existing_local_directory() -> None:
    directory = Path(_default_image_directory())

    assert directory.is_dir()


def test_choose_and_analyze_reports_when_no_local_file_is_selected(
    qtbot: object, monkeypatch: object
) -> None:
    window = RabuWindow()
    qtbot.addWidget(window)  # type: ignore[attr-defined]
    captured_args: dict[str, str] = {}

    def fake_get_open_file_name(
        _parent: object, _caption: str, directory: str, file_filter: str
    ) -> tuple[str, str]:
        captured_args["directory"] = directory
        captured_args["filter"] = file_filter
        return "", ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", fake_get_open_file_name)  # type: ignore[attr-defined]
    window._choose_and_analyze()  # type: ignore[attr-defined]

    assert Path(captured_args["directory"]).is_dir()
    assert "*.png" in captured_args["filter"]
    assert "*.webp" in captured_args["filter"]
    assert "No local image selected" in window._status.text()  # type: ignore[attr-defined]


def test_choose_and_analyze_rejects_non_file_selection(
    qtbot: object, monkeypatch: object, tmp_path: Path
) -> None:
    window = RabuWindow()
    qtbot.addWidget(window)  # type: ignore[attr-defined]

    monkeypatch.setattr(  # type: ignore[attr-defined]
        QFileDialog,
        "getOpenFileName",
        lambda *_args: (str(tmp_path / "missing.png"), ""),
    )
    window._choose_and_analyze()  # type: ignore[attr-defined]

    assert "not a readable local image file" in window._status.text()  # type: ignore[attr-defined]
    assert window._pet.state == "error"  # type: ignore[attr-defined]


def test_approved_file_capture_normalizes_valid_image_to_png(tmp_path: Path) -> None:
    source = tmp_path / "screen.bmp"
    image = QImage(4, 4, QImage.Format.Format_RGB32)
    image.fill(0xFF112233)
    assert image.save(str(source))

    captured = ApprovedFileCapture(source).capture()
    try:
        assert captured.suffix == ".png"
        assert captured.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    finally:
        captured.unlink(missing_ok=True)


def test_pet_widget_transitions_and_renders(qtbot: object) -> None:
    pet = create_pet_widget()
    assert isinstance(pet, QWidget)
    qtbot.addWidget(pet)  # type: ignore[attr-defined]

    assert pet.state == "idle"  # type: ignore[attr-defined]
    for next_state in ("analyzing", "guiding", "waiting", "completed", "error"):
        pet.set_state(next_state)  # type: ignore[attr-defined]
        assert pet.state == next_state  # type: ignore[attr-defined]
    pet.set_state("idle")  # type: ignore[attr-defined]
    assert not pet.grab().isNull()


def test_companion_window_uses_frameless_topmost_look_and_updates_pet_state(qtbot: object) -> None:
    window = RabuWindow()
    qtbot.addWidget(window)  # type: ignore[attr-defined]

    flags = window.windowFlags()  # type: ignore[attr-defined]
    assert bool(flags & Qt.WindowType.FramelessWindowHint)
    assert bool(flags & Qt.WindowType.WindowStaysOnTopHint)
    assert window._pet.state == "idle"  # type: ignore[attr-defined]
    assert window._state_badge.text() == "IDLE"  # type: ignore[attr-defined]

    response = AnalysisResponse(
        mode=GuidanceMode.WORKFLOW,
        title="Setup steps",
        summary="Follow one step at a time.",
        steps=tuple(
            RoadmapStep(
                i,
                f"Step {i}",
                f"Do step {i}.",
                HighlightTarget(100, 100, 80, 80) if i == 1 else None,
            )
            for i in range(1, 11)
        ),
        ignored_features=("advanced",),
    )
    service = ApplicationFactory(demo_mode=True).create(scenario=response.mode)
    service.analysis.provider.analyze = lambda request: response
    window._service = service
    run = service.analyze()
    window._analysis_finished(run)  # type: ignore[attr-defined]
    assert window._pet.state == "guiding"  # type: ignore[attr-defined]
    assert window._state_badge.text() == "GUIDING"  # type: ignore[attr-defined]
    assert not window._controls.isHidden()
    assert window._reveal.isHidden()
    assert window._mode.text() == "Tutor Mode - Complex Workflow Mode - Screenshot approved"  # type: ignore[attr-defined]
    assert window._overlay is not None  # type: ignore[attr-defined]
    assert window._overlay._target == HighlightTarget(100, 100, 80, 80)  # type: ignore[attr-defined]

    window._repeat_guidance()  # type: ignore[attr-defined]
    assert window._pet.state == "waiting"  # type: ignore[attr-defined]

    for _ in range(9):
        window._next_guidance()  # type: ignore[attr-defined]
    assert window._pet.state == "completed"  # type: ignore[attr-defined]
    assert window._state_badge.text() == "COMPLETED"  # type: ignore[attr-defined]
    assert window._overlay._target is None  # type: ignore[attr-defined]
    window.close()  # type: ignore[attr-defined]


def test_demo_window_exposes_both_deterministic_scenarios(qtbot: object) -> None:
    window = RabuWindow(demo_mode=True, scenario=GuidanceMode.WORKFLOW)
    qtbot.addWidget(window)  # type: ignore[attr-defined]

    assert window._demo_mode is True  # type: ignore[attr-defined]
    assert window._scenario.currentData() == GuidanceMode.WORKFLOW.value  # type: ignore[attr-defined]
    assert window._scenario.isVisible() is False  # type: ignore[attr-defined]

    window._toggle_actions()  # type: ignore[attr-defined]
    assert window._scenario.isHidden() is False  # type: ignore[attr-defined]


def test_companion_window_marks_completed_when_bug_resolution_revealed(qtbot: object) -> None:
    window = RabuWindow()
    qtbot.addWidget(window)  # type: ignore[attr-defined]
    response = AnalysisResponse(
        mode=GuidanceMode.BUG,
        title="Check loop",
        summary="Off by one.",
        hints=tuple(Hint(i, f"Hint {i}", f"Text {i}") for i in range(1, 5)),
    )
    service = ApplicationFactory(demo_mode=True).create(scenario=response.mode)
    service.analysis.provider.analyze = lambda request: response
    window._service = service
    run = service.analyze()
    window._analysis_finished(run)  # type: ignore[attr-defined]
    assert window._pet.state == "guiding"  # type: ignore[attr-defined]
    assert window._mode.text() == "Tutor Mode - Simple/Bug Mode - Screenshot approved"  # type: ignore[attr-defined]

    window._reveal_guidance()  # type: ignore[attr-defined]
    assert window._pet.state == "completed"  # type: ignore[attr-defined]
    assert not window._reveal.isHidden()
    window._end_session()
    assert window._controls.isHidden()
    assert not window._summary_scroll.isHidden()


def test_demo_welcome_tracks_lesson_and_starts_in_one_click(qtbot) -> None:
    window = RabuWindow(demo_mode=True)
    qtbot.addWidget(window)
    window.show()
    assert window._quick_demo.text() == "Try a bug hint"
    assert window.focusWidget() == window._quick_demo
    window._analyze.click()
    assert not window._quick_demo.isVisible()
    window._scenario.setCurrentIndex(1)
    window._analyze.click()
    assert window._quick_demo.isVisible()
    assert window._quick_demo.text() == "Try a guided workflow"
    window._quick_demo.click()
    qtbot.waitUntil(lambda: window._thread is None and window._run is not None)
    assert isinstance(window._run.current.item, RoadmapStep)
    assert not window._quick_demo.isVisible()


def test_demo_actions_collapse_and_follow_keyboard_order(qtbot) -> None:
    window = RabuWindow(demo_mode=True)
    qtbot.addWidget(window)
    window.show()
    idle_height = window.height()
    assert not window._controls.isVisible()
    window._analyze.click()
    qtbot.waitUntil(lambda: window.height() > idle_height)
    assert window._scenario.nextInFocusChain() == window._capture
    assert window._thread is None
    window._analyze.click()
    qtbot.waitUntil(lambda: window.height() == idle_height)
    window._analysis_failed("Unavailable")
    assert window._analyze.isEnabled()
    assert not window._controls.isVisible()


def test_pet_animation_only_runs_during_visible_analysis(qtbot) -> None:
    pet = create_pet_widget()
    qtbot.addWidget(pet)
    pet.set_state("analyzing")
    assert not pet._timer.isActive()
    pet.show()
    assert pet._timer.isActive()
    pet.hide()
    assert not pet._timer.isActive()
    pet.show()
    assert pet._timer.isActive()
    pet.set_state("guiding")
    assert not pet._timer.isActive()


def test_pet_launcher_click_and_shortcuts_require_explicit_analysis(qtbot, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    window = RabuWindow(floating=True)
    qtbot.addWidget(window)
    window.show()
    pet = window._floating
    assert pet.isVisible() and pet.bubble.isVisible()
    assert not pet.sprite.pixmap().isNull()
    assert not window._card.isVisible()
    qtbot.mouseClick(pet, Qt.MouseButton.LeftButton)
    assert window._home.isVisible() and not window._card.isVisible()
    assert window._thread is None and window._service is None
    window._home.reject()
    qtbot.keyClick(pet, Qt.Key.Key_Return)
    assert window._card.isVisible() and not window._actions.isVisible()
    window._goal.setText("Keep my task")
    window._collapse.click()
    qtbot.keyClick(pet, Qt.Key.Key_Return)
    assert window._goal.text() == "Keep my task"
    window._collapse.click()
    window._pet_action("Analyze options")
    assert window._actions.isVisible()
    assert window._capture.isVisible()
    assert window._service is None and window._thread is None


def test_floating_demo_preserves_guidance(qtbot):
    window = RabuWindow(demo_mode=True, floating=True)
    qtbot.addWidget(window)
    window.show()
    window._pet_action("Analyze options")
    assert window._scenario.isVisible() and window._run is None
    window._capture.click()
    qtbot.waitUntil(lambda: window._run is not None and window._thread is None)
    run = window._run
    hint = window._guidance.text()
    window._collapse.click()
    assert window._floating.isVisible()
    qtbot.keyClick(window._floating, Qt.Key.Key_Space)
    assert window._run is run and window._guidance.text() == hint
    assert window._controls.isVisible()
