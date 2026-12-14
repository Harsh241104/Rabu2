"""Lightweight QPainter mascot widget for the Rabu desktop companion."""

from __future__ import annotations

import math
from typing import Protocol


class PetDisplay(Protocol):
    """UI boundary for updating the companion pet's expression state."""

    @property
    def state(self) -> str: ...

    def set_state(self, state: str) -> None: ...


_VALID_STATES = frozenset({"idle", "analyzing", "guiding", "waiting", "completed", "error"})


def create_pet_widget(parent: object | None = None) -> object:
    """Create the PySide6 QWidget that renders the mint backpack companion."""
    from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
    from PySide6.QtGui import (
        QColor,
        QHideEvent,
        QPainter,
        QPainterPath,
        QPaintEvent,
        QPen,
        QShowEvent,
    )
    from PySide6.QtWidgets import QWidget

    outline_color = QColor("#173a4c")

    class _PetWidget(QWidget):
        def __init__(self, widget_parent: QWidget | None = None) -> None:
            super().__init__(widget_parent)
            self._state = "idle"
            self._frame = 0
            self.setFixedSize(104, 80)
            self._timer = QTimer(self)
            self._timer.setInterval(66)
            self._timer.timeout.connect(self._tick)

        @property
        def state(self) -> str:
            return self._state

        def set_state(self, state: str) -> None:
            self._state = state if state in _VALID_STATES else "idle"
            if self._state == "analyzing" and self.isVisible():
                if not self._timer.isActive():
                    self._timer.start()
            else:
                self._timer.stop()
                self._frame = 0
            self.update()

        def showEvent(self, event: QShowEvent) -> None:
            super().showEvent(event)
            if self._state == "analyzing":
                self._timer.start()

        def hideEvent(self, event: QHideEvent) -> None:
            self._timer.stop()
            super().hideEvent(event)

        def _tick(self) -> None:
            self._frame += 1
            self.update()

        def paintEvent(self, _event: QPaintEvent) -> None:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            painter.scale(self.width() / 148, self.height() / 114)
            bob = math.sin(self._frame / 2.0) * 4.0 if self._state == "analyzing" else 0.0
            offset_x = 6.0
            offset_y = 2.0 + bob
            outline = QPen(
                outline_color,
                2.8,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )

            # Ground shadow (stays anchored while character bobs)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(135, 165, 185, 90))
            painter.drawEllipse(QRectF(offset_x + 25.0, 98.0, 82.0, 12.0))

            painter.save()
            painter.translate(offset_x, offset_y)

            self._draw_left_arm(painter, outline)
            self._draw_backpack(painter, outline)
            self._draw_body(painter, outline)
            self._draw_strap_and_right_arm(painter, outline)
            self._draw_face(painter, outline)

            painter.restore()

        def _draw_left_arm(self, painter: QPainter, outline: QPen) -> None:
            arm = QPainterPath()
            arm.moveTo(26.0, 56.0)
            arm.cubicTo(17.0, 62.0, 16.0, 77.0, 24.0, 78.0)
            arm.cubicTo(29.0, 78.0, 31.0, 70.0, 30.0, 62.0)
            arm.closeSubpath()
            painter.setPen(outline)
            arm_color = QColor("#e37381") if self._state == "error" else QColor("#3fd39d")
            painter.setBrush(arm_color)
            painter.drawPath(arm)

        def _draw_backpack(self, painter: QPainter, outline: QPen) -> None:
            # Top carry loop
            loop = QPainterPath()
            loop.moveTo(74.0, 21.0)
            loop.cubicTo(76.0, 9.0, 92.0, 10.0, 92.0, 24.0)
            loop.lineTo(86.0, 26.0)
            loop.cubicTo(86.0, 18.0, 80.0, 17.0, 79.0, 23.0)
            loop.closeSubpath()
            painter.setPen(outline)
            painter.setBrush(QColor("#2c8796"))
            painter.drawPath(loop)

            # Main backpack shell
            pack = QPainterPath()
            pack.moveTo(64.0, 22.0)
            pack.cubicTo(94.0, 17.0, 117.0, 36.0, 115.0, 68.0)
            pack.cubicTo(114.0, 84.0, 102.0, 95.0, 84.0, 94.0)
            pack.lineTo(66.0, 88.0)
            pack.closeSubpath()
            painter.setBrush(QColor("#2c8796"))
            painter.drawPath(pack)

            # Subtle inner shade & zipper track
            painter.save()
            painter.setClipPath(pack)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#216b78"))
            painter.drawEllipse(QRectF(82.0, 30.0, 42.0, 68.0))
            painter.restore()

            painter.setPen(outline)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(pack)

            zipper_arc = QPainterPath()
            zipper_arc.moveTo(86.0, 22.0)
            zipper_arc.cubicTo(101.0, 30.0, 106.0, 42.0, 105.0, 52.0)
            painter.setPen(QPen(outline_color, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawPath(zipper_arc)

            # Zipper pull
            painter.setPen(QPen(outline_color, 1.8))
            painter.setBrush(QColor("#c7dce5"))
            painter.drawRoundedRect(QRectF(102.0, 48.0, 6.0, 11.0), 2.5, 2.5)

            # Side pocket + flap
            pocket = QPainterPath()
            pocket.addRoundedRect(QRectF(97.0, 61.0, 15.0, 20.0), 5.0, 5.0)
            painter.setPen(outline)
            painter.setBrush(QColor("#369aa9"))
            painter.drawPath(pocket)
            painter.drawLine(QPointF(97.0, 68.0), QPointF(112.0, 68.0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(outline_color)
            painter.drawEllipse(QRectF(103.5, 71.0, 3.0, 3.0))

        def _draw_body(self, painter: QPainter, outline: QPen) -> None:
            body = QPainterPath()
            body.moveTo(60.0, 19.0)
            body.cubicTo(86.0, 19.0, 99.0, 36.0, 99.0, 60.0)
            body.cubicTo(99.0, 74.0, 96.0, 84.0, 93.0, 91.0)
            # Right stubby foot
            body.cubicTo(91.0, 100.0, 75.0, 101.0, 72.0, 91.0)
            body.cubicTo(65.0, 89.0, 55.0, 89.0, 49.0, 91.0)
            # Left stubby foot
            body.cubicTo(45.0, 100.0, 31.0, 99.0, 29.0, 88.0)
            body.cubicTo(24.0, 78.0, 22.0, 68.0, 22.0, 58.0)
            body.cubicTo(22.0, 34.0, 36.0, 19.0, 60.0, 19.0)
            body.closeSubpath()

            base_color = QColor("#ff9aa6") if self._state == "error" else QColor("#67efba")
            shade_color = QColor("#e37381") if self._state == "error" else QColor("#3ecc99")
            belly_color = QColor("#ffe3e7") if self._state == "error" else QColor("#d9fbf0")

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(base_color)
            painter.drawPath(body)

            # Clipped shading + belly patch + glossy forehead reflection
            painter.save()
            painter.setClipPath(body)

            shade = QPainterPath()
            shade.moveTo(95.0, 28.0)
            shade.cubicTo(106.0, 58.0, 95.0, 95.0, 64.0, 102.0)
            shade.lineTo(108.0, 104.0)
            shade.lineTo(108.0, 25.0)
            shade.closeSubpath()
            painter.setBrush(shade_color)
            painter.drawPath(shade)

            # Soft rim highlight on left edge
            painter.setBrush(QColor(235, 255, 248, 125))
            painter.drawEllipse(QRectF(21.0, 32.0, 9.0, 44.0))

            # Belly patch
            painter.setBrush(belly_color)
            painter.drawEllipse(QRectF(36.0, 64.0, 38.0, 32.0))

            # Glossy forehead highlights
            painter.save()
            painter.translate(39.0, 31.0)
            painter.rotate(-36.0)
            painter.setBrush(QColor(255, 255, 255, 210))
            painter.drawRoundedRect(QRectF(-7.0, -3.0, 14.0, 6.0), 3.0, 3.0)
            painter.restore()
            painter.setBrush(QColor(255, 255, 255, 210))
            painter.drawEllipse(QRectF(30.0, 38.0, 4.0, 4.0))

            painter.restore()

            # Crisp dark outline over body
            painter.setPen(outline)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(body)

        def _draw_strap_and_right_arm(self, painter: QPainter, outline: QPen) -> None:
            # Curved backpack strap
            strap = QPainterPath()
            strap.moveTo(89.0, 48.0)
            strap.cubicTo(71.0, 52.0, 70.0, 75.0, 86.0, 81.0)
            strap.cubicTo(92.0, 82.0, 95.0, 78.0, 93.0, 74.0)
            strap.cubicTo(81.0, 70.0, 81.0, 56.0, 93.0, 52.0)
            strap.closeSubpath()
            painter.setPen(outline)
            painter.setBrush(QColor("#2c8796"))
            painter.drawPath(strap)

            # Right stubby arm overlapping strap
            arm = QPainterPath()
            arm.moveTo(86.0, 51.0)
            arm.cubicTo(97.0, 54.0, 102.0, 72.0, 95.0, 77.0)
            arm.cubicTo(88.0, 79.0, 81.0, 68.0, 84.0, 54.0)
            arm.cubicTo(84.0, 52.0, 85.0, 51.0, 86.0, 51.0)
            arm.closeSubpath()
            arm_color = QColor("#ff8e9c") if self._state == "error" else QColor("#59e6b0")
            painter.setBrush(arm_color)
            painter.drawPath(arm)

        def _draw_face(self, painter: QPainter, _outline: QPen) -> None:
            if self._state == "completed":
                eye_pen = QPen(outline_color, 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                painter.setPen(eye_pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                for ex in (37.0, 59.0):
                    arc = QPainterPath()
                    arc.moveTo(ex, 51.0)
                    arc.quadTo(ex + 5.0, 44.0, ex + 10.0, 51.0)
                    painter.drawPath(arc)
            elif self._state == "waiting":
                eye_pen = QPen(outline_color, 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                painter.setPen(eye_pen)
                painter.drawLine(QPointF(37.0, 50.0), QPointF(46.0, 50.0))
                painter.drawLine(QPointF(59.0, 50.0), QPointF(68.0, 50.0))
            elif self._state == "error":
                eye_pen = QPen(outline_color, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                painter.setPen(eye_pen)
                for ex in (38.0, 60.0):
                    painter.drawLine(QPointF(ex, 45.0), QPointF(ex + 7.0, 52.0))
                    painter.drawLine(QPointF(ex + 7.0, 45.0), QPointF(ex, 52.0))
            else:
                # Big glossy dark eyes with two catchlights
                painter.setPen(Qt.PenStyle.NoPen)
                for ex, ew in ((37.0, 10.0), (59.0, 11.0)):
                    painter.setBrush(outline_color)
                    painter.drawRoundedRect(QRectF(ex, 44.0, ew, 12.0), 5.0, 5.0)
                    painter.setBrush(QColor("#ffffff"))
                    painter.drawEllipse(QRectF(ex + 2.0, 46.0, 4.0, 4.0))
                    painter.drawEllipse(QRectF(ex + ew - 3.5, 51.5, 2.0, 2.0))

            # Mouth
            if self._state == "waiting":
                painter.setPen(
                    QPen(outline_color, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                )
                painter.drawLine(QPointF(51.0, 58.0), QPointF(56.0, 58.0))
            elif self._state == "error":
                painter.setPen(
                    QPen(outline_color, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                )
                painter.setBrush(Qt.BrushStyle.NoBrush)
                frown = QPainterPath()
                frown.moveTo(49.0, 61.0)
                frown.quadTo(53.5, 56.0, 58.0, 61.0)
                painter.drawPath(frown)
            else:
                mouth = QPainterPath()
                mouth.moveTo(49.0, 55.0)
                mouth.quadTo(53.5, 54.0, 58.0, 55.0)
                mouth.cubicTo(59.0, 63.0, 48.0, 63.0, 49.0, 55.0)
                mouth.closeSubpath()
                painter.setPen(QPen(outline_color, 1.8))
                painter.setBrush(outline_color)
                painter.drawPath(mouth)
                # Cute pink tongue
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#ff8ea3"))
                painter.drawEllipse(QRectF(50.8, 57.5, 5.4, 3.2))

    widget_parent = parent if isinstance(parent, QWidget) else None
    return _PetWidget(widget_parent)
