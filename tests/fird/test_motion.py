"""Local companion checks. No external requests or screen capture."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap

from rabu.features.learning.tutor import RabuWindow


def test_preferences_and_editing_shortcuts_are_local(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(floating=True)
    qtbot.addWidget(w)
    w.show()
    w._pet_action("130")
    w._floating._quiet(True)
    w._floating.prefs.sync()
    w._shortcut("Ctrl+Shift+A")
    w._goal.setFocus()
    w._goal.setText("hello world")
    w._goal.setCursorPosition(0)
    qtbot.keyClick(w._goal, Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier)
    assert w._goal.cursorPosition() > 0 and w._thread is None
    w.close()
    restored = RabuWindow(floating=True)
    qtbot.addWidget(restored)
    assert restored._floating.sprite.width() == 130 and restored._floating.sprite.quiet
    assert "hello world" not in (tmp_path / ".data/companion.ini").read_text()


def test_emotion_gallery_has_all_twelve_poses_and_stops(qtbot):
    from rabu.features.fird.floating import EmotionPreview

    gallery = EmotionPreview()
    qtbot.addWidget(gallery)
    gallery.show()
    assert len(gallery.tiles) == 12
    for i, tile in enumerate(gallery.tiles):
        cell = (0, 1, 2, 43, 4, 5, 6, 7, 30, 80, 85, 87)[i]
        expected = tile.sheet.copy((cell % 4) * 160, (cell // 4) * 160, 160, 160)
        assert not expected.isNull()
        assert tile.pixmap().toImage() == QPixmap.fromImage(expected).toImage()
    gallery.sound_button.setChecked(False)
    gallery.play.click()
    for index in range(12):
        assert gallery.index == index
        assert gallery.buttons[index].isChecked()
        gallery.advance()
    assert not gallery.cycle.isActive()
    gallery.buttons[4].click()
    assert gallery.tiles[4]._timer.isActive()
    gallery.buttons[5].click()
    assert not gallery.tiles[4]._timer.isActive()
    gallery.play.click()
    gallery.close()
    assert not gallery.cycle.isActive()
    assert not any(tile._timer.isActive() for tile in gallery.tiles)


def test_bag_settles_bubbles_loop_and_snore_plays_once(qtbot, monkeypatch):
    import sys
    import wave
    from pathlib import Path
    from types import SimpleNamespace

    calls = []
    sound = SimpleNamespace(
        SND_FILENAME=1,
        SND_ASYNC=2,
        SND_NODEFAULT=4,
        PlaySound=lambda file, flags: calls.append((file, flags)),
    )
    monkeypatch.setitem(sys.modules, "winsound", sound)
    w = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(w)
    w.show()
    pet = w._floating
    tile = pet.sprite
    assert pet.adjust_bag.interval() == 9000 and pet.adjust_bag.isSingleShot()
    assert pet.rest.interval() == 90000
    qtbot.waitUntil(lambda: tile.pose == "idle")
    pet._adjust_bag()
    assert tile._timer.isActive()
    assert {9, 10, 11}.issubset(tile.sequences["idle"])
    qtbot.waitUntil(lambda: not tile._timer.isActive())
    pet._sleep()
    assert tile.pose == "sleep" and len(calls) == 1
    file, flags = calls[0]
    assert flags == 7 and Path(file).name == "snore.wav"
    with wave.open(file) as audio:
        assert 1 < audio.getnframes() / audio.getframerate() < 2
    first = tile.pixmap().toImage()
    qtbot.waitUntil(lambda: tile._frame >= 8)
    assert tile.pixmap().toImage() != first
    qtbot.waitUntil(lambda: tile._frame < 8)
    assert tile._timer.isActive() and len(calls) == 1
    qtbot.waitUntil(lambda: tile._frame >= 8)
    assert len(calls) == 1
    pet._sound(False)
    assert calls[-1] == (None, 0) and tile._timer.isActive()
    tile.hide()
    assert not tile._timer.isActive()
    tile.show()
    assert tile._timer.isActive()
    tile.set_state("guiding")
    qtbot.waitUntil(lambda: not tile._timer.isActive())
    assert len(calls) == 2
    tile.set_state("sleep")
    assert tile._timer.isActive() and len(calls) == 2
    pet._quiet(True)
    assert not tile._timer.isActive()


def test_pose_curves_and_rendered_contact(qtbot, monkeypatch):
    from pathlib import Path

    from rabu.features.fird.floating import Mascot

    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "assets/rabu3d"))
    from acting import pose_at

    assert pose_at("stand", 0).stretch == pose_at("stand", 1).stretch
    assert pose_at("stand", 1).backpack == pytest.approx(0, abs=1e-9)
    assert pose_at("reach", 0.125).stretch < 1
    assert pose_at("reach", 0.5).height == pytest.approx(0.133)
    assert pose_at("reach", 0.8).stretch < 1
    assert pose_at("point", 0.12).gaze > 0 and pose_at("point", 0.12).arm == 0
    tile = Mascot()
    qtbot.addWidget(tile)

    def foot(index):
        frame = tile.sheet.copy(index % 4 * 160, index // 4 * 160, 160, 160)
        return next(
            y
            for y in range(159, 0, -1)
            if any(frame.pixelColor(x, y).alpha() > 160 for x in range(30, 140, 4))
        )

    floor = foot(0)
    assert all(abs(foot(n) - floor) <= 1 for n in [*range(18, 31), *range(56, 68)])
    jump = [foot(n) for n in tile.sequences["reach"]]
    assert jump[0] == jump[6] == jump[18] == jump[-1] == floor
    assert jump[12] == min(jump) and floor - jump[12] > 16
    tile.show()
    tile.set_state("point")
    qtbot.waitUntil(lambda: not tile._timer.isActive())
    assert tile.state == "guiding"
    held = tile.pixmap().toImage()
    gold = [held.pixelColor(x, y) for x in range(112, 151) for y in range(20, 84)]
    assert sum(c.red() > 225 and c.green() > 150 and c.blue() < 130 for c in gold) > 31


def test_idle_motion_interruptions(qtbot):
    from rabu.features.fird.floating import Mascot

    tile = Mascot()
    qtbot.addWidget(tile)
    tile.show()
    qtbot.waitUntil(tile._breath.isActive)
    assert not tile._timer.isActive()
    tile._phase = 12
    tile._rest_frame()
    assert tile._lid == 1
    tile.set_state("reach")
    assert not tile._breath.isActive() and tile._timer.isActive()
    tile.hide()
    assert not tile._breath.isActive() and not tile._timer.isActive()
    tile.quiet = True
    tile.set_state("idle")
    tile.show()
    assert not tile._timer.isActive() and not tile._breath.isActive()


def test_fird_walk_settles_and_tools_expand(qtbot):
    from PySide6.QtCore import QEvent, QPoint
    from PySide6.QtGui import QMouseEvent

    window = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(window)
    window.show()
    pet = window._floating
    assert "Fird" in pet.bubble.text()
    qtbot.mousePress(pet, Qt.MouseButton.LeftButton)
    pos = pet._press - QPoint(36, 0)
    pet.mouseMoveEvent(
        QMouseEvent(
            QEvent.Type.MouseMove,
            pet.mapFromGlobal(pos).toPointF(),
            pos.toPointF(),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
    )
    assert pet.sprite.pose == "walk" and pet.sprite._timer.isActive()
    assert len(pet.sprite.sequences["walk"]) == 12
    qtbot.waitUntil(lambda: pet.sprite.pose == "idle")
    assert pet.rest.isActive() and pet.sprite._breath.isActive()
    qtbot.mouseRelease(pet, Qt.MouseButton.LeftButton)
    window._switch_view(False)
    assert not window._tools["History"].isVisible()
    window._library.click()
    assert window._tools["History"].isVisible()
    window._library.click()
    assert not window._tools["History"].isVisible()
