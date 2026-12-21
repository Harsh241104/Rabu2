from PySide6.QtCore import QPoint, Qt

from rabu.features.learning.tutor import RabuWindow


def test_reactions(qtbot):
    w = RabuWindow(demo_mode=True, floating=True)
    qtbot.addWidget(w)
    w.show()
    pet = w._floating
    tile = pet.sprite
    assert tile.sheet.sizeInBytes() <= 2300000
    qtbot.waitUntil(tile._breath.isActive)
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication

    pos = pet.sprite.geometry().center() + QPoint(44, 0)
    assert pet.hasMouseTracking()
    QApplication.sendEvent(
        pet,
        QMouseEvent(
            QEvent.Type.MouseMove,
            pos.toPointF(),
            pet.mapToGlobal(pos).toPointF(),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        ),
    )
    qtbot.waitUntil(lambda: tile.look == 81, timeout=1200)
    qtbot.mouseClick(pet, Qt.MouseButton.LeftButton)
    assert w._home.isVisible()
    w._home.reject()
    qtbot.keyClick(pet, Qt.Key.Key_Return)
    assert w._pet.pose == "play"
    for pose in ("curious", "stretch", "yawn"):
        w._pet.set_state(pose)
        assert w._pet._timer.isActive()
        for _ in range(len(w._pet.sequences[pose]) - 1):
            w._pet._tick()
        assert w._pet.pose == "idle"


def test_quiet_gesture_recovery(qtbot):
    from rabu.features.fird.floating import FloatingPet

    pet = FloatingPet(True)
    qtbot.addWidget(pet)
    pet.show()
    pet.sprite.set_state("idle")
    pet.toggle_study()
    pet.pause_focus()
    assert pet.sprite.pose == "stretch"
    pet.pause_focus()
    assert pet.sprite.pose == "glance"
    pet._quiet(True)
    assert not pet.sprite._timer.isActive() and not pet.rest.isActive()
    pet._break_due()
    assert not pet.sprite._timer.isActive()
    pet._quiet(False)
    assert pet.rest.isActive() and pet.adjust_bag.isActive()
