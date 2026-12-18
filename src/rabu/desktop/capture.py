"""User-triggered screen capture adapters.

Capture must only be called after explicit consent from the Analyze action.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtGui import QImage, QPixmap, QScreen

from rabu.application.ports import ScreenCapture
from rabu.desktop.icons import extensions_icon
from rabu.domain.models import HighlightTarget

__all__ = ["ApprovedFileCapture", "DemoCapture", "FullScreenCapture", "ScreenCapture"]


class DemoCapture:
    """Provide deterministic fixture bytes for offline demos."""

    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.calls = 0

    def capture(self) -> bytes:
        self.calls += 1
        return self.payload


class ApprovedFileCapture:
    """Normalize a selected image in memory without modifying the original."""

    def __init__(self, source: Path) -> None:
        self.source = source
        self.calls = 0

    def capture(self) -> bytes:
        self.calls += 1
        try:
            from PySide6.QtGui import QImage
        except ImportError:
            return self.source.read_bytes()
        image = QImage(str(self.source))
        return self.source.read_bytes() if image.isNull() else _encode_png(image)


def _encode_png(image: QImage | QPixmap) -> bytes:
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage, QImageWriter

    buffer = QBuffer()
    try:
        if not buffer.open(QIODevice.OpenModeFlag.WriteOnly):
            raise RuntimeError("Image buffer could not be opened")
        saved = (
            QImageWriter(buffer, b"PNG").write(image)
            if isinstance(image, QImage)
            else image.save(buffer, "PNG")
        )
        if not saved:
            raise RuntimeError("Image could not be encoded")
        return bytes(buffer.data().data())
    finally:
        buffer.close()


class FullScreenCapture:
    """Capture the screen once, after the Analyze action has approved it."""

    screen: QScreen | None = None
    region: tuple[int, int, int, int] | None = None

    def display_target(self, target: HighlightTarget | None) -> HighlightTarget | None:
        if self.region is None or target is None or self.screen is None:
            return target
        try:
            size = self.screen.geometry()
        except RuntimeError:
            # Windows can disconnect the approved display while guidance is pending.
            return None
        return normalized_rect(self.region, size.width(), size.height(), target)

    extensions_target: HighlightTarget | None = None
    controls: tuple[dict[str, object], ...] = ()

    def match(self, text: str) -> HighlightTarget | None:
        from rabu.desktop.uia import match_control

        if self.region or not self.controls or self.screen is None:
            return None
        try:
            ratio = self.screen.devicePixelRatio()
            size = self.screen.geometry()
        except RuntimeError:
            return None
        return match_control(
            text, self.controls, (round(size.width() * ratio), round(size.height() * ratio))
        )

    def capture(self) -> bytes:
        from PySide6.QtGui import QGuiApplication

        screen = self.screen or QGuiApplication.primaryScreen()
        if screen is None:
            raise RuntimeError("no Windows screen is available for capture")
        if self.region is not None:
            x, y, width, height = self.region
            if (
                x < 0
                or y < 0
                or min(width, height) < 16
                or x + width > screen.geometry().width()
                or y + height > screen.geometry().height()
            ):
                raise ValueError("Selection outside the approved display")
            image = screen.grabWindow(0, x, y, width, height)
        else:
            image = screen.grabWindow(0)
        if image.isNull():
            raise RuntimeError("Windows screen capture returned an empty image")
        if self.region is not None:
            scale = image.devicePixelRatio()
            if (
                abs(image.width() / scale - self.region[2]) > 1
                or abs(image.height() / scale - self.region[3]) > 1
            ):
                raise RuntimeError("Display scale changed. Select the region again.")
        self.extensions_target = extensions_icon(image) if self.region is None else None
        return _encode_png(image)


def normalized_rect(
    region: tuple[int, int, int, int], width: int, height: int, target: HighlightTarget
) -> HighlightTarget:
    """Map a region-relative model target back to its display in logical pixels."""
    x, y, w, h = region
    left = min(999, round((1000 * x + target.x * w) / width))
    top = min(999, round((1000 * y + target.y * h) / height))
    return HighlightTarget(
        left,
        top,
        min(1000 - left, max(1, round(target.width * w / width))),
        min(1000 - top, max(1, round(target.height * h / height))),
    )
