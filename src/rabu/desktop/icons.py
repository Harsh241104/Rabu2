"""Local geometry for the standard left VS Code activity bar."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rabu.domain.models import HighlightTarget

if TYPE_CHECKING:
    from PySide6.QtGui import QPixmap


def extensions_icon(frame: QPixmap) -> HighlightTarget | None:
    """Find a unique L of three hollow squares. Retain no pixels."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage

    scale = frame.devicePixelRatio()
    width, height = round(frame.width() / scale), round(frame.height() / scale)
    if width < 100 or height < 100:
        return None
    strip = frame.copy(0, 0, round(48 * scale), frame.height()).toImage()
    gray = strip.scaled(
        48, height, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation
    ).convertToFormat(QImage.Format.Format_Grayscale8)
    pixels = gray.constBits()
    stride = gray.bytesPerLine()

    def square(i: int, size: int) -> bool:
        center = pixels[i]
        for delta in (1, -1, stride, -stride):
            if abs(pixels[i + 2 * delta] - center) > 28:
                return False
            if (
                max(
                    abs(pixels[i + size * delta] - center),
                    abs(pixels[i + (size - 1) * delta] - center),
                )
                < 48
            ):
                return False
        return True

    matches = []
    for y in range(38, height - 24):
        for x in range(16, 22):
            i = y * stride + x
            if abs(pixels[i] - pixels[i - 5]) < 48 and abs(pixels[i] - pixels[i - 4]) < 48:
                continue
            for gap in (11, 12, 10, 13):
                size = gap // 2
                bottom = i + gap * stride
                if square(i, size) and square(bottom, size) and square(bottom + gap, size):
                    matches.append((x + gap / 2, y + gap / 2))
                    if matches[-1][1] - matches[0][1] > 4:
                        return None
    if not matches:
        return None
    cx, cy = matches[len(matches) // 2]
    return HighlightTarget(
        round((cx - 16) * 1000 / width),
        round((cy - 16) * 1000 / height),
        round(32 * 1000 / width),
        round(32 * 1000 / height),
    )
