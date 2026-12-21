"""Keyboard navigation through the two offline lessons."""

import pytest
from PySide6.QtCore import QRect, Qt

from rabu.domain.enums import GuidanceMode
from rabu.features.learning.tutor import RabuWindow


def test_small_screen_and_hidden_tool_shortcuts(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(demo_mode=True)
    qtbot.addWidget(w)
    w.show()
    w._shortcut("Ctrl+Shift+A")
    qtbot.wait(30)
    w._size_tutor(QRect(0, 0, 385, 320))
    assert w.height() <= 320 and w.width() <= 385
    assert w._viewport.verticalScrollBar().maximum() > 0
    w._shortcut("Esc")
    calls = []
    monkeypatch.setattr(w, "_open_tool", calls.append)
    w._shortcut("Ctrl+H")
    assert calls == ["History"]


@pytest.mark.parametrize("scenario", list(GuidanceMode))
def test_keyboard_only_walkthrough(qtbot, tmp_path, monkeypatch, scenario):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(demo_mode=True, scenario=scenario, floating=True)
    qtbot.addWidget(w)
    w.show()
    w.activateWindow()
    w._floating.setFocus()
    qtbot.waitUntil(w.isActiveWindow)

    def key(k, mod=Qt.KeyboardModifier.NoModifier):
        qtbot.keyClick(w.focusWidget(), k, mod)

    def tab_to(widget):
        for _ in range(32):
            if w.focusWidget() == widget:
                return
            key(Qt.Key.Key_Tab)
        pytest.fail("Control unreachable by keyboard")

    key(Qt.Key.Key_Return)
    tab_to(w._analyze)
    key(Qt.Key.Key_Space)
    assert w._thread is None
    tab_to(w._capture)
    key(Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: w._thread is None and w._run is not None)
    tab_to(w._next)
    for _ in range(22):
        key(Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier)
    if scenario == GuidanceMode.BUG:
        assert w._run.current.position == 3
        tab_to(w._reveal)
        key(Qt.Key.Key_Space)
        assert w._run.current.position == 4
    else:
        assert w._run.current.complete
    tab_to(w._end)
    key(Qt.Key.Key_Space)
    assert w._summary.isVisible()
