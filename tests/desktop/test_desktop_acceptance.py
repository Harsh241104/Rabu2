"""Exercise the desktop without capturing any external window."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from rabu.desktop.overlay import ScreenHighlightOverlay
from rabu.domain.models import HighlightTarget
from rabu.features.learning.tutor import RabuWindow


def test_rendered_highlight_on_attached_displays(qtbot):
    overlay = ScreenHighlightOverlay()
    qtbot.addWidget(overlay)
    screens = QApplication.screens()
    assert screens
    for screen in [*screens, *reversed(screens[:-1])]:
        overlay.bind_display(screen)
        overlay.show(HighlightTarget(250, 250, 500, 500), step_number=1)
        qtbot.waitUntil(lambda current=screen: overlay.geometry() == current.geometry())
        assert overlay.screen() == screen
        # Render only this widget into memory, never grab the underlying desktop.
        image = overlay.grab().toImage()
        ratio = image.devicePixelRatio()
        assert ratio == pytest.approx(screen.devicePixelRatio())
        w, h = image.width(), image.height()
        assert image.pixelColor(w // 2, h // 2).alpha() == 0
        for x, y in (
            (w / 4 - 3 * ratio, h / 2),
            (3 * w / 4 + 3 * ratio, h / 2),
            (w / 2, h / 4 - 3 * ratio),
            (w / 2, 3 * h / 4 + 3 * ratio),
        ):
            color = image.pixelColor(round(x), round(y))
            assert color.red() > 200 and color.green() > 140 and color.blue() < 90
        overlay.clear()


def test_pet_keyboard_and_tray(qtbot):
    window = RabuWindow(demo_mode=True, floating=True)
    qtbot.addWidget(window)
    window.show()
    pet = window._floating
    qtbot.keyClick(pet, Qt.Key.Key_F10, Qt.KeyboardModifier.ShiftModifier)
    qtbot.waitUntil(pet.menu.isVisible)
    action = next(a for a in pet.menu.actions() if a.text() == "Hide to tray")
    for _ in pet.menu.actions():
        if pet.menu.activeAction() == action:
            break
        qtbot.keyClick(pet.menu, Qt.Key.Key_Down)
    assert pet.menu.activeAction() == action
    qtbot.keyClick(pet.menu, Qt.Key.Key_Return)
    if QSystemTrayIcon.isSystemTrayAvailable():
        qtbot.waitUntil(lambda: not window.isVisible())
        assert pet.tray.isVisible()
        pet.tray.activated.emit(QSystemTrayIcon.ActivationReason.Trigger)
        qtbot.waitUntil(window.isVisible)
        assert not pet.tray.isVisible()
        pet.minimize()
        pet.tray.contextMenu().actions()[0].trigger()
        qtbot.waitUntil(window.isVisible)
        assert not pet.tray.isVisible()
    else:
        qtbot.waitUntil(window.isMinimized)
        pet.restore()
    qtbot.keyClick(pet, Qt.Key.Key_Return)
    qtbot.waitUntil(window._analyze.isVisible)
    qtbot.keyClick(window._analyze, Qt.Key.Key_Space)
    qtbot.waitUntil(window._capture.isVisible)
    window._scenario.setFocus()
    qtbot.keyClick(window._scenario, Qt.Key.Key_Tab)
    assert window.focusWidget() == window._capture
    qtbot.keyClick(window._capture, Qt.Key.Key_Backtab)
    assert window.focusWidget() == window._scenario
