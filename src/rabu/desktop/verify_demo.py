"""Exercise the bundled desktop demo without capturing the desktop or contacting a provider."""

from time import monotonic, sleep
from typing import Any

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QPushButton, QWidget

from rabu.desktop.panels import ToolsDialog
from rabu.domain.enums import GuidanceMode
from rabu.features.learning.tutor import RabuWindow


def _key(panel: QWidget, key: Qt.Key) -> None:
    """Send keys inside the test window only, without installing QtTest in the bundle."""
    target = panel.focusWidget() or panel
    for event in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QApplication.sendEvent(target, QKeyEvent(event, key, Qt.KeyboardModifier.NoModifier))
    QApplication.processEvents()


def _activate(panel: QWidget, button: QPushButton) -> bool:
    """Use the real tab order. A hidden, disabled or unreachable action fails the check."""
    if not button.isVisible() or not button.isEnabled():
        return False
    for _ in range(40):
        if panel.focusWidget() is button:
            _key(panel, Qt.Key.Key_Space)
            return True
        _key(panel, Qt.Key.Key_Tab)
    return False


def verify_demo(mode: GuidanceMode) -> int:
    """Exit codes identify startup, analysis, guidance, and summary failures."""
    app = QApplication.instance() or QApplication([])
    window: Any = RabuWindow(demo_mode=True, scenario=mode, floating=True)
    window.show()
    app.processEvents()
    if not window._floating.isVisible() or window._floating.sprite.pixmap().isNull():
        return 13
    _key(window, Qt.Key.Key_Home)
    home = window._home
    if home is None or not home.isVisible() or window._thread is not None:
        return 14
    for title in (
        "Learn",
        "Try a bug hint" if mode == GuidanceMode.BUG else "Try a guided workflow",
    ):
        choices = home.scroller.widget().findChildren(QPushButton)
        match = [b for b in choices if (b.text() or b.accessibleName()) == title]
        if len(match) != 1 or not _activate(home, match[0]):
            return 15
    if not window._pet.isVisible() or window._pet.grab().isNull():
        return 2
    if window._choose_button.isVisible():
        return 3
    deadline = monotonic() + 15
    while window._thread is not None and monotonic() < deadline:
        app.processEvents()
        sleep(0.01)
    if window._thread is not None or not window._run or window._run.response.mode != mode:
        return 4
    if window._overlay.isVisible():
        return 7
    if not _activate(window, window._repeat) or not _activate(window, window._next):
        return 16
    before = window._guidance.text()
    _key(window, Qt.Key.Key_Escape)
    if not window._floating.isVisible():
        return 17
    _key(window, Qt.Key.Key_Return)
    if (
        not window._controls.isVisible()
        or window._guidance.text() != before
        or window._progress.value() != 2
    ):
        return 18
    if mode == GuidanceMode.BUG:
        if not _activate(window, window._next):
            return 5
        if window._next.isEnabled() or not window._guidance.text().startswith("Hint 3"):
            return 5
        if not _activate(window, window._reveal) or not window._guidance.text().startswith(
            "Hint 4"
        ):
            return 6
    else:
        for _ in window._run.response.steps[2:]:
            if window._overlay.isVisible() or not _activate(window, window._next):
                return 7
        if (
            window._overlay.isVisible()
            or not window._run.current.complete
            or "Ignoring:" not in window._guidance.text()
        ):
            return 8
    if not window._progress.isVisible() or window._progress.value() != window._progress.maximum():
        return 10
    if not _activate(window, window._end):
        return 9
    if (
        not window._summary.isVisible()
        or not window._flow.isVisible()
        or "flowchart LR" in window._summary.text()
    ):
        return 9
    history = ToolsDialog(window, window._factory, "History")
    if "Session summary" not in history.details.toPlainText():
        return 11
    verify = ToolsDialog(window, window._factory, "Verify Python")
    verify.editor.setPlainText("if True")
    verify.check_code()
    if "Line 1" not in verify.result_label.text():
        return 12
    window.close()
    return 0
