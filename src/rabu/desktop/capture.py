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
    extensions_target: HighlightTarget | None = None

    def capture(self) -> bytes:
        from PySide6.QtCore import QBuffer, QIODevice
        from PySide6.QtGui import QGuiApplication

        screen = self.screen or QGuiApplication.primaryScreen()
        if screen is None:
            raise RuntimeError("no Windows screen is available for capture")
        image = screen.grabWindow(0)
        if image.isNull():
            raise RuntimeError("Windows screen capture returned an empty image")
        self.extensions_target = extensions_icon(image)
        buffer = QBuffer()
        try:
            if not buffer.open(QIODevice.OpenModeFlag.WriteOnly) or not image.save(buffer, "PNG"):
                raise RuntimeError("Windows screen capture could not be encoded")
            return bytes(buffer.data())
        finally:
            buffer.close()
