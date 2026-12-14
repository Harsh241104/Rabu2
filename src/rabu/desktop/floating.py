"""Transparent companion launcher. All analysis stays in the tutor panel."""

import sqlite3
from collections.abc import Callable, Sequence
from datetime import datetime
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
from random import Random
from typing import ClassVar, Protocol
from uuid import uuid4

from PySide6.QtCore import QEvent, QLockFile, QPoint, QPointF, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import (
    QActionGroup,
    QColor,
    QContextMenuEvent,
    QFocusEvent,
    QHideEvent,
    QIcon,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QShowEvent,
    QTransform,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from rabu.desktop.avatars import AVATARS, CLIPS, DIRECTIONS, golden_frame
from rabu.reminders import Reminders, greeting


@lru_cache(maxsize=1)
def _atlas() -> QImage:
    """Share one decoded image across the tutor, desktop pet and gallery."""
    return QImage(str(Path(__file__).with_name("companion.png")))


class Mascot(QLabel):
    """Shared pre-rendered poses with a slow breathing cadence between gestures."""

    poses: ClassVar[dict[str, int]] = {
        "glance": 82,
        "stretch": 85,
        "yawn": 87,
        "curious": 80,
        "play": 6,
        "walk": 68,
        "run": 68,
        "sad": 83,
        "idle": 0,
        "blink": 1,
        "wave": 2,
        "reach": 43,
        "waiting": 4,
        "completed": 6,
        "error": 7,
        "guiding": 0,
        "analyzing": 4,
        "point": 30,
        "sleep": 5,
    }
    sequences: ClassVar[dict[str, tuple[int, ...]]] = {
        "idle": (0, 0, 9, 9, 10, 11, 11, 10, 9, 10, 11, 10, 9, 0, 12, 1, 12, 0),
        "blink": (0, 0, 12, 1, 12, 0, 0, 0, 0, 0, 0, 17, 12, 1, 12, 0),
        "glance": (0, 82, 82, 82, 82, 17, 12, 1, 12, 83, 83, 83, 17, 0),
        "stretch": (0, 12, 16, 84, 84, 85, 85, 85, 85, 85, 85, 84, 84, 16, 12, 0),
        "yawn": (0, 12, 86, 86, 87, 87, 87, 87, 87, 87, 87, 87, 86, 86, 12, 1, 12, 0),
        "curious": (0, 80, 80, 80, 17, 82, 82, 82, 81, 81, 81, 12, 1, 12, 0),
        "play": (17, 12, 16, 84, 6, 6, 84, 16, 17, 0),
        # The native sheet faces left. Play the planted phase toward the right.
        "walk": (68, *range(79, 68, -1)),
        "run": (68, *range(79, 68, -1)),
        "sad": (0, 12, 83, 83, 83, 5, 5, 83, 83, 83, 83, 83),
        "reach": tuple(range(31, 56)),
        "wave": (16, 8, 3, 14, 2, 15, 2, 14, 2, 15, 2, 14, 3, 8, 16, 0, 12, 1, 12, 0),
        "guiding": (12, 1, 12, 0),
        "completed": (0, 12, 16, 3, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6),
        "error": (12, 1, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7),
        "waiting": (17, 4, 4, 4, 13, 13, 13, 13, 4, 4, 4, 4, 4, 4, 4),
        "point": (*range(18, 31), *(30,) * 8),
        "analyzing": (
            4,
            4,
            4,
            4,
            13,
            13,
            13,
            13,
            13,
            13,
            13,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
        ),
        "sleep": (5,) * 22,
    }

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(88, 88)
        self.setScaledContents(True)
        self._last_index = -1
        self.avatar = "classic"
        self.direction = "UpRight"
        self.leftward = False
        self.look: int | None = None
        self.rng = Random(0)
        self.sheet = _atlas()
        self._breath = QTimer(self)
        self._breath.setSingleShot(True)
        self._breath.timeout.connect(self._rest_frame)
        self._phase = self._lid = 0
        self._blink = False
        self.pose = "idle"
        self.quiet = False
        self._was_quiet = False
        self.sound = True
        self._playing = False
        self._frame = 0
        self._timer = QTimer(self)
        self._timer.setInterval(75)
        self._timer.timeout.connect(self._tick)
        self._draw(0)

    @property
    def state(self) -> str:
        return "guiding" if self.pose in ("point", "reach") else self.pose

    def _snore(self, play: bool) -> None:
        if not play and not self._playing:
            return
        try:
            import winsound

            if play:
                winsound.PlaySound(
                    str(Path(__file__).with_name("snore.wav")),
                    winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
                )
            else:
                winsound.PlaySound(None, 0)
            self._playing = play
        except (ImportError, RuntimeError):
            self._playing = False

    def set_avatar(self, avatar: str) -> None:
        if avatar not in AVATARS or avatar == self.avatar:
            return
        # Preserve the pose, playback position, sleep sound and active timers.
        progress = self._frame / len(self._frames()) if self._timer.isActive() else None
        self.avatar = avatar
        self._transition: tuple[int, ...] = ()
        if progress is not None:
            frames = self._frames()
            self._frame = min(len(frames) - 1, int(progress * len(frames)))
            self._timer.setInterval(self._interval())
            self._draw(frames[self._frame], progress)
        else:
            self._draw(self.poses.get(self.pose, 0))

    def _frames(self) -> Sequence[int]:
        if self.avatar == "golden" and self.pose not in ("blink", "guiding", "glance"):
            return range(CLIPS[self.pose][1])
        return self.sequences[self.pose]

    def _interval(self) -> int:
        if self.avatar == "golden":
            return 166 if self.pose in ("sleep", "point") else 83
        return {"sleep": 102, "walk": 76, "run": 46, "reach": 42, "point": 55, "blink": 55}.get(
            self.pose, 75
        )

    def _draw(self, index: int, progress: float | None = None) -> None:
        if self.avatar == "golden":
            rendered = golden_frame(self.pose, progress, self.leftward, self.direction, self.look)
            if rendered is not None:
                self.setPixmap(rendered)
                return
        if index != self._last_index:
            self._base = QPixmap.fromImage(
                self.sheet.copy((index % 4) * 160, (index // 4) * 160, 160, 160)
            )
            self._last_index = index
        tile = self._base
        if self.pose in ("walk", "run") and not self.leftward:
            tile = tile.transformed(QTransform().scale(-1, 1))
        if self.pose == "sad":
            tile = tile.copy()
            painter = QPainter(tile)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(QColor("#57c4fa"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(43, 83 + 6 * (progress or 0)), 3, 5)
            painter.end()
        if self.pose == "point":
            if self.direction.startswith("Down"):
                tile = QPixmap.fromImage(self.sheet.copy(2 * 160, 4 * 160, 160, 160))
                painter = QPainter(tile)
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(QPen(QColor("#f6b331"), 4))
                painter.drawLine(117, 90, 144, 132)
                painter.setBrush(QColor("#ff804b"))
                painter.drawEllipse(QPointF(144, 132), 4, 4)
                painter.end()
            if self.direction.endswith("Left"):
                tile = tile.transformed(QTransform().scale(-1, 1))
        if self.pose in ("point", "walk", "run") and progress is not None:
            self.setPixmap(tile)
            return
        if progress is None:
            self.setPixmap(tile)
            return
        frame = QPixmap(256, 256)
        frame.fill(Qt.GlobalColor.transparent)
        painter = QPainter(frame)
        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        t = progress
        pulse = sin(pi * t) ** 2
        lift = 4 * pulse
        x = 0.0
        if self.pose == "reach":
            # The jump and shadow are already baked. The glint meets the hand at the apex.
            lift = 0
        elif self.pose == "play":
            lift = 10 * pulse
        elif self.pose == "completed":
            lift = 7 * sin(3 * pi * t) * pulse
        if self.pose == "sleep":
            lift = -6 + 8 * sin(pi * t) ** 2
        if self.pose == "error":
            x = 7 * sin(8 * pi * t) * (1 - t)
        if self.pose == "idle":
            lift = {9: -4, 10: 0, 11: 7}.get(index, 0)
        painter.save()
        painter.translate(128 + x, 222)
        if self.pose in ("analyzing", "waiting"):
            painter.shear(-0.045 * pulse, 0)
        elif self.pose == "wave":
            painter.shear(0.04 * sin(4 * pi * t), 0)
        painter.scale(1 - lift / 600, 1 + lift / 200)
        painter.drawPixmap(-128, -222, 256, 256, tile)
        painter.restore()
        painter.setPen(Qt.PenStyle.NoPen)
        if self.pose == "sleep":
            # Stagger the bubbles across the loop boundary so the trail never disappears.
            for delay in (0, 1 / 3, 2 / 3):
                u = (t - delay) % 1
                radius = 3 + 14 * sin(pi * u) ** 0.7
                center = QPointF(89 - 64 * u + 5 * sin(2 * pi * u), 140 - 114 * u)
                painter.setOpacity(min(1.0, u * 8, (1 - u) * 5))
                painter.setPen(QPen(QColor("#d4f9ff"), 2))
                painter.setBrush(QColor(108, 201, 255, 150))
                painter.drawEllipse(center, radius, radius)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("white"))
                painter.drawEllipse(
                    center - QPointF(0.3 * radius, 0.4 * radius), radius * 0.23, radius * 0.23
                )
        elif self.pose in ("waiting", "analyzing"):
            painter.setBrush(QColor("#f6fffc"))
            painter.setPen(QPen(QColor("#246074"), 2))
            painter.drawRoundedRect(24, 9, 86, 36, 18, 18)
            painter.drawEllipse(QPointF(55, 49), 5, 5)
            painter.setPen(Qt.PenStyle.NoPen)
            for j in range(3):
                emphasis = (1 + cos(2 * pi * (t - j / 3))) / 2
                painter.setBrush(QColor("#157974" if emphasis > 0.5 else "#85c5bc"))
                painter.drawEllipse(QPointF(47 + 20 * j, 30 - 6 * emphasis), 5, 5)
        elif self.pose in ("completed", "reach", "wave", "idle"):
            for j, (cx, cy) in enumerate(((47, 56), (203, 40), (23, 106), (229, 73))):
                if self.pose != "completed" and j != 1:
                    continue
                size = (11 + 4 * sin(4 * pi * t + j)) * pulse
                if self.pose == "reach":
                    cx, cy = 209, 40
                    size = 16 * max(0, 1 - abs(t - 0.48) * 4) ** 2
                painter.setBrush(QColor("#ffd065" if j % 2 else "#fff6c7"))
                painter.drawPolygon(
                    QPolygonF(
                        [
                            QPointF(
                                cx + size * cos(i * pi / 4) * (1 if i % 2 == 0 else 0.33),
                                cy + size * sin(i * pi / 4) * (1 if i % 2 == 0 else 0.33),
                            )
                            for i in range(8)
                        ]
                    )
                )
        elif self.pose == "error":
            painter.setBrush(QColor("#ffca6a"))
            painter.drawRoundedRect(45, 10, 10, 26, 5, 5)
            painter.drawEllipse(QPointF(50, 45), 5, 5)
        painter.end()
        self.setPixmap(frame)

    def _rest_frame(self) -> None:
        # Twelve samples per breath. Use short intervals only for eyelid closure.
        if self.pose != "idle" or self.quiet or not self.isVisible():
            return
        if self.avatar == "golden":
            self._draw(0, self._phase / 48)
            self._phase = (self._phase + 1) % 48
            self._breath.start(100)
            return
        phase = self._phase % 12
        cycle = self._phase // 12
        if phase == 0 and not self._lid:
            self._blink = cycle == 1 or self.rng.random() < 0.52
        blink = phase == 0 and self._blink
        if blink:
            self._draw((12, 1, 12)[self._lid])
            self._lid += 1
            self._breath.start(55)
            if self._lid < 3:
                return
            self._lid = 0
        else:
            self._draw(
                self.look or (17 if phase == 11 and self.rng.random() < 0.18 else 56 + phase)
            )
            self._breath.start(340 if phase < 6 else 385)
        self._phase = (self._phase + 1) % 60

    def set_state(self, state: str) -> None:
        self._breath.stop()
        self._phase = self._lid = 0
        entering_sleep = state == "sleep" and (self.pose != "sleep" or self._was_quiet)
        if state != "sleep" or self.quiet:
            self._snore(False)
        self._transition = (
            (12, 1, 12, 17)
            if self.pose == "sleep" and state in ("wave", "glance", "stretch", "play")
            else (12, 1, 12)
            if (
                self.pose != state
                and state in ("waiting", "analyzing", "completed")
                and self.pose not in ("idle", "blink")
            )
            else ()
        )
        self._was_quiet = self.quiet
        self.pose = state
        self._frame = 0
        self._timer.stop()
        if self.isVisible() and not self.quiet and state in self.sequences:
            if entering_sleep and self.sound:
                self._snore(True)
            self._timer.setInterval(self._interval())
            self._timer.start()
            self._tick()
        else:
            self._draw(self.poses.get(state, 0))

    def _tick(self) -> None:
        if self._transition:
            if self.avatar == "golden":
                blink = golden_frame(
                    "blink", (4 - len(self._transition)) / 5, False, self.direction, None
                )
                if blink is not None:
                    self.setPixmap(blink)
            else:
                self._draw(self._transition[0])
            self._transition = self._transition[1:]
            return
        frames = self._frames()
        if self.avatar == "classic" and self.pose in ("stretch", "yawn", "curious") and self._frame:
            self._timer.setInterval(110)
        self._frame %= len(frames)
        self._draw(frames[self._frame], self._frame / len(frames))
        self._frame += 1
        if self._frame == len(frames):
            self._frame = 0
            if self.avatar == "golden" and self.pose == "sleep":
                self._frame = 12
            if self.state not in ("analyzing", "sleep", "walk", "run"):
                self._timer.stop()
                self._snore(False)
                if self.state in ("wave", "stretch", "curious", "play", "yawn", "glance"):
                    self.pose = "idle"
                if self.pose in ("blink", "reach"):
                    self._draw(0, 0.0)
                else:
                    self._draw(self.poses[self.pose])
                if self.pose == "idle":
                    self._rest_frame()

    def hideEvent(self, event: QHideEvent) -> None:
        self._timer.stop()
        self._breath.stop()
        self._snore(False)
        super().hideEvent(event)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.set_state(self.pose)


class FocusStore(Protocol):
    def timer(self) -> tuple[str, str | None, int, int] | None: ...
    def checkpoint(self, token: str, remaining: int) -> None: ...
    def begin_timer(self, token: str, topic: str | None, minutes: int) -> None: ...
    def finish_timer(self, token: str, *, completed: bool) -> bool: ...


class FloatingPet(QWidget):
    _focus_token: str | None
    focus_topic: str | None
    avatar_changed = Signal(str)
    requested = Signal(str)

    def __init__(self, demo: bool = False) -> None:
        super().__init__()
        self.demo = demo
        self.prefs = None if demo else QSettings(".data/companion.ini", QSettings.Format.IniFormat)
        self.adjust_bag = QTimer(self)
        self.adjust_bag.setSingleShot(True)
        self.adjust_bag.timeout.connect(self._adjust_bag)
        self.rest = QTimer(self)
        self.rest.setSingleShot(True)
        self.rest.timeout.connect(self._sleep)
        self._book: Callable[[], FocusStore] | None = None
        self._focus_token = None
        self._remaining = 0
        self._focus_lock: QLockFile | None = None
        self._alerts_lock: QLockFile | None = None
        self._save_timer = QTimer(self)
        self._save_timer.setInterval(30000)
        self._save_timer.timeout.connect(self._checkpoint)
        self.focus_topic = None
        self.focus_minutes = 25
        self.study = QTimer(self)
        self.study.setSingleShot(True)
        self.study.setTimerType(Qt.TimerType.PreciseTimer)
        self.study.timeout.connect(self._break_due)
        self.tray: QSystemTrayIcon | None = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Fird. Press Enter for tutor or Shift F10 for shortcuts.")
        self.setToolTip("Open tutor · Drag to move · Right-click for shortcuts")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        self._gesture = 0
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
        if not demo:
            self.sprite.rng.seed()
        self._pause = QTimer(self)
        self._pause.setSingleShot(True)
        self._pause.timeout.connect(self._stop_walk)
        self.sprite.sound = not (self.prefs and self.prefs.value("snore", "yes") == "no")
        size = self.prefs.value("size", "166") if self.prefs else "166"
        self.resize_pet(int(size) if size in ("130", "166", "206") else 166)
        self.sprite.quiet = bool(self.prefs and self.prefs.value("quiet", "no") == "yes")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        layout.addWidget(self.bubble)
        layout.addStretch()
        layout.addWidget(self.sprite, alignment=Qt.AlignmentFlag.AlignHCenter)
        for widget in (self.bubble, self.sprite):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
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
            "Review planner",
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
                avatars = self.menu.addMenu("Avatar")
                group = QActionGroup(avatars)
                self.avatar_actions = {}
                for key, label in AVATARS.items():
                    option = avatars.addAction(label)
                    option.setCheckable(True)
                    group.addAction(option)
                    option.triggered.connect(lambda checked=False, k=key: self.choose_avatar(k))
                    self.avatar_actions[key] = option
                saved = self.prefs.value("avatar", "classic") if self.prefs else "classic"
                self.sprite.set_avatar(saved if saved in AVATARS else "classic")
                self.avatar_actions[self.sprite.avatar].setChecked(True)
                sizes = self.menu.addMenu("Pet size")
                for label, pixels in (("Small", 130), ("Medium", 166), ("Large", 206)):
                    sizes.addAction(label).triggered.connect(
                        lambda checked=False, n=pixels: self.requested.emit(str(n))
                    )
                sound = self.menu.addAction("Sleep sound")
                sound.setCheckable(True)
                sound.setChecked(self.sprite.sound)
                sound.toggled.connect(self._sound)
                quiet = self.menu.addAction("Quiet mode")
                quiet.setCheckable(True)
                quiet.setChecked(self.sprite.quiet)
                quiet.toggled.connect(self._quiet)
                self.focus_action = self.menu.addAction("Start 25-minute focus")
                self.focus_action.triggered.connect(self.toggle_study)
                self.pause_action = self.menu.addAction("Pause focus")
                self.pause_action.triggered.connect(self.pause_focus)
                self.pause_action.setVisible(False)
                self.menu.addSeparator()
            action = self.menu.addAction(name)
            action.triggered.connect(lambda checked=False, title=name: self.requested.emit(title))

        self.reminders: Reminders | None = None
        self.alert_timer = QTimer(self)
        self.alert_timer.timeout.connect(self._check_alerts)
        self._soon = False
        self._unacked: set[int] = set()
        if not demo:
            action = self.menu.addAction("Add reminder")
            self.menu.insertAction(self.focus_action, action)
            action.triggered.connect(self._add_alert)
            self.alert_timer.start(5000)

    def _store(self) -> Reminders:
        if self.reminders is None:
            self.reminders = Reminders(Path(".data/reminders.sqlite3"))
        return self.reminders

    def _add_alert(self) -> None:
        message, ok = QInputDialog.getText(self, "Add reminder", "Reminder text")
        if not ok or not message.strip():
            return
        clock, ok = QInputDialog.getText(self, "Add reminder", "Local time (HH:MM, 24-hour)")
        if not ok:
            return
        try:
            due = self._store().add(message, clock.strip(), datetime.now())
        except ValueError:
            QMessageBox.warning(self, "Reminder", "Enter a time such as 16:30.")
        except (OSError, sqlite3.Error):
            QMessageBox.warning(self, "Reminder", "Could not save the reminder locally.")
        else:
            QMessageBox.information(self, "Reminder", f"Scheduled for {due:%d %b %Y at %H:%M}.")

    def _ack_alerts(self, keys: tuple[int, ...]) -> None:
        try:
            self._store().acknowledge(keys)
        except sqlite3.Error:
            # Retry on the next tick without interrupting the user.
            self._unacked.update(keys)

    def _check_alerts(self) -> None:
        if self.demo:
            return
        # Exactly one presenter per local data directory. Qt can reclaim a
        # dead process's lock, but a slow or sleeping live process retains it.
        if self._alerts_lock is None:
            try:
                Path(".data").mkdir(exist_ok=True)
            except OSError:
                return
            self._alerts_lock = QLockFile(str(Path(".data/reminders.lock").absolute()))
            self._alerts_lock.setStaleLockTime(0)
        if not self._alerts_lock.isLocked() and not self._alerts_lock.tryLock(0):
            return
        if self._unacked:
            keys = tuple(self._unacked)
            self._unacked.clear()
            self._ack_alerts(keys)
        try:
            messages, soon = self._store().poll(datetime.now())
        except (OSError, sqlite3.Error):
            return
        animate = (
            self.isVisible()
            and not self.sprite.quiet
            and self.sprite.pose in ("idle", "sleep", "curious", "stretch", "yawn", "glance")
        )
        if animate and soon and not self._soon and not messages:
            self.sprite.set_state("curious")
        self._soon = soon
        if messages:
            if animate:
                self.sprite.set_state("wave")
            if not self.sprite.quiet:
                self.say("Reminder due!")
            alert = QMessageBox(self)
            alert.setWindowTitle("Fird reminder")
            alert.setTextFormat(Qt.TextFormat.PlainText)
            alert.setText("\n".join(message for _, message in messages))
            alert.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            keys = tuple(key for key, _ in messages)
            try:
                alert.show()
                if not alert.isVisible():
                    alert.deleteLater()
                    return
                self._store().delivered(keys)
            except (RuntimeError, sqlite3.Error):
                alert.deleteLater()
                return
            alert.finished.connect(lambda _: self._ack_alerts(keys))

    def choose_avatar(self, key: str) -> None:
        if key not in AVATARS:
            return
        self.sprite.set_avatar(key)
        self.avatar_actions[key].setChecked(True)
        if self.prefs is not None:
            self.prefs.setValue("avatar", key)
        self.avatar_changed.emit(key)

    def resize_pet(self, pixels: int) -> None:
        self.setFixedSize(212, pixels + 42)
        self.sprite.setFixedSize(pixels, pixels)

    def _adjust_bag(self) -> None:
        if self.isVisible() and not self.sprite.quiet and self.sprite.pose == "idle":
            # Keep a deterministic sequence for demos. During focus use a
            # brief gaze shift between the backpack adjustment and stretch.
            second = "curious"
            if self.study.isActive() or (not self.demo and self.sprite.rng.random() < 0.5):
                second = "glance"
            poses = ("idle", second, "stretch", "yawn")
            self.sprite.set_state(poses[self._gesture % len(poses)])
            self._gesture += 1
            self.adjust_bag.start(23000 if self.demo else 21000)

    def _sound(self, enabled: bool) -> None:
        self.sprite.sound = enabled
        if not enabled:
            self.sprite._snore(False)
        if self.prefs:
            self.prefs.setValue("snore", "yes" if enabled else "no")

    def _quiet(self, quiet: bool) -> None:
        self.sprite.quiet = quiet
        if self.prefs:
            self.prefs.setValue("quiet", "yes" if quiet else "no")
        self.sprite.set_state(
            "idle"
            if self.sprite.state
            in ("sleep", "wave", "glance", "curious", "stretch", "play", "yawn")
            else self.sprite.pose
        )
        self.requested.emit("Quiet mode")
        if quiet:
            self.adjust_bag.stop()
            self.rest.stop()
            self.bubble.hide()
        elif self.isVisible() and self.sprite.pose == "idle":
            self.adjust_bag.start(9000)
            self.rest.start(90000)

    def bind_focus(self, notebook: Callable[[], FocusStore]) -> None:
        self._book = notebook
        if not self.demo:
            self._restore_focus()

    def _restore_focus(self) -> None:
        if self._book is None or self.has_focus():
            return
        try:
            if not self.demo and not Path(".data/gate.sqlite").exists():
                return
            row = self._book().timer()
            if not row or not self._own_focus():
                return
            row = self._book().timer()
            if (
                row
                and row[2] in (15, 25, 45, 60)
                and type(row[3]) is int
                and 0 < row[3] <= row[2] * 60000
            ):
                self._focus_token, self.focus_topic, self.focus_minutes, self._remaining = row
                self._focus_labels()
            else:
                self._release_focus()
        except (sqlite3.Error, OSError):
            self._release_focus()

    def _own_focus(self) -> bool:
        if self.demo:
            return True
        if self._focus_lock is None:
            Path(".data").mkdir(exist_ok=True)
            self._focus_lock = QLockFile(str(Path(".data/focus.lock").absolute()))
            self._focus_lock.setStaleLockTime(0)
        return self._focus_lock.isLocked() or self._focus_lock.tryLock(0)

    def _release_focus(self) -> None:
        if self._focus_lock and self._focus_lock.isLocked():
            self._focus_lock.unlock()

    def has_focus(self) -> bool:
        return self._focus_token is not None

    def _focus_labels(self) -> None:
        self.focus_action.setText(
            "Cancel focus timer" if self.has_focus() else f"Start {self.focus_minutes}-minute focus"
        )
        self.pause_action.setVisible(self.has_focus())
        seconds = (self._remaining + 999) // 1000
        self.pause_action.setText(
            "Pause focus"
            if self.study.isActive()
            else f"Resume focus ({seconds // 60}:{seconds % 60:02d})"
        )

    def _checkpoint(self) -> None:
        if self.study.isActive():
            self._remaining = max(1, self.study.remainingTime())
        if self._focus_token is not None and self._book:
            try:
                self._book().checkpoint(self._focus_token, self._remaining)
            except sqlite3.Error:
                self.say("Could not save time")

    def suspend_focus(self) -> None:
        self.alert_timer.stop()
        self._checkpoint()
        self.study.stop()
        self._save_timer.stop()
        self._focus_token = None
        self.focus_topic = None
        self._release_focus()
        if self._alerts_lock and self._alerts_lock.isLocked():
            self._alerts_lock.unlock()

    def pause_focus(self) -> None:
        if not self.has_focus():
            return
        if self.study.isActive():
            self._checkpoint()
            self.study.stop()
            self._save_timer.stop()
            self._focus_reaction("stretch")
            self.say("Focus paused")
        else:
            self.study.start(self._remaining)
            self._save_timer.start()
            self._focus_reaction("glance")
            self.say("Focus resumed")
        self._focus_labels()

    def toggle_study(self) -> bool:
        try:
            if self.has_focus():
                if self._book and self._focus_token is not None:
                    self._book().finish_timer(self._focus_token, completed=False)
                self.study.stop()
                self._save_timer.stop()
                self._focus_token = None
                self.focus_topic = None
                self._release_focus()
                self.say("Focus timer stopped")
            else:
                if not self._own_focus():
                    self.focus_topic = None
                    self.say("Focus open elsewhere")
                    return False
                token = uuid4().hex
                if self._book:
                    self._book().begin_timer(token, self.focus_topic, self.focus_minutes)
                self._focus_token = token
                self._remaining = self.focus_minutes * 60000
                self.study.start(self._remaining)
                self._save_timer.start()
                self.say(f"{self.focus_minutes} min. You got this!")
            self._focus_labels()
            return True
        except (sqlite3.Error, OSError, ValueError):
            if not self.has_focus():
                self.focus_topic = None
                self._release_focus()
                self._restore_focus()
            self.say("Check saved focus")
            return False

    def _break_due(self) -> None:
        self.study.stop()
        self._save_timer.stop()
        try:
            if self._focus_token is not None and self._book:
                self._book().finish_timer(self._focus_token, completed=True)
        except sqlite3.Error:
            self._remaining = 1
            self._focus_labels()
            self.say("Resume to save time")
            return
        self._focus_token = None
        self._release_focus()
        self._focus_labels()
        self._focus_reaction("play")
        self.requested.emit("Break due")
        self.focus_topic = None

    def _focus_reaction(self, pose: str) -> None:
        if (
            self.isVisible()
            and not self.sprite.quiet
            and self.sprite.pose in ("idle", "sleep", "stretch", "glance", "yawn", "curious")
        ):
            self.sprite.set_state(pose)
            self.adjust_bag.start(9000)
            self.rest.start(90000)

    def _sleep(self) -> None:
        if (
            self.isVisible()
            and not self.sprite.quiet
            and self.sprite.state in ("idle", "curious", "stretch", "yawn", "glance")
        ):
            self.sprite.set_state("sleep")

    def greet(self, state: str) -> None:
        self.rest.stop()
        self.adjust_bag.stop()
        if state in ("idle", "play"):
            self._gesture = 0
            if not self.sprite.quiet:
                self.say(
                    "Hi, I'm Fird! Click to open" if self.demo else greeting(datetime.now().hour)
                )
                self.adjust_bag.start(9000)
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
            self._stride_start = (event.timestamp(), self._press.x())
            self._offset = self._press - self.window().pos()
            self._dragging = False

    def _stop_walk(self) -> None:
        self._pause.stop()
        if self.sprite.pose in ("walk", "run"):
            self.sprite.set_state("idle")
            self.sprite._timer.stop()
            self.sprite._rest_frame()
            self.rest.start(90000)
            self.adjust_bag.start(9000 if self.demo else self.sprite.rng.randint(9000, 19000))

    def leaveEvent(self, event: QEvent) -> None:
        self.sprite.look = None
        super().leaveEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._press is None:
            if (
                self.sprite.pose == "idle"
                and not self.sprite.quiet
                and self.sprite._breath.isActive()
            ):
                d = event.position().toPoint() - self.sprite.geometry().center()
                look = (
                    (80 if d.x() < 0 else 81)
                    if abs(d.x()) > abs(d.y())
                    else (82 if d.y() < 0 else 83)
                )
                if self.sprite.look != look:
                    self.sprite.look = look
                    if not self.sprite._lid:
                        self.sprite._draw(look)
            return
        pos = event.globalPosition().toPoint()
        if (pos - self._press).manhattanLength() >= QApplication.startDragDistance():
            self._dragging = True
        if self._dragging:
            screen = QApplication.screenAt(pos) or self.screen()
            area = screen.availableGeometry()
            target = pos - self._offset
            if not self.sprite.quiet and self.sprite.pose in (
                "wave",
                "sleep",
                "idle",
                "walk",
                "run",
            ):
                if target.x() != self.window().x():
                    self.sprite.leftward = target.x() < self.window().x()
                # Use an 80 ms window so high-frequency mouse events still trigger runs.
                start_ms, start_x = self._stride_start
                elapsed = event.timestamp() - start_ms
                distance = abs(pos.x() - start_x)
                running = self.sprite.pose == "run"
                if elapsed >= 80 or not running:
                    running = distance * 80 > (36 if running else 56) * max(80, elapsed)
                if elapsed >= 80:
                    self._stride_start = (event.timestamp(), pos.x())
                gait = "run" if running else "walk"
                if self.sprite.pose != gait:
                    self.rest.stop()
                    self.adjust_bag.stop()
                    self.sprite.set_state(gait)
                self._pause.start(150)
            self.window().move(
                max(area.left(), min(target.x(), area.right() - self.window().width() + 1)),
                max(area.top(), min(target.y(), area.bottom() - self.window().height() + 1)),
            )

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._press is not None:
            self._press = None
            self._stop_walk()
            if self._dragging and self.prefs:
                self.prefs.setValue("position", self.window().pos())
            if not self._dragging:
                self.requested.emit("Open tutor")


class EmotionPreview(QDialog):
    """A local gallery isolated from the tutor, preferences and capture."""

    entries: tuple[tuple[str, str, str], ...] = (
        ("Idle", "idle", "Backpack adjustment, breathing and blinking"),
        ("Blinking", "blink", "A brief transition during greetings and guidance"),
        ("Waving", "wave", "Opening greeting when quiet mode is off"),
        ("Reaching", "reach", "Crouch, jump, reach and land"),
        ("Thinking", "analyzing", "Analyzing or repeating guidance"),
        ("Sleeping", "sleep", "After 90 seconds in the idle pet view"),
        ("Celebrating", "completed", "Finishing guidance or ending a session"),
        ("Error", "error", "When an analysis fails"),
        ("Pointing", "point", "Teaching pointer for a highlighted step"),
        ("Curious", "curious", "Looking around between study sessions"),
        ("Stretch", "stretch", "A shoulder stretch while resting"),
        ("Yawn", "yawn", "Winding down before sleep"),
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Rabu - Emotion preview | Motion studio")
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
        heading = QLabel("Fird's emotions")
        heading.setObjectName("heading")
        row.addWidget(heading)
        row.addStretch()
        self.page = QComboBox()
        self.page.setAccessibleName("Animation group")
        self.page.addItems(["Emotions", "Movement"])
        self.page.currentIndexChanged.connect(self._page)
        row.addWidget(self.page)
        self.sound_button = QPushButton("Sound")
        self.sound_button.setCheckable(True)
        self.sound_button.setAutoDefault(False)
        self.sound_button.setChecked(True)
        self.sound_button.setToolTip("Play the sleep sound in this preview")
        self.sound_button.toggled.connect(self.set_sound)
        row.addWidget(self.sound_button)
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
        self.cycle.setInterval(2600)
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
            if parent is not None and hasattr(parent, "_floating"):
                tile.set_avatar(parent._floating.sprite.avatar)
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
            grid.addWidget(button, i // 4, i % 4)
        self.detail = QLabel("Pick a pose to preview it, or play all twelve.")
        self.detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.detail.setFixedHeight(35)
        self.detail.setWordWrap(True)
        main.addWidget(self.detail)

    def _page(self, page: int) -> None:
        self.stop()
        self.index = -1
        self.entries = (
            type(self).entries
            if not page
            else (
                ("Walk", "walk", "Walking pace"),
                ("Run", "run", "Fast drag"),
                ("Jump", "reach", "Jump and settle"),
                ("Sad", "sad", "Disappointed"),
                *(
                    (direction, "point", "Point toward the selected corner")
                    for direction in DIRECTIONS
                ),
            )
        )
        self.sound_button.setEnabled(not page)
        for i, button in enumerate(self.buttons):
            button.setVisible(i < len(self.entries))
            if i >= len(self.entries):
                continue
            label, pose, description = self.entries[i]
            button.setChecked(False)
            button.setAccessibleName(label)
            button.setToolTip(description)
            self.captions[i].setText(label)
            self.captions[i].setStyleSheet("color:#e7f7ff")
            tile = self.tiles[i]
            tile.direction = label if label in DIRECTIONS else "UpRight"
            tile.quiet = True
            tile.set_state(pose)
        self.detail.setText("Pick a pose to preview it, or play all.")

    def set_sound(self, enabled: bool) -> None:
        self.tiles[5].sound = enabled
        if not enabled:
            self.tiles[5]._snore(False)

    def select(self, index: int, *, automatic: bool = False) -> None:
        if not automatic:
            self.stop()
        self.index = index
        for i, (label, pose, description) in enumerate(self.entries):
            active = i == index
            self.buttons[i].setChecked(active)
            self.captions[i].setStyleSheet("color:#102c38" if active else "color:#e7f7ff")
            if not active and self.tiles[i].quiet:
                continue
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
