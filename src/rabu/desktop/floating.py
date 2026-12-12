"""Transparent companion launcher. All analysis stays in the tutor panel."""

from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QContextMenuEvent, QFocusEvent, QKeyEvent, QMouseEvent, QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QVBoxLayout, QWidget


class FloatingPet(QWidget):
    requested = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(212, 208)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Rabu. Press Enter for tutor or Shift F10 for shortcuts.")
        self.setToolTip("Open tutor · Drag to move · Right-click for shortcuts")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._press: QPoint | None = None
        self._offset = QPoint()
        self._dragging = False
        self.bubble = QLabel()
        self.bubble.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bubble.setTextFormat(Qt.TextFormat.PlainText)
        self.bubble.setStyleSheet(
            "background:rgba(255,255,255,242); color:#153446; border:1px solid #a6d9d4; border-radius:14px; font:600 13px 'Segoe UI'; padding:8px;"
        )
        self.sprite = QLabel()
        self.sprite.setFixedSize(166, 166)
        self.sprite.setScaledContents(True)
        self.sprite.setPixmap(QPixmap(str(Path(__file__).with_name("companion.png"))))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        layout.addWidget(self.bubble)
        layout.addStretch()
        layout.addWidget(self.sprite, alignment=Qt.AlignmentFlag.AlignHCenter)
        for label in (self.bubble, self.sprite):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.bubble.hide)
        self.menu = QMenu(self)
        self.menu.setStyleSheet("""
        QMenu { background:#1c2736; color:#f4fbff; border:1px solid #395563; padding:6px; }
        QMenu::item { padding:7px 26px 7px 12px; border-radius:5px; }
        QMenu::item:selected { background:#67efba; color:#102836; }
        QMenu::separator { height:1px; margin:4px; background:#395563; }
        """)
        for name in (
            "Open tutor",
            "Analyze options",
            "Saved plans",
            "History",
            "Verify Python",
            "Settings",
            "Exit",
        ):
            if name in ("Saved plans", "Exit"):
                self.menu.addSeparator()
            action = self.menu.addAction(name)
            action.triggered.connect(lambda checked=False, title=name: self.requested.emit(title))

    def say(self, text: str) -> None:
        self.bubble.setText(text)
        self.bubble.show()
        self.timer.start(3600)

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        if event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason):
            self.say("Enter to open tutor")

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.requested.emit("Open tutor")
        elif event.key() == Qt.Key.Key_Menu or (
            event.key() == Qt.Key.Key_F10 and event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        ):
            self.menu.popup(self.mapToGlobal(self.rect().center()))
        else:
            super().keyPressEvent(event)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        self.menu.popup(event.globalPos())

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press = event.globalPosition().toPoint()
            self._offset = self._press - self.window().pos()
            self._dragging = False

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._press is None:
            return
        pos = event.globalPosition().toPoint()
        if (pos - self._press).manhattanLength() >= QApplication.startDragDistance():
            self._dragging = True
        if self._dragging:
            self.window().move(pos - self._offset)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._press is not None:
            self._press = None
            if not self._dragging:
                self.requested.emit("Open tutor")
