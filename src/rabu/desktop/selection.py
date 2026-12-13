"""Choose bounds without reading pixels. Only the final Analyze button approves capture."""

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class RegionDialog(QDialog):
    def __init__(self, screen):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.setWindowTitle("Select an area to analyze")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setScreen(screen)
        self.setGeometry(screen.geometry())
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.origin: QPoint | None = None
        self.area = QRect()
        self.hint = QLabel("Drag a rectangle. Only the selected pixels will be shared.")
        self.hint.setStyleSheet("background:#081228;color:white;padding:10px;border-radius:8px")
        self.accept_button = QPushButton("Analyze selection")
        self.accept_button.setStyleSheet("background:#19d9a5;color:#081228;padding:10px")
        self.accept_button.setEnabled(False)
        self.accept_button.clicked.connect(self.accept)
        cancel = QPushButton("Cancel (Esc)")
        cancel.clicked.connect(self.reject)
        row = QHBoxLayout()
        row.addStretch()
        for widget in (self.hint, self.accept_button, cancel):
            row.addWidget(widget)
        row.addStretch()
        layout = QVBoxLayout(self)
        layout.addLayout(row)
        layout.addStretch()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.origin = event.position().toPoint()
            self.area = QRect()
            self.accept_button.setEnabled(False)
            self.update()

    def mouseMoveEvent(self, event):
        if self.origin is not None:
            end = event.position().toPoint()
            x, y = sorted((self.origin.x(), end.x())), sorted((self.origin.y(), end.y()))
            self.area = QRect(QPoint(x[0], y[0]), QPoint(x[1], y[1])).intersected(self.rect())
            self.hint.setText(
                f"{self.area.width()} x {self.area.height()} | Release to review, drag again to adjust"
            )
            self.update()

    def mouseReleaseEvent(self, event):
        if self.origin is not None:
            self.mouseMoveEvent(event)
            self.origin = None
            valid = min(self.area.width(), self.area.height()) >= 16
            self.accept_button.setEnabled(valid)
            self.hint.setText(
                "Only this region will be shared. Drag again to adjust."
                if valid
                else "Select at least 16 x 16 pixels."
            )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(6, 16, 30, 105))
        if not self.area.isEmpty():
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.fillRect(self.area, QColor(0, 0, 0, 1))
            painter.setPen(QPen(QColor("#19d9a5"), 3))
            painter.drawRect(self.area.adjusted(1, 1, -1, -1))
        painter.end()
