"""Check the shared avatar controls without capture or a provider."""

import pytest

from rabu.desktop.panels import ToolsDialog
from rabu.features.fird.avatars import CLIPS, DIRECTIONS, golden_frame
from rabu.features.fird.floating import EmotionPreview, FloatingPet, Mascot
from rabu.features.learning.tutor import RabuWindow


def test_demo_switch_keeps_state_and_does_not_persist(qtbot, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    window = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(window)
    pet = window._floating
    dialog = ToolsDialog(window, window._factory, "Settings")
    qtbot.addWidget(dialog)
    assert dialog.avatar.currentData() == "classic"
    pet.sprite.set_state("analyzing")
    dialog.avatar.setCurrentIndex(1)
    assert window._pet.avatar == pet.sprite.avatar == "golden"
    assert pet.sprite.pose == "analyzing"
    assert pet.avatar_actions["golden"].isChecked()
    pet.avatar_actions["classic"].trigger()
    assert window._pet.avatar == pet.sprite.avatar == "classic"
    assert not (tmp_path / ".data/companion.ini").exists()


def test_avatar_preference_and_fallback(qtbot, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pet = FloatingPet()
    qtbot.addWidget(pet)
    pet.choose_avatar("golden")
    pet.prefs.sync()
    restored = FloatingPet()
    qtbot.addWidget(restored)
    assert restored.sprite.avatar == "golden"
    restored.prefs.setValue("avatar", "unknown")
    restored.prefs.sync()
    other = FloatingPet()
    qtbot.addWidget(other)
    assert other.sprite.avatar == "classic"


@pytest.mark.parametrize("avatar", ["classic", "golden"])
def test_motion_gallery_and_switch_in_motion(qtbot, avatar):
    tile = Mascot()
    qtbot.addWidget(tile)
    tile.show()
    tile.set_avatar(avatar)
    tile.set_state("run")
    tile._tick()
    tile.set_avatar("classic" if avatar == "golden" else "golden")
    assert tile.pose == "run" and tile._timer.isActive()
    tile.hide()
    assert not tile._timer.isActive()
    gallery = EmotionPreview()
    qtbot.addWidget(gallery)
    gallery.show()
    for tile in gallery.tiles:
        tile.set_avatar(avatar)
    gallery.page.setCurrentIndex(1)
    images = []
    for i in range(8):
        gallery.select(i)
        if i >= 4:
            assert gallery.tiles[i].direction == DIRECTIONS[i - 4]
            gallery.tiles[i].quiet = True
            gallery.tiles[i].set_state("point")
            image = gallery.tiles[i].pixmap().toImage()
            assert image not in images
            images.append(image)
    gallery.page.setCurrentIndex(0)
    assert len(gallery.entries) == 12


def test_shared_offline_frames(qtbot):
    assert set(CLIPS) == set(Mascot.sequences)
    for pose in CLIPS:
        assert golden_frame(pose, 0.5, False, "UpRight", None) is not None
    for direction in DIRECTIONS:
        assert golden_frame("point", 0, False, direction, None) is not None
    assert Mascot.sequences["walk"][:3] == (68, 79, 78)
    assert Mascot.sequences["run"] == Mascot.sequences["walk"]


@pytest.mark.parametrize("avatar", ["classic", "golden"])
def test_fast_drag_runs_then_settles(qtbot, avatar):
    from PySide6.QtCore import QEvent, QPoint, Qt
    from PySide6.QtGui import QMouseEvent

    pet = FloatingPet(demo=True)
    qtbot.addWidget(pet)
    pet.choose_avatar(avatar)
    pet.show()
    qtbot.mousePress(pet, Qt.MouseButton.LeftButton)
    start = pet._stride_start[0]
    for index in range(1, 9):
        pos = pet._press + QPoint(index * 10, 0)
        event = QMouseEvent(
            QEvent.Type.MouseMove,
            pet.mapFromGlobal(pos).toPointF(),
            pos.toPointF(),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        event.setTimestamp(start + index * 10)
        pet.mouseMoveEvent(event)
    assert pet.sprite.pose == "run" and not pet.sprite.leftward
    qtbot.waitUntil(lambda: pet.sprite.pose == "idle")
    qtbot.mouseRelease(pet, Qt.MouseButton.LeftButton)
