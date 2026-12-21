"""Companion home. Navigation only, with no capture or provider calls."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime, timedelta

from PySide6.QtCore import QDate, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QResizeEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from rabu.bootstrap import ApplicationFactory
from rabu.features.fird.floating import FloatingPet, Mascot
from rabu.features.learning.exam import Exam

GROUPS = {
    "Learn": ("Learn", "Get hints or follow a step-by-step plan", "\ue721"),
    "Code": ("Code", "Debug code or check Python syntax", "\ue943"),
    "Study": ("Study", "Start a focus timer, practice or review", "\ue82d"),
    "Reminders": ("Reminders", "Plan your next break", "\uea8f"),
    "Library": ("My Library", "Saved plans and history", "\ue8b7"),
}
CARDS = ("Learn", "Code", "Study")
PROFILES = {
    "Student": ("Learn", "Study"),
    "Developer": CARDS,
    "Professional": ("Learn", "Code"),
    "Creator": ("Learn",),
    "Custom": (),
}


class ShortLabel(QLabel):
    """Elide variable-length titles without expanding the card or losing the accessible name."""

    def __init__(self, text: str, style: str):
        super().__init__()
        self.full = text
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setObjectName(style)
        self.setText(text)
        self.setAccessibleName(text)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.setText(
            self.fontMetrics().elidedText(self.full, Qt.TextElideMode.ElideRight, self.width())
        )


def label(text: str, name: str = "") -> QLabel:
    item = QLabel()
    item.setTextFormat(Qt.TextFormat.PlainText)
    item.setText(text)
    item.setObjectName(name)
    item.setWordWrap(True)
    return item


def button(text: str, slot: Callable[[], None], name: str = "") -> QPushButton:
    item = QPushButton(text)
    item.setObjectName(name)
    item.setCursor(Qt.CursorShape.PointingHandCursor)
    item.setAutoDefault(False)
    item.clicked.connect(lambda: slot())
    return item


def theme(dark: bool) -> str:
    bg, fg, muted, panel, edge, accent, soft, end = (
        ("#111e2b", "#f3f8fc", "#b2c8d6", "#203341", "#425865", "#83f1cf", "#174842", "#203d58")
        if dark
        else (
            "#f6f9fa",
            "#172f39",
            "#506775",
            "#ffffff",
            "#cedde1",
            "#106253",
            "#d6f5e9",
            "#dceefa",
        )
    )
    return f"""
    QDateEdit,
    QDialog, QWidget#page, QComboBox QAbstractItemView {{background:{bg};color:{fg};}}
    QScrollArea {{border:0;}}
    QLabel,QCheckBox,QPushButton,QLineEdit,QComboBox,QDateEdit {{color:{fg};font:14px "Segoe UI";}}
    QLabel {{background:transparent;}}
    QMenu {{background:{panel};color:{fg};border:1px solid {edge};padding:6px;}}
    QMenu::item {{padding:8px 26px;}}
    QMenu::item:selected {{background:{soft};}}
    QLabel#title {{font-size:26px;font-weight:700;}}
    QLabel#section {{font-size:17px;font-weight:600;}}
    QLabel#muted {{color:{muted};font-size:13px;}}
    QLabel#brand {{font-size:19px;color:{accent};font-weight:700;}}
    QFrame#hero {{border-radius:20px;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {soft},stop:1 {end});}}
    QPushButton,QLineEdit,QComboBox,QDateEdit {{padding:9px 12px;border:1px solid {edge};border-radius:12px;background:{panel};}}
    QPushButton {{font-weight:600;}}
    QPushButton#link {{color:{accent};background:transparent;border-color:transparent;}}
    QPushButton#primary {{background:#106456;color:white;border-color:#106456;}}
    QPushButton#tile {{text-align:left;border-radius:16px;padding:0;}}
    QLabel#glyph {{font:20px "Segoe MDL2 Assets";color:{accent};background:{soft};border-radius:12px;}}
    QPushButton:hover,QPushButton:pressed {{background:{soft};color:{fg};border-color:{accent};}}
    QPushButton#primary:hover {{background:#084a41;}}
    QPushButton:focus,QLineEdit:focus,QDateEdit:focus,QComboBox:focus,QCheckBox:focus {{border:2px solid {accent};}}
    QCheckBox {{padding:5px;border:2px solid transparent;}}
    """


class CompanionHome(QDialog):
    navigate = Signal(str)
    resume = Signal(str)

    def __init__(self, parent: QWidget, pet: FloatingPet, factory: ApplicationFactory):
        super().__init__(parent)
        self.pet = pet
        self.factory = factory
        self.setWindowTitle("Rabu  /  Fird")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.active = False
        self.setMinimumWidth(340)
        self.resize(540, 620)
        self.scroller = QScrollArea()
        self.scroller.setWidgetResizable(True)
        self.scroller.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.scroller)
        self.profile = "Student"
        self.user = ""
        self.available = [k for k in GROUPS if k != "Reminders" or not pet.demo]
        self.selected = list(PROFILES[self.profile])
        prefs = pet.prefs
        if prefs is not None and prefs.contains("home/cards"):
            self.user = str(prefs.value("home/name", ""))[:28]
            profile = str(prefs.value("home/profile", "Student"))
            self.profile = profile if profile in PROFILES else "Student"
            choices = str(prefs.value("home/cards", "")).split("|")
            self.selected = [k for k in CARDS if k in choices]
        hints = QGuiApplication.styleHints()
        self.setStyleSheet(theme(hints.colorScheme() == Qt.ColorScheme.Dark))
        hints.colorSchemeChanged.connect(self._retheme)

    def _retheme(self, scheme: Qt.ColorScheme) -> None:
        self.setStyleSheet(theme(scheme == Qt.ColorScheme.Dark))

    def present(self, *, settings: bool = False, active: bool = False) -> None:
        self.active = active
        area = self.pet.screen().availableGeometry()
        self.resize(min(540, area.width() - 32), min(660, area.height() - 82))
        if settings:
            self.settings()
        else:
            self.home()
        self.move(area.center() - self.rect().center())
        self.show()
        self.raise_()
        self.activateWindow()

    def page(self, title: str, back: bool = True) -> QVBoxLayout:
        old = self.scroller.takeWidget()
        if old is not None:
            old.hide()
            old.deleteLater()
        page = QWidget()
        page.setObjectName("page")
        box = QVBoxLayout(page)
        box.setContentsMargins(18, 16, 18, 16)
        box.setSpacing(10)
        top = QHBoxLayout()
        if back:
            top.addWidget(button("‹  Home", self.home, "link"))
        else:
            top.addWidget(label("Rabu", "brand"))
        top.addStretch()
        top.addWidget(label(title, "muted"))
        if not back:
            top.addWidget(button("Settings", self.settings, "link"))
        else:
            top.addWidget(button("Close", self.hide, "link"))
        box.addLayout(top)
        self.scroller.setWidget(page)
        self.scroller.verticalScrollBar().setValue(0)
        return box

    def hero(self, title: str, copy: str) -> QFrame:
        frame = QFrame()
        frame.setObjectName("hero")
        line = QHBoxLayout(frame)
        line.setContentsMargins(22, 10, 14, 10)
        text = QVBoxLayout()
        text.addStretch()
        text.addWidget(ShortLabel(title, "title"))
        text.addWidget(label(copy, "muted"))
        text.addStretch()
        line.addLayout(text, 1)
        mascot = Mascot(frame)
        mascot.quiet = self.pet.sprite.quiet
        mascot.set_avatar(self.pet.sprite.avatar)
        side = 106 if self.width() > 460 else 76
        mascot.setFixedSize(side, side)
        mascot.set_state("idle" if mascot.quiet else "wave")
        line.addWidget(mascot)
        return frame

    def setup(self) -> None:
        box = self.page("Customize home")
        box.addWidget(self.hero("Hi, I'm Fird!", "Pick your tools. You can change them anytime."))
        form = QGridLayout()
        name = QLineEdit(self.user)
        name.setMaxLength(28)
        name.setPlaceholderText("Your name (optional)")
        name.setAccessibleName("What should I call you?")
        role = QComboBox()
        role.addItems(list(PROFILES))
        role.setCurrentText(self.profile)
        role.setAccessibleName("What do you do?")
        form.addWidget(label("What should I call you?"), 0, 0)
        form.addWidget(name, 1, 0)
        form.addWidget(label("What do you do?"), 2, 0)
        form.addWidget(role, 3, 0)
        box.addLayout(form)
        box.addWidget(label("Choose your Home cards", "section"))
        choices = {}
        grid = QGridLayout()
        for i, key in enumerate(CARDS):
            check = QCheckBox(GROUPS[key][0])
            check.setChecked(key in self.selected)
            choices[key] = check
            grid.addWidget(check, 0, i)
        box.addLayout(grid)

        def suggest(value: str) -> None:
            for key, check in choices.items():
                check.setChecked(key in PROFILES[value])

        role.currentTextChanged.connect(suggest)

        def finish() -> None:
            self.user = name.text().strip()
            self.profile = role.currentText()
            self.selected = [k for k, c in choices.items() if c.isChecked()]
            self.save()
            self.home()

        box.addWidget(
            label(
                "Demo changes last until exit."
                if self.pet.demo
                else "Saved on this device. No account or API key required.",
                "muted",
            )
        )
        row = QHBoxLayout()

        def reset() -> None:
            role.setCurrentText("Student")
            suggest("Student")

        row.addWidget(button("Reset cards", reset, "link"))
        row.addStretch()
        row.addWidget(button("Save changes", finish, "primary"))
        box.addLayout(row)
        box.addStretch()
        name.setFocus()

    def save(self) -> None:
        prefs = self.pet.prefs
        if prefs is not None:
            prefs.setValue("home/name", self.user)
            prefs.setValue("home/profile", self.profile)
            prefs.setValue("home/cards", "|".join(self.selected))
            prefs.sync()
            if prefs.status() != QSettings.Status.NoError:
                QMessageBox.warning(
                    self, "Home", "Could not save preferences. Changes may be lost on exit."
                )

    def settings(self) -> None:
        box = self.page("Settings")
        box.addWidget(label("Companion settings", "title"))
        box.addWidget(button("Nickname and Home cards", self.setup))
        if not self.pet.demo:
            box.addWidget(button("Exam Companion", self.edit_exam))
        box.addWidget(
            button(
                "Avatar and provider" if not self.pet.demo else "Choose avatar",
                self.send("Settings"),
            )
        )
        box.addWidget(label("Pet size", "section"))
        size = QComboBox()
        size.setAccessibleName("Pet size")
        for caption, pixels in (("Small", 130), ("Medium", 166), ("Large", 206)):
            size.addItem(caption, pixels)
        size.setCurrentIndex(size.findData(self.pet.sprite.width()))
        size.activated.connect(lambda: self.navigate.emit(str(size.currentData())))
        box.addWidget(size)
        quiet = QCheckBox("Quiet mode · reduce motion and sound")
        quiet.setChecked(self.pet.sprite.quiet)
        quiet.toggled.connect(self.pet._quiet)
        box.addWidget(quiet)
        sound = QCheckBox("Sleep sound")
        sound.setChecked(self.pet.sprite.sound)
        sound.toggled.connect(self.pet._sound)
        box.addWidget(sound)
        box.addWidget(button("Preview emotions", self.send("Preview emotions")))
        box.addWidget(button("Keyboard shortcuts", self.send("Shortcuts")))
        box.addStretch()

    def _exam_error(self) -> None:
        QMessageBox.warning(
            self, "Exam Companion", "Could not read the exam. Check local storage and try again."
        )

    def _save_exam(self, exam: Exam | None, previous: Exam | None) -> bool:
        try:
            self.pet._store().save_exam(exam, datetime.now(), previous=previous)
        except ValueError as error:
            QMessageBox.warning(self, "Exam Companion", str(error))
        except (OSError, sqlite3.Error):
            QMessageBox.warning(
                self, "Exam Companion", "Cannot save the exam. Check local storage and try again."
            )
        else:
            self.home()
            return True
        return False

    def edit_exam(self) -> None:
        if self.pet.demo:
            return
        try:
            old = self.pet._store().exam()
        except (ValueError, OSError, sqlite3.Error):
            self._exam_error()
            return
        box = self.page("Exam Companion")
        box.addWidget(label("Edit exam" if old else "Add an exam", "title"))
        box.addWidget(label("Exam name"))
        name = QLineEdit(old.name if old else "")
        name.setMaxLength(48)
        name.setAccessibleName("Exam name")
        name.setPlaceholderText("For example, GATE")
        box.addWidget(name)
        box.addWidget(label("Exam date"))
        day = QDateEdit(QDate(old.day) if old else QDate.currentDate())
        day.setDisplayFormat("dd MMM yyyy")
        day.setAccessibleName("Exam date")
        day.setCalendarPopup(True)
        box.addWidget(day)
        approx = QCheckBox("This date is approximate")
        approx.setChecked(bool(old and old.approximate))
        countdown = QCheckBox("Show countdown")
        countdown.setChecked(old.countdown if old else True)
        alerts = QCheckBox("Exam reminders")
        alerts.setChecked(bool(old and old.reminders))
        for item in (approx, countdown, alerts):
            box.addWidget(item)
        box.addWidget(
            label(
                "Estimated dates show no day count. Reminders appear at 9 AM local time a week before, a day before and on the date. Missed alerts appear when Rabu reopens.",
                "muted",
            )
        )
        note = label("", "muted")
        box.addWidget(note)

        def values() -> Exam:
            selected = day.date()
            return Exam(
                name.text().strip() or "Exam",
                date(selected.year(), selected.month(), selected.day()),
                approx.isChecked(),
                countdown.isChecked(),
                alerts.isChecked(),
            )

        def preview() -> None:
            exam = values()
            text = exam.status(date.today())
            if exam.reminders and not exam.schedule(datetime.now()):
                text += " · No future reminders"
            note.setText(text)

        def save() -> None:
            if not name.text().strip():
                note.setText("Enter an exam name to save.")
                name.setFocus()
                return
            self._save_exam(values(), old)

        day.dateChanged.connect(preview)
        approx.toggled.connect(preview)
        alerts.toggled.connect(preview)
        preview()
        box.addWidget(button("Save exam", save, "primary"))
        if old:

            def remove() -> None:
                if (
                    QMessageBox.question(
                        self,
                        "Remove exam?",
                        "Remove the saved exam and its reminders from this device?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.No,
                    )
                    == QMessageBox.StandardButton.Yes
                ):
                    self._save_exam(None, old)

            box.addWidget(button("Remove exam", remove, "link"))
        box.addStretch()
        name.setFocus()

    def exam_card(self, box: QVBoxLayout, *, all_tools: bool) -> None:
        if self.pet.demo:
            return
        try:
            exam = self.pet._store().exam()
        except (ValueError, OSError, sqlite3.Error):
            box.addWidget(label("Exam data unavailable. Check local storage.", "muted"))
            return
        if not exam:
            if all_tools:
                box.addWidget(button("Add an exam", self.edit_exam))
            return
        if not exam.countdown and not all_tools:
            return
        row = QHBoxLayout()
        tile = self.tile(
            exam.name,
            exam.status(date.today()) if exam.countdown else "Countdown hidden",
            "\ue787",
            self.edit_exam,
        )
        row.addWidget(tile, 1)
        tile.setMinimumHeight(98)
        more = QPushButton("…")
        more.setAccessibleName("Exam options")
        more.setAutoDefault(False)
        menu = QMenu(more)
        show = menu.addAction("Show countdown")
        show.setCheckable(True)
        show.setChecked(exam.countdown)
        reminders = menu.addAction("Exam reminders")
        reminders.setCheckable(True)
        reminders.setChecked(exam.reminders)

        def toggle() -> None:
            if not self._save_exam(
                replace(exam, countdown=show.isChecked(), reminders=reminders.isChecked()), exam
            ):
                self.home()

        show.triggered.connect(toggle)
        reminders.triggered.connect(toggle)
        menu.addAction("Edit exam").triggered.connect(self.edit_exam)
        more.setMenu(menu)
        row.addWidget(more, 0, Qt.AlignmentFlag.AlignVCenter)
        box.addLayout(row)
        if exam.countdown:
            # Refresh at local midnight only while this card is still on screen.
            tomorrow = datetime.combine(date.today() + timedelta(days=1), datetime.min.time())
            delay = max(1, int((tomorrow - datetime.now()).total_seconds() * 1000) + 100)
            QTimer.singleShot(
                delay, tile, lambda: self.home(all_tools) if tile.isVisible() else None
            )

    def tile(
        self, title: str, desc: str, glyph: str, slot: Callable[[], None], *, short: bool = False
    ) -> QPushButton:
        tile = button("", slot, "tile")
        tile.setAccessibleName(title)
        tile.setAccessibleDescription(desc)
        inner = QGridLayout(tile)
        inner.setContentsMargins(16, 10, 16, 10)
        inner.setHorizontalSpacing(14)
        inner.setVerticalSpacing(2)
        icon = label(glyph, "glyph")
        icon.setFixedSize(42, 42)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inner.addWidget(icon, 0, 0, 2, 1)
        inner.addWidget(ShortLabel(title, "section"), 0, 1)
        inner.addWidget(ShortLabel(desc, "muted") if short else label(desc, "muted"), 1, 1)
        inner.addWidget(label("›", "section"), 0, 2, 2, 1)
        inner.setColumnStretch(1, 1)
        for child in tile.findChildren(QLabel):
            child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        tile.setMinimumHeight(80)
        return tile

    def home(self, all_tools: bool = False) -> None:
        box = self.page(
            "All tools" if all_tools else "Offline demo" if self.pet.demo else "Home", all_tools
        )
        if not all_tools:
            box.addWidget(
                self.hero(
                    "Hey, " + self.user + "!" if self.user else "Hi, I'm Fird!",
                    "Try a lesson without sharing your screen."
                    if self.pet.demo
                    else "Choose Learn for help with a task, or Study to practice offline."
                    if self.selected == ["Learn", "Study"]
                    else "What would you like to do today?",
                )
            )
            self.continue_work(box)
        self.exam_card(box, all_tools=all_tools)
        row = QHBoxLayout()
        row.addWidget(label("All tools" if all_tools else "Your tools", "section"))
        row.addStretch()
        row.addWidget(button("Customize", self.setup, "link"))
        box.addLayout(row)
        keys = self.available if all_tools else self.selected
        for key in keys:
            title, desc, glyph = GROUPS[key]
            if self.pet.demo and key == "Learn":
                desc = "Debug Python or animate a cube in Blender"
            if self.pet.demo and key == "Code":
                desc = "Check Python syntax"
            tile = self.tile(title, desc, glyph, self.go_to(key))
            box.addWidget(tile)
            if key == keys[0] and not self.active:
                tile.setFocus()
        if not keys:
            box.addWidget(label("Pick a card in Customize or browse All tools."))
        if not all_tools:
            row = QHBoxLayout()
            row.addWidget(button("All tools  →", lambda: self.home(True), "link"))
            row.addStretch()
            if not self.active:
                row.addWidget(button("Open tutor", self.send("Open tutor"), "link"))
            box.addLayout(row)
        box.addStretch()
        if not all_tools:
            box.activate()
            area = self.pet.screen().availableGeometry()
            self.resize(self.width(), min(area.height() - 82, box.sizeHint().height() + 8))

    def continue_work(self, box: QVBoxLayout) -> None:
        if self.active:
            box.addWidget(button("Resume guidance", self.send("Resume guidance"), "primary"))
            return
        if self.pet.demo:
            return
        try:
            plans = self.factory.plans()
        except (OSError, ValueError):
            plans = []
        if plans:
            key_id, caption = plans[0]

            def open_plan() -> None:
                self.hide()
                self.resume.emit(key_id)

            box.addWidget(
                self.tile(
                    "Continue offline",
                    caption,
                    "\ue768",
                    open_plan,
                    short=True,
                )
            )

    def go_to(self, key: str) -> Callable[[], None]:
        return lambda: self.group(key)

    def send(self, key: str) -> Callable[[], None]:
        def dispatch() -> None:
            self.hide()
            self.navigate.emit(key)

        return dispatch

    def group(self, key: str) -> None:
        box = self.page("Tools")
        box.addWidget(label(GROUPS[key][0], "title"))
        demo = self.pet.demo
        actions: list[tuple[str, str]] = []
        if key == "Learn":
            if demo:
                actions = [
                    ("Try a bug hint", "Bug demo"),
                    ("Try a guided workflow", "Workflow demo"),
                ]
            else:
                box.addWidget(
                    label(
                        "Review the destination before choosing a display, region or image. Opening options shares nothing."
                    )
                )
                actions = [
                    ("Screen, region or image", "Analyze options"),
                    ("Step-by-step roadmap", "Roadmap"),
                ]
        elif key == "Code":
            actions = [("Verify Python syntax", "Verify Python")]
            if not demo:
                actions.insert(0, ("Debug with hints", "Debug"))
        elif key == "Study":
            if not demo:
                box.addWidget(
                    label("Pick a chapter online or practice a saved topic offline.", "muted")
                )
                actions.append(("Browse study chapters", "Study"))
            actions.append(("Practice and review", "Review planner"))
            actions.append((self.pet.focus_action.text(), "Focus"))
            if self.pet.pause_action.isVisible():
                actions.append((self.pet.pause_action.text(), "Pause"))

        elif key == "Library":
            actions = [("Saved plans", "Saved plans"), ("History and summaries", "History")]
        elif key == "Reminders" and not demo:
            box.addWidget(button("Add reminder", self.add_reminder, "primary"))
            box.addWidget(label("Upcoming and overdue", "section"))
            try:
                items = self.pet._store().pending()
                if not items:
                    box.addWidget(label("No reminders scheduled.", "muted"))
                for due, msg in items:
                    prefix = "Overdue  ·  " if due < datetime.now() else ""
                    box.addWidget(label(prefix + due.strftime("%d %b, %H:%M") + "   " + msg))
            except (OSError, sqlite3.Error, ValueError):
                box.addWidget(label("Could not read local reminders."))
        for i, (title, action) in enumerate(actions):
            box.addWidget(button(title, self.send(action), "primary" if i == 0 else ""))
        if key == "Study" and not demo:
            box.addWidget(button("Exam Companion", self.edit_exam))
        box.addStretch()

    def add_reminder(self) -> None:
        self.pet._add_alert()
        self.group("Reminders")
