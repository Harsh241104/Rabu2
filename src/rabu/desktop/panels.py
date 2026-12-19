"""Small, local-only tools for the desktop companion."""

from datetime import date, datetime
from html import unescape
from pathlib import Path
from typing import Protocol

from PySide6.QtCore import QDate, Qt, QThread
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from rabu.bootstrap import ApplicationFactory, Card
from rabu.verification.patch_engine import PatchEngine, PatchPreview

_STYLE = """
QDialog { background: #111e2b; }
QLabel, QLineEdit, QListWidget, QComboBox, QPushButton, QTabBar, QDateEdit { font-family: "Segoe UI"; }
QCheckBox { color:#e7f7ff; }
QLabel, QLineEdit, QPlainTextEdit, QListWidget, QComboBox { color: #e7f7ff; font-size: 13px; }
QLabel#heading { font-size: 19px; font-weight: 700; color: #9ffff0; }
QLineEdit, QPlainTextEdit, QListWidget, QComboBox {
    background: #203341; border: 1px solid #285268; border-radius: 8px; padding: 8px;
    selection-background-color: #18596a; selection-color: white;
}
QListWidget::item { padding: 9px; border-bottom: 1px solid #285268; }
QListWidget::item:selected { background: #18596a; }
QPushButton { padding: 9px; background: #83f1cf; color: #06151b; border-radius: 8px; font-weight: 700; }
QPushButton:hover { background: #a5f9e4; }
QPushButton[secondary="true"] { background:#203341; color:#e7f7ff; border:1px solid #557388; }
QPushButton[secondary="true"]:hover { background:#285268; }
QPushButton:disabled, QPushButton[secondary="true"]:disabled { background:#314654; color:#b2c8d6; }
QPushButton:focus, QPushButton[secondary="true"]:focus, QComboBox:focus, QDateEdit:focus,
QLineEdit:focus, QListWidget:focus, QPlainTextEdit:focus { border:2px solid #ffbd68; }
"""


def summary_text(summary: str, *, include_flow: bool = True) -> str:
    """Replace the application's fixed Mermaid footer with a native flow."""
    text, marker, _ = summary.rpartition("\nProgress flow:\n```mermaid\n")
    if not marker:
        return summary
    if not include_flow:
        return unescape(text).rstrip()
    return unescape(text) + "\nAnalyze   \u2192   Guidance   \u2192   Practice   \u2192   Summary"


class _ChapterJob(QThread):
    def __init__(self, factory: ApplicationFactory, chapter: str):
        super().__init__()
        self.factory = factory
        self.chapter = chapter
        self.key: str | None = None

    def run(self) -> None:
        try:
            self.key = self.factory.study(self.chapter)
        except (OSError, ValueError, RuntimeError, KeyError):
            # Show a static error and never echo a network response.
            self.key = None


class ToolsDialog(QDialog):
    def __init__(self, parent: QWidget, factory: ApplicationFactory, page: str) -> None:
        super().__init__(parent)
        self.factory = factory
        self.plan_id: str | None = None
        self.setWindowTitle("Rabu | " + page)
        self.setStyleSheet(_STYLE)
        self.setMinimumWidth(440)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(20, 20, 20, 20)
        self.box.setSpacing(12)
        self.label(page).setObjectName("heading")
        self.job: _ChapterJob | None = None
        if page == "Study":
            self.chapters = factory.chapters()
            self.label(
                "Choose an official documentation outline. Only the listed page is requested. No screenshot, account or AI provider is used."
            )
            self.topics = QComboBox()
            self.topics.addItems(list(self.chapters))
            self.box.addWidget(self.topics)
            self.source = self.label(
                self.chapters.get(self.topics.currentText(), "Study is unavailable in demo mode.")
            )
            self.topics.currentTextChanged.connect(
                lambda name: self.source.setText(self.chapters[name])
            )
            self.fetch = self.action("Fetch outline and save practice plan")
            self.fetch.setEnabled(bool(self.chapters))
            self.fetch.clicked.connect(self.start_study)
            self.feedback = self.label("")
        elif page == "Settings":
            self.settings()
        elif page == "Verify Python":
            self.verify()
        else:
            self.library(page == "Saved plans")

    def start_study(self) -> None:
        self.fetch.setEnabled(False)
        self.topics.setEnabled(False)
        self.feedback.setText("Reading the selected chapter...")
        self.job = _ChapterJob(self.factory, self.topics.currentText())
        self.job.finished.connect(self.study_ready)
        self.job.start()

    def reject(self) -> None:
        if self.job and self.job.isRunning():
            self.feedback.setText("Waiting for the current request to finish.")
            return
        super().reject()

    def study_ready(self) -> None:
        if self.job and self.job.key:
            self.plan_id = self.job.key
            self.accept()
        else:
            self.fetch.setEnabled(True)
            self.topics.setEnabled(True)
            self.feedback.setText("Could not read this chapter. Try again or open a saved plan.")

    def label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        self.box.addWidget(label)
        return label

    def action(self, text: str) -> QPushButton:
        button = QPushButton(text)
        self.box.addWidget(button)
        return button

    def settings(self) -> None:
        from rabu.desktop.avatars import AVATARS

        pet = getattr(self.parentWidget(), "_floating", None)
        if pet is not None:
            self.label("Avatar")
            self.avatar = QComboBox()
            self.avatar.setAccessibleName("Avatar")
            for key, label in AVATARS.items():
                self.avatar.addItem(label, key)
            self.avatar.setCurrentIndex(self.avatar.findData(pet.sprite.avatar))
            self.avatar.currentIndexChanged.connect(
                lambda _: pet.choose_avatar(self.avatar.currentData())
            )
            self.box.addWidget(self.avatar)
        if self.factory.demo_mode:
            self.label("Offline demo uses built-in lessons. No screen capture or upload.")
            self.action("Close").clicked.connect(self.reject)
            return
        self.label(
            "Select where your approved image and task may go. This choice lasts until you close Rabu."
        )
        try:
            choices = self.factory.choices()
        except ValueError:
            choices = []
        self.routes = QComboBox()
        self.routes.setAccessibleName("Analysis provider")
        for key, title in choices:
            self.routes.addItem(title, key)
        if self.factory.route == "custom":
            self.routes.addItem("Current custom provider", "custom")
        if not choices and self.factory.route != "custom":
            self.label(
                "No provider configured. If Ollama and qwen2.5vl:3b are installed, use the local preset. Otherwise enter a provider below."
            )
            self.routes.addItem("Local Ollama / qwen2.5vl:3b", "ollama")
        self.routes.addItem("Set up another provider...", "new")
        self.box.addWidget(self.routes)
        self.endpoint = QLineEdit()
        self.model = QLineEdit()
        self.secret = QLineEdit()
        self.secret.setMaxLength(2048)
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        for field, prompt in (
            (self.endpoint, "Full provider API URL"),
            (self.model, "Model name for chat endpoints"),
            (self.secret, "API key (optional for local providers)"),
        ):
            field.setPlaceholderText(prompt)
            field.setAccessibleName(prompt)
            self.box.addWidget(field)
        self.routes.currentIndexChanged.connect(self.update_fields)
        self.routes.setCurrentIndex(max(0, self.routes.findData(self.factory.route)))
        self.update_fields()
        self.label(
            "Use only trusted endpoints. Custom credentials stay in memory. Cloud analysis uses local OCR, which can miss secrets."
        )
        self.warning = self.label("")
        self.warning.hide()
        self.action("Apply to next analysis").clicked.connect(self.apply_route)

    def update_fields(self) -> None:
        for field in (self.endpoint, self.model, self.secret):
            field.setVisible(self.routes.currentData() == "new")

    def apply_route(self) -> None:
        route = self.routes.currentData()
        if route == "ollama":
            self.factory.use_custom("http://127.0.0.1:11434/api/chat", "qwen2.5vl:3b", "")
        elif route == "new":
            try:
                self.factory.use_custom(self.endpoint.text(), self.model.text(), self.secret.text())
            except ValueError as exc:
                self.warning.setText(str(exc))
                self.warning.show()
                return
        else:
            self.factory.route = route
        self.secret.clear()
        self.accept()

    def verify(self) -> None:
        self.label("Python syntax only. Code stays on this device and is never run.")
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("Paste a Python snippet here")
        self.editor.setStyleSheet("font-family: Consolas")
        self.box.addWidget(self.editor)
        self.result_label = self.label("")
        self.action("Check syntax").clicked.connect(self.check_code)
        if not self.factory.demo_mode:
            self.action("Review a local diff...").clicked.connect(lambda: PatchDialog(self).exec())

    def check_code(self) -> None:
        self.result_label.setText(self.factory.check_python(self.editor.toPlainText()))

    def library(self, plans: bool) -> None:
        entries = self.factory.plans() if plans else self.factory.history()
        if not entries:
            self.label(
                "No saved plans yet. Analyze an image to save one." if plans else "No sessions yet."
            )
            self.action("Close").clicked.connect(self.reject)
            return
        self.label(
            "Resume a saved position without a new capture or network request."
            if plans
            else "Recent sessions on this device, newest first."
        )
        if not plans:
            row = QHBoxLayout()
            self.search = QLineEdit()
            self.search.setPlaceholderText("Search session titles")
            self.search.setAccessibleName("Search session titles")
            self.search.setMaxLength(200)
            self.filter_mode = QComboBox()
            self.filter_mode.setAccessibleName("Filter guidance mode")
            for title, mode in (("All modes", ""), ("Bug", "bug"), ("Workflow", "workflow")):
                self.filter_mode.addItem(title, mode)
            row.addWidget(self.search)
            row.addWidget(self.filter_mode)
            self.box.addLayout(row)
            self.total = self.label("")
        self.items = QListWidget()
        self.items.setWordWrap(True)
        self.box.addWidget(self.items)
        if plans:
            for key, title in entries:
                item = QListWidgetItem(title)
                item.setData(Qt.ItemDataRole.UserRole, key)
                self.items.addItem(item)
            self.action("Resume offline").clicked.connect(self.choose_plan)
            self.items.itemDoubleClicked.connect(self.choose_plan)
        else:
            self.details = QPlainTextEdit()
            self.details.setReadOnly(True)
            self.box.addWidget(self.details)
            self.remove = self.action("Delete selected session...")
            self.remove.setVisible(not self.factory.demo_mode)
            self.remove.clicked.connect(self.remove_session)
            self.items.currentRowChanged.connect(self.show_summary)
            self.search.textChanged.connect(self.refresh_history)
            self.filter_mode.currentIndexChanged.connect(self.refresh_history)
            self.refresh_history()
        self.items.setCurrentRow(0)

    def refresh_history(self) -> None:
        self.items.clear()
        self.details.clear()
        rows = self.factory.history_matches(self.search.text(), self.filter_mode.currentData())
        for row in rows:
            stamp = row.started_at[:16].replace("T", " ")
            item = QListWidgetItem(f"{stamp} UTC  /  {row.mode.value}  /  {row.title[:80]}")
            item.setData(Qt.ItemDataRole.UserRole, row.session_id)
            item.setData(Qt.ItemDataRole.UserRole + 1, bool(row.ended_at))
            self.items.addItem(item)
        completed = sum(bool(row.ended_at) for row in rows)
        self.total.setText(
            f"{len(rows)} shown (latest 100 matches)  /  {completed} ended  /  {sum(row.source == 'offline' for row in rows)} offline"
        )
        self.items.setCurrentRow(0)
        self.remove.setEnabled(bool(rows and rows[0].ended_at))

    def remove_session(self) -> None:
        item = self.items.currentItem()
        if not item or self.factory.demo_mode or not item.data(Qt.ItemDataRole.UserRole + 1):
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        if (
            QMessageBox.question(
                self,
                "Delete session?",
                "Remove the selected local session and all its events? Saved plans will remain. This cannot be undone.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        if not self.factory.delete_history(key, confirmed=True):
            QMessageBox.warning(self, "History", "This session could not be removed.")
        self.refresh_history()

    def choose_plan(self) -> None:
        self.plan_id = self.items.currentItem().data(Qt.ItemDataRole.UserRole)
        self.accept()

    def show_summary(self) -> None:
        item = self.items.currentItem()
        if item is None:
            return
        self.remove.setEnabled(bool(item.data(Qt.ItemDataRole.UserRole + 1)))
        key = item.data(Qt.ItemDataRole.UserRole)
        try:
            self.details.setPlainText(summary_text(self.factory.summary(key)))
        except (KeyError, OSError, ValueError):
            self.details.setPlainText("This session is unavailable.")


class _QuestionDialog(QDialog):
    """Author a local card for one selected topic."""

    def __init__(self, parent: QWidget, topic: str):
        super().__init__(parent)
        self.setWindowTitle("Add practice question")
        self.resize(430, 360)
        form = QFormLayout(self)
        name = QLabel()
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setWordWrap(True)
        name.setText(topic)
        form.addRow("Topic", name)
        self.prompt = QLineEdit()
        self.prompt.setMaxLength(220)
        form.addRow("Question", self.prompt)
        self.answers = []
        for i in range(3):
            line = QLineEdit()
            line.setMaxLength(64)
            self.answers.append(line)
            form.addRow(f"Choice {i + 1}", line)
        self.correct = QComboBox()
        self.correct.addItems(["Choice 1", "Choice 2", "Choice 3"])
        self.correct.setCurrentIndex(-1)
        form.addRow("Correct answer", self.correct)
        self.reason = QLineEdit()
        self.reason.setMaxLength(180)
        form.addRow("Explanation", self.reason)
        self.status = QLabel(
            "Enter three distinct answers. Keep sensitive details out of practice questions."
        )
        self.status.setWordWrap(True)
        form.addRow(self.status)
        self.save = QPushButton("Save local question")
        form.addRow(self.save)


class FocusPet(Protocol):
    focus_topic: str | None
    focus_minutes: int

    def has_focus(self) -> bool: ...
    def toggle_study(self) -> bool: ...


class GateDialog(QDialog):
    """Local planner and retrieval practice share the same topic memory."""

    def __init__(self, parent: QWidget, factory: ApplicationFactory, pet: FocusPet) -> None:
        super().__init__(parent)
        self.setWindowTitle("Fird | Review planner")
        self.setStyleSheet(
            _STYLE
            + """
        QTabWidget::pane {border:0}
        QTabBar::tab {background:#103244;color:#c0deee;padding:10px 18px}
        QTabBar::tab:selected {background:#83f1cf;color:#081228}
        QDateEdit {background:#e7f7ff;color:#102738;padding:6px;border-radius:6px}
        """
        )
        self.resize(488, 570)
        self.setMinimumWidth(416)
        self.pet = pet
        self.book = factory.notebook
        self.today = date.today
        self.card: Card | None = None
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        head = QLabel("Review planner")
        head.setObjectName("heading")
        root.addWidget(head)
        root.addWidget(
            QLabel(
                "Offline demo  ·  Practice resets when you close Rabu."
                if factory.demo_mode
                else "Saved on this device. No screen or network access."
            )
        )
        self.tabs = tabs = QTabWidget()
        root.addWidget(tabs)
        plan, quiz = QWidget(), QWidget()
        tabs.addTab(plan, "Revision plan")
        tabs.addTab(quiz, "Practice")
        progress = QWidget()
        tabs.addTab(progress, "Progress")
        progress_box = QVBoxLayout(progress)
        self.insights = QPlainTextEdit()
        self.insights.setAccessibleName("Local progress and practice recommendations")
        self.insights.setReadOnly(True)
        progress_box.addWidget(self.insights)
        self.suggest = QPushButton("Open recommended topic")
        self.suggest.clicked.connect(self.recommend)
        progress_box.addWidget(self.suggest)
        box = QVBoxLayout(plan)
        box.setSpacing(10)
        box.addWidget(QLabel("Choose a topic or type your own"))
        self.topic = QComboBox()
        self.topic.setAccessibleName("Topic to review")
        self.topic.setEditable(True)
        if (editor := self.topic.lineEdit()) is not None:
            editor.setMaxLength(64)
        self.topic.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.topic.addItems(self.book.topics)
        name, minutes = self.book.settings()
        self.topic.setCurrentText(name)
        box.addWidget(self.topic)
        row = QHBoxLayout()
        row.addWidget(QLabel("Review on"))
        self.due = QDateEdit()
        self.due.setDisplayFormat("dd MMM yyyy")
        self.due.setCalendarPopup(True)
        self.due.setDate(QDate.fromString(self.today().isoformat(), Qt.DateFormat.ISODate))
        row.addWidget(self.due)
        self.due.setAccessibleName("Review date")
        self.duration = QComboBox()
        self.duration.setAccessibleName("Focus duration")
        for n in (15, 25, 45, 60):
            self.duration.addItem(f"{n} min", n)
        self.duration.setCurrentIndex(self.duration.findData(minutes))
        row.addWidget(self.duration)
        box.addLayout(row)
        buttons = QHBoxLayout()
        box.addLayout(buttons)
        self.save = QPushButton("Save plan")
        self.save.clicked.connect(self.schedule)
        buttons.addWidget(self.save)
        self.focus = QPushButton("Cancel active focus" if pet.has_focus() else "Start focus")
        self.focus.clicked.connect(self.start_focus)
        buttons.addWidget(self.focus)
        self.empty_plan = QLabel("No reviews yet. Save a topic above or open Practice for a quiz.")
        self.empty_plan.setWordWrap(True)
        self.empty_plan.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_plan.setStyleSheet(
            "background:#203341;color:#c6ddea;border-radius:12px;padding:16px;"
        )
        box.addWidget(self.empty_plan, 1)
        self.listing = QListWidget()
        self.listing.setAccessibleName("Saved review topics")
        self.listing.itemClicked.connect(self.select_topic)
        self.listing.itemActivated.connect(self.select_topic)
        self.listing.setWordWrap(True)
        box.addWidget(self.listing)
        self.add_question = QPushButton("Add question to current topic...")
        self.add_question.clicked.connect(self.write_question)
        box.addWidget(self.add_question)
        self.review = QPushButton("I revised the selected topic")
        self.review.clicked.connect(self.revise)
        self.listing.currentItemChanged.connect(
            lambda item, _: self.review.setEnabled(item is not None)
        )
        box.addWidget(self.review)
        self.note = QLabel("Start small. Try one problem before reading the solution.")
        self.note.setWordWrap(True)
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        box.addWidget(self.note)
        practice = QVBoxLayout(quiz)
        practice.setSpacing(10)
        practice.addWidget(QLabel("Practice by topic"))
        self.subject = QComboBox()
        self.subject.setAccessibleName("Quiz topic")
        self.subject.addItems([t for t in self.book.topics if self.book.next_card(t)])
        self.subject.setCurrentText(name)
        practice.addWidget(self.subject)
        self.question = QLabel()
        self.question.setTextFormat(Qt.TextFormat.PlainText)
        self.question.setWordWrap(True)
        self.question.setMinimumHeight(50)
        practice.addWidget(self.question)
        self.options = []
        for i in range(3):
            button = QPushButton()
            button.clicked.connect(lambda checked=False, n=i: self.answer(n))
            self.options.append(button)
            practice.addWidget(button)
        self.result_label = QLabel()
        self.result_label.setTextFormat(Qt.TextFormat.PlainText)
        self.result_label.setWordWrap(True)
        self.result_label.setMinimumHeight(48)
        practice.addWidget(self.result_label)
        self.advance = QPushButton("Next question")
        self.advance.clicked.connect(self.ask)
        practice.addWidget(self.advance)
        for button in (self.focus, self.add_question, self.review, *self.options):
            button.setProperty("secondary", True)
        self.subject.currentIndexChanged.connect(self.ask)
        self.refresh()
        if self.listing.currentItem():
            self.select_topic(self.listing.currentItem())
        self.ask()

    def write_question(self) -> None:
        topic = self.topic.currentText().strip()
        if not topic:
            self.note.setText("Enter a topic first.")
            return
        dialog = _QuestionDialog(self, topic)

        def save_card() -> None:
            try:
                self.book.add_card(
                    topic,
                    dialog.prompt.text(),
                    (dialog.answers[0].text(), dialog.answers[1].text(), dialog.answers[2].text()),
                    dialog.correct.currentIndex(),
                    dialog.reason.text(),
                )
            except ValueError:
                dialog.status.setText(
                    "Use a unique question, three distinct answers, a correct choice and an explanation."
                )
                return
            dialog.accept()

        dialog.save.clicked.connect(save_card)
        if not dialog.exec():
            return
        for combo in (self.topic, self.subject):
            if combo.findText(topic) < 0:
                combo.addItem(topic)
            combo.setCurrentText(topic)
        self.refresh()
        self.note.setText("Question added. Select Practice to try it.")

    def recommend(self) -> None:
        name = self.book.recommended_topic(self.today())
        if not name:
            return
        self.topic.setCurrentText(name)
        self.refresh()
        if self.listing.currentItem():
            self.select_topic(self.listing.currentItem())
        if self.subject.findText(name) >= 0:
            self.subject.setCurrentText(name)
            if self.advance.isEnabled():
                self.ask()
            self.tabs.setCurrentIndex(1)
        else:
            self.tabs.setCurrentIndex(0)
            self.note.setText("Review this topic from memory, or add a practice question.")

    def select_topic(self, item: QListWidgetItem | None) -> None:
        if item is None:
            return
        name, due = item.data(Qt.ItemDataRole.UserRole)
        self.topic.setCurrentText(name)
        self.due.setDate(QDate.fromString(due, Qt.DateFormat.ISODate))
        self.subject.setCurrentText(name)

    def refresh(self) -> None:
        self.listing.clear()
        for name, due, count, minutes in self.book.plan():
            when = "Due now" if due <= self.today().isoformat() else due
            item = QListWidgetItem(f"{name}   /   {when}\n{count} reviews    {minutes} focus min")
            item.setData(Qt.ItemDataRole.UserRole, (name, due))
            self.listing.addItem(item)
            if name == self.topic.currentText().strip():
                self.listing.setCurrentItem(item)
        empty = self.listing.count() == 0
        self.empty_plan.setVisible(empty)
        self.listing.setVisible(not empty)
        self.review.setEnabled(self.listing.currentItem() is not None)
        summary = "\n\n".join(self.book.insights(self.today()))
        self.suggest.setEnabled(bool(self.book.recommended_topic(self.today())))
        scores = self.book.scores()
        scores_text = (
            "\n".join(
                f"{topic}    {total - errors}/{total} correct    {pending} to retry"
                for topic, total, errors, pending in scores
            )
            or "Missed questions return for practice."
        )
        self.insights.setPlainText(summary + "\n\n" + scores_text)

    def schedule(self) -> bool:
        name = self.topic.currentText().strip()
        if not name:
            self.note.setText("Enter a topic first.")
            return False
        self.book.schedule(
            name,
            self.duration.currentData(),
            date.fromisoformat(self.due.date().toString(Qt.DateFormat.ISODate)),
        )
        if self.topic.findText(name) < 0:
            self.topic.addItem(name)
        self.refresh()
        self.note.setText("Saved. Try recalling the key idea from memory.")
        return True

    def start_focus(self) -> None:
        if self.pet.has_focus():
            if not self.pet.toggle_study():
                self.note.setText("Could not stop this timer. Try again from the pet menu.")
                return
            self.pet.focus_topic = None
            self.focus.setText("Start focus")
            self.note.setText("Focus stopped. No minutes recorded.")
        elif self.schedule():
            self.pet.focus_topic = self.topic.currentText().strip()
            self.pet.focus_minutes = self.duration.currentData()
            if self.pet.toggle_study():
                self.accept()
            else:
                self.note.setText("Another focus session is active. Check the pet menu.")

    def revise(self) -> None:
        item = self.listing.currentItem()
        if not item:
            self.note.setText("Select a saved topic first.")
            return
        name, _ = item.data(Qt.ItemDataRole.UserRole)
        self.book.review(name, self.today())
        self.topic.setCurrentText(name)
        self.refresh()
        self.select_topic(self.listing.currentItem())
        self.note.setText("Good work. Your next review is scheduled.")

    def ask(self) -> None:
        self.card = self.book.next_card(self.subject.currentText(), self.card)
        if self.card is None:
            self.question.setText("Add a question to practice this topic.")
            for button in self.options:
                button.setEnabled(False)
            self.result_label.clear()
            return
        self.question.setText(self.card.prompt)
        for button, text in zip(self.options, self.card.choices, strict=True):
            button.setText(text.replace("&", "&&"))
            button.setAccessibleName(text)
            button.setStyleSheet("")
            button.setEnabled(True)
        self.result_label.setText("Predict the result, then choose an answer.")
        self.advance.setEnabled(False)

    def answer(self, index: int) -> None:
        if self.card is None or self.advance.isEnabled():
            return
        good = self.book.answer(self.card, index, self.today())
        for button in self.options:
            button.setEnabled(False)
        self.options[index].setStyleSheet(
            "color:#081228;background:#78f5d1" if good else "color:#081228;background:#ffbd97"
        )
        self.advance.setEnabled(True)
        self.result_label.setText(
            ("Well done! " if good else "Try this again later. ") + self.card.reason
        )
        self.refresh()


class PatchDialog(QDialog):
    """Opt-in scoped to this modal only. Never populated by model responses."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setWindowTitle("Rabu | Local patch review")
        self.setStyleSheet(_STYLE + "QCheckBox { color: #e7f7ff; }")
        self.resize(780, 580)
        self.engine: PatchEngine | None = None
        self.proposal: PatchPreview | None = None
        layout = QVBoxLayout(self)
        self.toggle = QCheckBox("Enable Co-Pilot for this dialog only")
        self.badge = QLabel("Tutor mode (read only)")
        self.badge.setTextFormat(Qt.TextFormat.PlainText)
        self.choose = QPushButton("Approve one file under the current working folder")
        self.snapshots = QComboBox()
        self.snapshots.setAccessibleName("Backups for selected file")
        self.snapshots.activated.connect(self.invalidate)
        self.restore = QPushButton("Preview restore")
        self.restore.clicked.connect(self.preview_restore)
        self.forget = QPushButton("Delete backup...")
        self.forget.clicked.connect(self.remove_backup)
        self.diff = QPlainTextEdit()
        self.diff.setPlaceholderText(
            "Paste a unified diff starting with --- a/file.py and +++ b/file.py"
        )
        self.review = QPushButton("Validate and preview")
        for widget in (self.toggle, self.badge, self.choose):
            layout.addWidget(widget)
        versions = QHBoxLayout()
        versions.addWidget(self.snapshots, 1)
        versions.addWidget(self.restore)
        versions.addWidget(self.forget)
        layout.addLayout(versions)
        layout.addWidget(self.diff)
        layout.addWidget(self.review)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.before, self.after = QPlainTextEdit(), QPlainTextEdit()
        for view, title in ((self.before, "Before"), (self.after, "After")):
            column = QVBoxLayout()
            column.addWidget(QLabel(title))
            view.setReadOnly(True)
            column.addWidget(view)
            row.addLayout(column)
        self.write = QPushButton("Confirm and apply...")
        self.undo = QPushButton("Roll back last patch")
        layout.addWidget(self.write)
        layout.addWidget(self.undo)
        self.toggle.toggled.connect(self.reset_mode)
        self.choose.clicked.connect(self.select_file)
        self.diff.textChanged.connect(self.invalidate)
        self.review.clicked.connect(self.preview)
        self.write.clicked.connect(self.apply_patch)
        self.undo.clicked.connect(self.rollback)
        self.reset_mode(False)
        self.finished.connect(self.revoke)

    def revoke(self) -> None:
        self.toggle.setChecked(False)
        self.reset_mode(False)

    def invalidate(self) -> None:
        self.proposal = None
        self.write.setEnabled(False)
        self.before.clear()
        self.after.clear()

    def reset_mode(self, enabled: bool) -> None:
        self.engine = None
        self.diff.clear()
        self.invalidate()
        self.badge.setText(
            f"Co-Pilot active | {Path.cwd()}" if enabled else "Tutor mode (read only)"
        )
        self.choose.setEnabled(enabled)
        self.diff.setEnabled(False)
        self.review.setEnabled(False)
        self.undo.setEnabled(False)
        self.load_backups()

    def load_backups(self) -> None:
        self.snapshots.clear()
        if self.engine:
            for path in self.engine.snapshots():
                when = datetime.fromtimestamp(path.stat().st_mtime).strftime("%d %b %Y %H:%M:%S")
                self.snapshots.addItem(f"{when}  /  {path.stem[-8:]}", path)
        has_backups = bool(self.snapshots.count())
        self.snapshots.setPlaceholderText("No prior snapshots")
        if has_backups:
            self.snapshots.setCurrentIndex(0)
        self.snapshots.setEnabled(has_backups)
        self.restore.setEnabled(has_backups)
        self.forget.setEnabled(has_backups)

    def preview_restore(self) -> None:
        if not self.engine or self.snapshots.currentData() is None:
            return
        self.invalidate()
        try:
            patch = self.engine.restore_diff(self.snapshots.currentData())
        except (ValueError, OSError, RuntimeError):
            QMessageBox.warning(
                self,
                "Co-Pilot",
                "The file or backup changed, or the restore exceeds the patch limits.",
            )
            return
        self.diff.setPlainText(patch)
        self.preview()

    def remove_backup(self) -> None:
        if not self.engine or self.snapshots.currentData() is None:
            return
        path = self.snapshots.currentData()
        if (
            QMessageBox.question(
                self,
                "Delete local backup?",
                "Delete the selected backup permanently? The project file stays unchanged.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        self.invalidate()
        try:
            self.engine.remove_snapshot(path, confirmed=True)
            self.load_backups()
        except (ValueError, OSError, RuntimeError):
            QMessageBox.warning(self, "Co-Pilot", "Cannot delete this backup safely.")

    def select_file(self) -> None:
        if not self.toggle.isChecked():
            return
        file, _ = QFileDialog.getOpenFileName(
            self,
            "Approve one file",
            str(Path.cwd()),
            options=QFileDialog.Option.DontResolveSymlinks,
        )
        if not file:
            return
        self.reset_mode(True)
        try:
            self.engine = PatchEngine(Path.cwd(), Path(file), enabled=True)
            self.load_backups()
        except (OSError, ValueError, RuntimeError):
            self.reset_mode(True)
            QMessageBox.warning(
                self,
                "Co-Pilot",
                "Choose a regular file inside this workspace with a safe backup directory.",
            )
            return
        self.badge.setText(f"Co-Pilot active | {file}")
        self.diff.setEnabled(True)
        self.review.setEnabled(True)

    def preview(self) -> None:
        self.invalidate()
        if self.engine is None:
            return
        try:
            self.proposal = self.engine.preview(self.diff.toPlainText())
        except (OSError, ValueError, RuntimeError, OverflowError):
            QMessageBox.warning(
                self, "Co-Pilot", "Check the path, hunk context, size and Python syntax."
            )
            return
        self.before.setPlainText(self.proposal.before)
        self.after.setPlainText(self.proposal.after)
        self.write.setEnabled(True)

    def apply_patch(self) -> None:
        if self.engine is None or self.proposal is None or not self.toggle.isChecked():
            return
        approved, engine = self.proposal, self.engine
        if (
            QMessageBox.question(
                self,
                "Confirm patch",
                "Replace the approved file with the displayed result? A private copy stays in .data/backups/.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        if (
            self.engine is not engine
            or self.proposal is not approved
            or not self.toggle.isChecked()
        ):
            return
        try:
            engine.apply(approved, confirmed=True)
            self.undo.setEnabled(True)
            self.snapshots.setEnabled(False)
            self.restore.setEnabled(False)
            self.forget.setEnabled(False)
            self.choose.setEnabled(False)
            self.diff.setEnabled(False)
            self.review.setEnabled(False)
        except (OSError, ValueError, RuntimeError):
            QMessageBox.warning(
                self, "Co-Pilot", "Apply failed. Verify the file and preview again."
            )
        self.invalidate()

    def rollback(self) -> None:
        if self.engine is None:
            return
        try:
            self.engine.rollback()
        except (OSError, ValueError, RuntimeError):
            QMessageBox.warning(
                self, "Co-Pilot", "Cannot restore safely. Check the file and backup."
            )
            return
        self.reset_mode(False)
        self.toggle.setChecked(False)
