"""Exercise the bundled desktop demo without capturing the desktop or contacting a provider."""

from time import monotonic, sleep
from typing import Any

from PySide6.QtWidgets import QApplication, QPushButton

from rabu.desktop.panels import ToolsDialog
from rabu.domain.enums import GuidanceMode
from rabu.features.learning.tutor import RabuWindow


def verify_demo(mode: GuidanceMode) -> int:
    """Exit codes identify startup, analysis, guidance, and summary failures."""
    app = QApplication.instance() or QApplication([])
    window: Any = RabuWindow(demo_mode=True, scenario=mode, floating=True)
    window.show()
    app.processEvents()
    if not window._floating.isVisible() or window._floating.sprite.pixmap().isNull():
        return 13
    window._pet_action("Home")
    home = window._home
    if not home.isVisible() or window._thread is not None:
        return 14
    for title in (
        "Learn",
        "Try a bug hint" if mode == GuidanceMode.BUG else "Try a guided workflow",
    ):
        choices = home.scroller.widget().findChildren(QPushButton)
        match = [b for b in choices if (b.text() or b.accessibleName()) == title]
        if len(match) != 1 or not match[0].isVisible():
            return 15
        match[0].click()
        app.processEvents()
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
    window._repeat.click()
    if mode == GuidanceMode.BUG:
        window._next.click()
        window._next.click()
        if window._next.isEnabled() or not window._guidance.text().startswith("Hint 3"):
            return 5
        window._reveal.click()
        if not window._guidance.text().startswith("Hint 4"):
            return 6
    else:
        for _ in window._run.response.steps[1:]:
            if window._overlay.isVisible() or not window._next.isEnabled():
                return 7
            window._next.click()
            app.processEvents()
        if not window._run.current.complete or "Ignoring:" not in window._guidance.text():
            return 8
    if not window._progress.isVisible() or window._progress.value() != window._progress.maximum():
        return 10
    window._end.click()
    app.processEvents()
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
