"""Offline avatar frames. Both characters use the same tutor and pet states."""

from functools import lru_cache
from pathlib import Path

from PySide6.QtGui import QImage, QPixmap, QTransform

AVATARS = {"classic": "Classic Fird", "golden": "Golden Fird"}
# Sheet name, frame count, representative still. Only the full-size sheet is shipped.
CLIPS = {
    "idle": ("Idle", 48, 0),
    "blink": ("Idle", 48, 13),
    "glance": ("Idle", 48, 28),
    "wave": ("Hello", 24, 7),
    "analyzing": ("Thinking", 36, 10),
    "waiting": ("Thinking", 36, 16),
    "completed": ("Excited", 30, 13),
    "play": ("Excited", 30, 6),
    "error": ("Confused", 24, 10),
    "sleep": ("Sleep", 24, 16),
    "curious": ("Curious", 24, 7),
    "stretch": ("Stretch", 30, 15),
    "yawn": ("Yawn", 30, 15),
    "sad": ("Sad", 24, 10),
    "walk": ("Walk", 12, 3),
    "run": ("Run", 8, 2),
    "reach": ("Jump", 21, 9),
    "point": ("UpRight", 6, 1),
    "guiding": ("Idle", 48, 0),
}
DIRECTIONS = ("UpLeft", "UpRight", "DownLeft", "DownRight")


@lru_cache(maxsize=2)
def _sheet(name: str) -> QImage:
    return QImage(str(Path(__file__).with_name("golden") / f"{name}-176.webp"))


def golden_frame(
    pose: str, progress: float | None, leftward: bool, direction: str, look: int | None
) -> QPixmap | None:
    name, count, still = CLIPS.get(pose, CLIPS["idle"])
    if pose == "point" and direction in DIRECTIONS:
        name = direction
    index = still if progress is None else min(count - 1, int(progress * count))
    if pose == "blink":
        index = 13 if progress is None else 10 + int(progress * 7)
    if pose == "glance":
        index = 28 if progress is None else 23 + int(progress * 16)
    if pose == "guiding":
        index = 0
    if pose == "idle" and look is not None:
        index = {80: 28, 81: 7, 82: 5, 83: 35}.get(look, index)
    sheet = _sheet(name)
    if sheet.width() != 1056 or sheet.height() != 176 * ((count + 5) // 6):
        return None
    tile = QPixmap.fromImage(sheet.copy(index % 6 * 176, index // 6 * 176, 176, 176))
    if pose in ("walk", "run") and leftward:
        tile = tile.transformed(QTransform().scale(-1, 1))
    return tile
