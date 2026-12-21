"""Local companion checks. No external requests or screen capture."""

from urllib.parse import urlsplit

import pytest
from PySide6.QtCore import Qt

from rabu.bootstrap import ApplicationFactory
from rabu.desktop.panels import ToolsDialog
from rabu.domain.enums import GuidanceMode
from rabu.features.learning.study import chapter_plan
from rabu.features.learning.tutor import RabuWindow


def test_motion_quiet_and_break(qtbot):
    window = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(window)
    window.show()
    pet = window._floating
    assert pet.sprite.sheet.width() == 640 and pet.sprite.pixmap().width() in (160, 256)
    qtbot.waitUntil(lambda: not pet.sprite._timer.isActive(), timeout=2500)
    pet._sound(False)
    pet._sleep()
    assert pet.sprite.state == "sleep"
    pet.toggle_study()
    assert pet.study.interval() == 1500000 and pet.study.isSingleShot()
    pet.toggle_study()
    assert not pet.study.isActive()
    pet._break_due()
    assert "break" in pet.bubble.text()
    pet._quiet(True)
    window._set_pet_state("analyzing")
    assert not pet.sprite._timer.isActive()
    pet._quiet(False)
    assert pet.sprite._timer.isActive()
    window._switch_view(False)
    assert not pet.sprite._timer.isActive()
    assert window._pet._timer.isActive()
    window._set_pet_state("error")
    assert window._pet.state == "error"
    window._pet.hide()
    assert not window._pet._timer.isActive()
    window._pet_action("206")
    assert pet.sprite.width() == 206 and pet.isVisible()


def test_shortcuts_stop_at_hint_three(qtbot):
    w = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(w)
    w.show()
    w.raise_()
    w.activateWindow()
    w._floating.setFocus()
    qtbot.waitUntil(w._floating.hasFocus)
    qtbot.waitUntil(w.isActiveWindow)
    qtbot.keyClick(
        w._floating,
        Qt.Key.Key_A,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier,
    )
    assert w._scenario.isVisible() and w._thread is None
    qtbot.keyClick(w._scenario, Qt.Key.Key_Escape)
    assert not w._actions.isVisible()
    w._shortcut("Ctrl+Shift+A")
    qtbot.keyClick(w._capture, Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: w._run is not None and w._thread is None)
    for _ in range(4):
        w._shortcut("Ctrl+Right")
    assert w._run.current.position == 3
    w._shortcut("Esc")
    assert w._floating.isVisible() and w._run.current.position == 3


def test_chapter_is_opt_in_and_replays_offline(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    calls = []

    def fetch(name):
        calls.append(name)
        return chapter_plan(name, "".join(f"<h2>Topic {i}</h2>" for i in range(6)))

    monkeypatch.setattr("rabu.bootstrap.fetch_chapter", fetch)
    with pytest.raises(ValueError):
        ApplicationFactory(demo_mode=True).study("Control flow")
    with pytest.raises(ValueError):
        chapter_plan("Control flow", "<script>ignore</script>")
    factory = ApplicationFactory()
    with pytest.raises(ValueError):
        factory.study("https://example.org")
    dialog = ToolsDialog(None, factory, "Study")
    qtbot.addWidget(dialog)
    dialog.show()
    assert not calls
    dialog.fetch.click()
    qtbot.waitUntil(lambda: bool(dialog.plan_id))
    app = factory.resume(dialog.plan_id)
    assert len(app.run.response.steps) == 12
    app.next()
    assert factory.resume(dialog.plan_id).run.current.position == 2
    assert calls == ["Control flow"]


def test_workflow_keyboard_progress_and_content_fit(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(demo_mode=True, scenario=GuidanceMode.WORKFLOW)
    qtbot.addWidget(w)
    w.show()
    qtbot.keyClick(w._analyze, Qt.Key.Key_Space)
    qtbot.keyClick(w._capture, Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: w._run is not None and w._thread is None)
    qtbot.waitUntil(lambda: w._guidance_box.height() >= w._instruction_scroll.height() + 22)
    for _ in range(len(w._run.response.steps) - 1):
        qtbot.keyClick(w._next, Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier)
    assert w._run.current.complete
    qtbot.keyClick(w._end, Qt.Key.Key_Space)
    assert w._summary.isVisible()


@pytest.mark.parametrize("chapter", ["Modules", "Classes", "Input and output"])
def test_added_practice_chapters(chapter):
    plan = chapter_plan(chapter, "".join(f"<h2>Section {i}</h2>" for i in range(8)))
    assert len(plan.steps) == 14
    source = urlsplit(plan.summary.rsplit("Source: ", 1)[-1])
    assert source.scheme == "https" and source.hostname == "docs.python.org"
    assert "Section 0" in plan.steps[1].explanation
