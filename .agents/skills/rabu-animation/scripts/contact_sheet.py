"""Render the actual Qt motion frames without opening a tutor or touching the screen."""

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))
from rabu.features.fird.floating import Mascot


def main():
    app = QApplication([])
    tile = Mascot()
    tile.sound = False
    states = ("idle", "wave", "reach", "point", "analyzing", "completed", "error", "sleep", "blink", "walk", "curious", "stretch", "yawn", "play")
    result = QPixmap(1000, len(states) * 100)
    result.fill(QColor("#10243b"))
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.setPen(Qt.GlobalColor.white)
    for row, state in enumerate(states):
        y = row * 100
        painter.drawText(8, y + 51, state)
        tile.pose = state
        sequence = tile.sequences[state]
        for col in range(9):
            frame = round((len(sequence) - 1) * col / 8)
            tile._draw(sequence[frame], frame / len(sequence))
            painter.drawPixmap(100 + col * 100, y, 100, 100, tile.pixmap())
    painter.end()
    if not result.save(sys.argv[1]):
        raise OSError("Could not save contact sheet")
    app.quit()


if __name__ == "__main__":
    main()
