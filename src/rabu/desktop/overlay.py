"""Highlight overlay boundary independent of the Windows UI toolkit."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from rabu.domain.models import HighlightTarget


@dataclass(frozen=True, slots=True)
class HighlightState:
    target: HighlightTarget
    instruction: str


class InMemoryOverlay:
    """Test/demo overlay state consumed later by a PySide6 renderer."""

    def __init__(self) -> None:
        self.current: HighlightState | None = None

    def show(
        self, target: HighlightTarget | None, instruction: str, step_number: int | None = None
    ) -> None:
        self.current = HighlightState(target, instruction) if target else None

    def clear(self) -> None:
        self.current = None


try:  # Optional desktop dependency; headless/demo imports remain lightweight.
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import QWidget
except ImportError:  # pragma: no cover - exercised only when desktop extras are absent.
    ScreenHighlightOverlay: Any = None
else:

    class ScreenHighlightOverlay(QWidget):  # type: ignore[no-redef]
        """Click-through, always-on-top normalized-coordinate highlight window."""

        def __init__(self, screen: object | None = None) -> None:
            super().__init__(None)
            self._screen: Any = screen
            self._target: HighlightTarget | None = None
            self._step_number: int | None = None
            self.setWindowFlags(
                Qt.WindowType.FramelessWindowHint
                | Qt.WindowType.WindowStaysOnTopHint
                | Qt.WindowType.Tool
                | Qt.WindowType.WindowTransparentForInput
            )
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            self._sync_geometry()

        def bind_display(self, screen: object) -> None:
            self.clear()
            self._screen = screen
            self._sync_geometry()

        def _active_screen(self) -> Any:
            if self._screen is not None:
                return self._screen
            from PySide6.QtGui import QGuiApplication

            return QGuiApplication.primaryScreen()

        def _sync_geometry(self) -> None:
            screen = self._active_screen()
            if screen is not None:
                # Resolve the destination scale before applying its logical coordinates.
                if self.screen() != screen:
                    self.setScreen(screen)
                self.setGeometry(screen.geometry())

        @staticmethod
        def map_target(target: HighlightTarget, width: int, height: int) -> QRectF:
            return QRectF(
                width * target.x / 1000,
                height * target.y / 1000,
                width * target.width / 1000,
                height * target.height / 1000,
            )

        def show(  # type: ignore[override]
            self,
            target: HighlightTarget | None,
            instruction: str = "",
            step_number: int | None = None,
        ) -> None:
            del instruction
            from PySide6.QtGui import QGuiApplication

            if self._screen is not None and self._screen not in QGuiApplication.screens():
                self.clear()
                return
            self._target = target
            self._step_number = step_number
            self._sync_geometry()
            if target is None:
                self.hide()
                return
            super().show()
            self.update()

        def clear(self) -> None:
            self._target = None
            self._step_number = None
            self.hide()
            self.update()

        def closeEvent(self, event: object) -> None:
            self.clear()
            event.accept()  # type: ignore[attr-defined]

        def badge_rect(self, rect: QRectF) -> QRectF:
            x = rect.right() + 6
            if x + 28 > self.width():
                x = rect.left() - 34
                if x < 0:
                    y = (
                        rect.bottom() + 6
                        if rect.bottom() + 34 <= self.height()
                        else rect.top() - 34
                    )
                    return QRectF(
                        max(0, min(rect.center().x() - 14, self.width() - 28)), max(0, y), 28, 28
                    )
            y = min(max(0.0, rect.center().y() - 14), self.height() - 28)
            return QRectF(max(0.0, x), y, 28, 28)

        def paintEvent(self, event: object) -> None:
            del event
            if self._target is None:
                return
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(QColor(255, 190, 40, 235), 4)
            painter.setPen(pen)
            rect = self.map_target(self._target, self.width(), self.height())
            # Keep the stroke inside the screen, even at the four edges.
            bounds = QRectF(self.rect()).adjusted(2, 2, -2, -2)
            stroke = rect.adjusted(-3, -3, 3, 3).intersected(bounds)
            # Dark keyline keeps the gold outline legible over light controls.
            radius = min(8, stroke.width() / 3, stroke.height() / 3)
            painter.setPen(QPen(QColor("#102735"), 7))
            painter.drawRoundedRect(stroke, radius, radius)
            painter.setPen(pen)
            painter.drawRoundedRect(stroke, radius, radius)
            if self._step_number is not None:
                badge = self.badge_rect(rect)
                painter.setBrush(QColor(255, 190, 40, 235))
                painter.drawEllipse(badge)
                painter.setPen(QColor(30, 25, 10))
                painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, str(self._step_number))
            painter.end()
