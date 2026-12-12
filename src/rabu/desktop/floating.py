"""Transparent companion launcher. All analysis stays in the tutor panel."""

from datetime import datetime
from math import pi, sin
from pathlib import Path
from typing import ClassVar

from PySide6.QtCore import QPoint, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import (
    QContextMenuEvent,
    QFocusEvent,
    QHideEvent,
    QIcon,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPixmap,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)


class Mascot(QLabel):
    """Short, event-driven pose sequences. Only visible analysis loops."""

    poses: ClassVar[dict[str, int]] = {
        "idle": 0,
        "blink": 1,
        "wave": 2,
        "reach": 3,
        "waiting": 4,
        "completed": 6,
        "error": 7,
        "guiding": 0,
        "analyzing": 4,
        "point": 8,
        "sleep": 5,
    }
    sequences: ClassVar[dict[str, tuple[int, ...]]] = {
        "blink": (0, 0, 1, 0, 0, 1),
        "reach": (0, 8, 3, 3),
        "wave": (8, 3, 2, 2, 3, 2, 2, 3, 8, 0, 1, 0),
        "guiding": (1, 0),
        "completed": (3, 6, 6, 6),
        "error": (1, 7),
        "waiting": (1, 4),
        "point": (3, 8),
        "analyzing": (4, 4, 4, 4, 1, 4, 4, 4, 4, 4, 4, 4),
    }

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(88, 88)
        self.setScaledContents(True)
        self.sheet = QPixmap(str(Path(__file__).with_name("companion.png")))
        self.pose = "idle"
        self.quiet = False
        self._frame = 0
        self._timer = QTimer(self)
        self._timer.setInterval(90)
        self._timer.timeout.connect(self._tick)
        self._draw(0)

    @property
    def state(self) -> str:
        return "guiding" if self.pose == "point" else self.pose

    def _draw(self, index: int, lift: int = 0) -> None:
        tile = self.sheet.copy((index % 3) * 256, (index // 3) * 256, 256, 256)
        if lift:
            frame = QPixmap(256, 256)
            frame.fill(Qt.GlobalColor.transparent)
            painter = QPainter(frame)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawPixmap(0, -lift, 256, 256 + lift, tile)
            painter.end()
            tile = frame
        self.setPixmap(tile)

    def set_state(self, state: str) -> None:
        self.pose = state
        self._frame = 0
        self._timer.stop()
        if self.isVisible() and not self.quiet and state in self.sequences:
            self._timer.start()
            self._tick()
        else:
            self._draw(self.poses.get(state, 0))

    def _tick(self) -> None:
        frames = self.sequences[self.pose]
        self._draw(frames[self._frame], round(5 * sin(pi * self._frame / len(frames)) ** 2))
        self._frame += 1
        if self._frame == len(frames):
            self._frame = 0
            if self.state != "analyzing":
                self._timer.stop()
                if self.state == "wave":
                    self.pose = "idle"
                self._draw(self.poses[self.pose])

    def hideEvent(self, event: QHideEvent) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.set_state(self.pose)


class FloatingPet(QWidget):
    requested = Signal(str)

    def __init__(self, demo: bool = False) -> None:
        super().__init__()
        self.demo = demo
        self.prefs = None if demo else QSettings(".data/companion.ini", QSettings.Format.IniFormat)
        self.rest = QTimer(self)
        self.rest.setSingleShot(True)
        self.rest.timeout.connect(self._sleep)
        self.study = QTimer(self)
        self.study.setSingleShot(True)
        self.study.timeout.connect(self._break_due)
        self.tray: QSystemTrayIcon | None = None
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
        self.bubble.setFixedHeight(36)
        self.sprite = Mascot()
        size = self.prefs.value("size", "166") if self.prefs else "166"
        self.resize_pet(int(size) if size in ("130", "166", "206") else 166)
        self.sprite.quiet = bool(self.prefs and self.prefs.value("quiet", "no") == "yes")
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
            "Study",
            "Saved plans",
            "History",
            "Verify Python",
            "Settings",
            "Preview emotions",
            "Shortcuts",
            "Exit",
        ):
            if name == "Study" and demo:
                continue
            if name in ("Saved plans", "Exit"):
                self.menu.addSeparator()
            if name == "Exit":
                self.menu.addAction("Minimize to tray").triggered.connect(self.minimize)
                sizes = self.menu.addMenu("Pet size")
                for label, pixels in (("Small", 130), ("Medium", 166), ("Large", 206)):
                    sizes.addAction(label).triggered.connect(
                        lambda checked=False, n=pixels: self.requested.emit(str(n))
                    )
                quiet = self.menu.addAction("Quiet mode")
                quiet.setCheckable(True)
                quiet.setChecked(self.sprite.quiet)
                quiet.toggled.connect(self._quiet)
                self.focus_action = self.menu.addAction("Start 25-minute focus")
                self.focus_action.triggered.connect(self.toggle_study)
                self.menu.addSeparator()
            action = self.menu.addAction(name)
            action.triggered.connect(lambda checked=False, title=name: self.requested.emit(title))

    def resize_pet(self, pixels: int) -> None:
        self.setFixedSize(212, pixels + 42)
        self.sprite.setFixedSize(pixels, pixels)

    def _quiet(self, quiet: bool) -> None:
        self.sprite.quiet = quiet
        if self.prefs:
            self.prefs.setValue("quiet", "yes" if quiet else "no")
        self.sprite.set_state(
            "idle" if self.sprite.state in ("sleep", "wave") else self.sprite.pose
        )
        self.requested.emit("Quiet mode")
        if quiet:
            self.bubble.hide()

    def toggle_study(self) -> None:
        if self.study.isActive():
            self.study.stop()
            self.focus_action.setText("Start 25-minute focus")
            self.say("Focus timer stopped")
        else:
            self.study.start(25 * 60 * 1000)
            self.focus_action.setText("Cancel focus timer")
            self.say("25 minutes of focus")

    def _break_due(self) -> None:
        self.focus_action.setText("Start 25-minute focus")
        self.requested.emit("Break due")

    def _sleep(self) -> None:
        if self.isVisible() and not self.sprite.quiet and self.sprite.state == "idle":
            self.sprite.set_state("sleep")

    def greet(self, state: str) -> None:
        self.rest.stop()
        if state == "idle":
            if not self.sprite.quiet:
                hour = datetime.now().hour
                greeting = (
                    "Hi, I'm Rabu!"
                    if self.demo
                    else (
                        "Good morning!"
                        if hour < 12
                        else "Good afternoon!"
                        if hour < 18
                        else "Good evening!"
                    )
                )
                self.say(greeting + " Click to open")
                self.rest.start(90000)
                self.sprite.set_state("wave")
            else:
                self.sprite.set_state("idle")
        else:
            self.sprite.set_state(state)
            self.say(
                {
                    "analyzing": "Preparing guidance...",
                    "completed": "Nice work! View summary",
                    "error": "Open tutor to try again",
                }.get(state, "Click to resume guidance")
            )

    def minimize(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.window().showMinimized()
            return
        if self.tray is None:
            self.tray = QSystemTrayIcon(QIcon(self.sprite.pixmap()), self)
            self.tray.setToolTip("Rabu - click to restore")
            self.tray.activated.connect(self._restore)
            menu = QMenu(self)
            menu.addAction("Restore Rabu").triggered.connect(self.restore)
            menu.addAction("Exit").triggered.connect(self.window().close)
            self.tray.setContextMenu(menu)
        self.tray.show()
        self.window().hide()

    def _restore(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.restore()

    def restore(self) -> None:
        self.window().showNormal()
        self.window().raise_()
        self.window().activateWindow()
        if self.tray:
            self.tray.hide()

    def say(self, text: str) -> None:
        self.bubble.setText(text)
        self.bubble.setAccessibleName(text)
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
            screen = QApplication.screenAt(pos) or self.screen()
            area = screen.availableGeometry()
            target = pos - self._offset
            self.window().move(
                max(area.left(), min(target.x(), area.right() - self.window().width() + 1)),
                max(area.top(), min(target.y(), area.bottom() - self.window().height() + 1)),
            )

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._press is not None:
            self._press = None
            if self._dragging and self.prefs:
                self.prefs.setValue("position", self.window().pos())
            if not self._dragging:
                self.requested.emit("Open tutor")


class EmotionPreview(QDialog):
    """A local gallery isolated from the tutor, preferences and capture."""

    entries = (
        ("Idle", "idle", "Resting between actions"),
        ("Blinking", "blink", "A brief transition during greetings and guidance"),
        ("Waving", "wave", "Opening greeting when quiet mode is off"),
        ("Reaching", "reach", "Part of waving, pointing and celebrating"),
        ("Thinking", "analyzing", "Analyzing or repeating guidance"),
        ("Sleeping", "sleep", "After 90 seconds in the idle pet view"),
        ("Celebrating", "completed", "Finishing guidance or ending a session"),
        ("Error", "error", "When an analysis fails"),
        ("Pointing", "point", "Workflow step with a visible highlight"),
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Rabu - Emotion preview")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.setStyleSheet("""
        QDialog { background:#081228; }
        QLabel { color:#d9fbf0; font: 13px "Segoe UI"; background:transparent; }
        QLabel#heading { font: 600 19px "Segoe UI"; }
        QPushButton { background:#102b43; color:#e7f7ff; border:1px solid #285268;
                      border-radius:12px; padding:7px; font: 600 13px "Segoe UI"; }
        QPushButton:hover { background:#193e55; }
        QPushButton:checked, QPushButton#play {background:#67efba; color:#102c38;}
        QPushButton:focus { border:2px solid #ffce82; }
        """)
        main = QVBoxLayout(self)
        main.setContentsMargins(16, 14, 16, 14)
        row = QHBoxLayout()
        heading = QLabel("Rabu's emotions")
        heading.setObjectName("heading")
        row.addWidget(heading)
        row.addStretch()
        self.play = QPushButton("Play all")
        self.play.setObjectName("play")
        self.play.setAutoDefault(False)
        self.play.clicked.connect(self.toggle)
        row.addWidget(self.play)
        main.addLayout(row)
        grid = QGridLayout()
        grid.setSpacing(7)
        main.addLayout(grid)
        self.buttons: list[QPushButton] = []
        self.captions: list[QLabel] = []
        self.tiles: list[Mascot] = []
        self.index = -1
        self.cycle = QTimer(self)
        self.cycle.setInterval(1800)
        self.cycle.timeout.connect(self.advance)
        for i, (label, pose, description) in enumerate(self.entries):
            button = QPushButton()
            button.setAutoDefault(False)
            button.setCheckable(True)
            button.setAccessibleName(label)
            button.setToolTip(description)
            button.setFixedSize(132, 120)
            content = QVBoxLayout(button)
            content.setContentsMargins(2, 0, 2, 7)
            content.setSpacing(0)
            tile = Mascot(button)
            tile.setFixedSize(96, 96)
            tile.quiet = True
            tile.set_state(pose)
            caption = QLabel(label)
            self.captions.append(caption)
            for child in (tile, caption):
                child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                content.addWidget(child, alignment=Qt.AlignmentFlag.AlignCenter)
            button.clicked.connect(lambda checked=False, n=i: self.select(n))
            self.buttons.append(button)
            self.tiles.append(tile)
            grid.addWidget(button, i // 3, i % 3)
        self.detail = QLabel("Pick a pose to preview it, or play all nine.")
        self.detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.detail.setFixedHeight(35)
        self.detail.setWordWrap(True)
        main.addWidget(self.detail)

    def select(self, index: int, *, automatic: bool = False) -> None:
        if not automatic:
            self.stop()
        self.index = index
        for i, (label, pose, description) in enumerate(self.entries):
            active = i == index
            self.buttons[i].setChecked(active)
            self.captions[i].setStyleSheet("color:#102c38" if active else "color:#e7f7ff")
            self.tiles[i].quiet = not active
            self.tiles[i].set_state(pose)
            if active:
                self.detail.setText(description)

    def stop(self) -> None:
        self.cycle.stop()
        self.play.setText("Play all")
        if self.index >= 0:
            tile = self.tiles[self.index]
            tile.quiet = True
            tile.set_state(self.entries[self.index][1])

    def toggle(self) -> None:
        if self.cycle.isActive():
            self.stop()
        else:
            self.select(0, automatic=True)
            self.play.setText("Stop")
            self.cycle.start()

    def advance(self) -> None:
        if self.index + 1 == len(self.entries):
            self.stop()
        else:
            self.select(self.index + 1, automatic=True)

    def hideEvent(self, event: QHideEvent) -> None:
        self.stop()
        super().hideEvent(event)
