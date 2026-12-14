"""User-triggered screen capture adapters.

Capture must only be called after explicit consent from the Analyze action.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtGui import QScreen
from shutil import copyfileobj
from tempfile import NamedTemporaryFile

from rabu.application.ports import ScreenCapture
from rabu.desktop.icons import extensions_icon
from rabu.domain.models import HighlightTarget

__all__ = ["ApprovedFileCapture", "DemoCapture", "FullScreenCapture", "ScreenCapture"]


class DemoCapture:
    """Write deterministic fixture bytes to a temporary path for offline demos."""

    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.calls = 0

    def capture(self) -> Path:
        self.calls += 1
        with NamedTemporaryFile(prefix="rabu-demo-", suffix=".screen", delete=False) as handle:
            handle.write(self.payload)
            return Path(handle.name)


class ApprovedFileCapture:
    """Normalize one explicitly selected image to a temporary PNG."""

    def __init__(self, source: Path) -> None:
        self.source = source
        self.calls = 0

    def capture(self) -> Path:
        self.calls += 1
        with NamedTemporaryFile(prefix="rabu-approved-", suffix=".png", delete=False) as target:
            temporary_path = Path(target.name)
        try:
            from PySide6.QtGui import QImage

            image = QImage(str(self.source))
            if not image.isNull() and image.save(str(temporary_path)):
                return temporary_path
        except ImportError:
            pass
        temporary_path.unlink(missing_ok=True)
        with (
            self.source.open("rb") as source,
            NamedTemporaryFile(
                prefix="rabu-approved-", suffix=self.source.suffix or ".screen", delete=False
            ) as target,
        ):
            copyfileobj(source, target)
            return Path(target.name)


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
        from PySide6.QtCore import QBuffer, QIODevice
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
        buffer = QBuffer()
        try:
            if not buffer.open(QIODevice.OpenModeFlag.WriteOnly) or not image.save(buffer, "PNG"):
                raise RuntimeError("Windows screen capture could not be encoded")
            return bytes(buffer.data().data())
        finally:
            buffer.close()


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
