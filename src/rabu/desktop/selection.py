"""Choose bounds without reading pixels. Only the final Analyze button approves capture."""

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen, QScreen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class RegionDialog(QDialog):
    def __init__(self, screen: QScreen) -> None:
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

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.origin = event.position().toPoint()
            self.area = QRect()
            self.accept_button.setEnabled(False)
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.origin is not None:
            end = event.position().toPoint()
            x, y = sorted((self.origin.x(), end.x())), sorted((self.origin.y(), end.y()))
            self.area = QRect(QPoint(x[0], y[0]), QPoint(x[1], y[1])).intersected(self.rect())
            self.hint.setText(
                f"{self.area.width()} x {self.area.height()} | Release to review, drag again to adjust"
            )
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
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

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(6, 16, 30, 105))
        if not self.area.isEmpty():
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.fillRect(self.area, QColor(0, 0, 0, 1))
            painter.setPen(QPen(QColor("#19d9a5"), 3))
            painter.drawRect(self.area.adjusted(1, 1, -1, -1))
        painter.end()


def review_upload(parent: QWidget, data: bytes, destination: str) -> bool:
    """Show masked pixels at native size. Dismissal or timeout means no upload."""
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QScrollArea

    pixels = QPixmap()
    if not pixels.loadFromData(data, "PNG"):
        return False
    dialog = QDialog(parent)
    dialog.setWindowTitle("Review before sharing")
    layout = QVBoxLayout(dialog)
    message = QLabel(
        destination.splitlines()[0]
        + "\nReview all rows before sending. If anything private remains, cancel and select a smaller area. This review expires in 55 seconds."
    )
    message.setTextFormat(Qt.TextFormat.PlainText)
    message.setWordWrap(True)
    layout.addWidget(message)
    image = QLabel()
    image.setPixmap(pixels)
    image.adjustSize()
    scroll = QScrollArea()
    scroll.setWidget(image)
    layout.addWidget(scroll)
    buttons = QHBoxLayout()
    cancel = QPushButton("Cancel")
    cancel.clicked.connect(dialog.reject)
    cancel.setDefault(True)
    send = QPushButton("Send reviewed image")
    send.setAutoDefault(False)
    send.clicked.connect(dialog.accept)
    buttons.addWidget(cancel)
    buttons.addWidget(send)
    layout.addLayout(buttons)
    area = parent.screen().availableGeometry()
    dialog.resize(min(900, int(area.width() * 0.85)), min(680, int(area.height() * 0.85)))
    timer = QTimer(dialog)
    timer.setSingleShot(True)
    timer.timeout.connect(dialog.reject)
    timer.start(55000)
    try:
        return dialog.exec() == QDialog.DialogCode.Accepted
    finally:
        timer.stop()
        image.clear()
        dialog.deleteLater()
