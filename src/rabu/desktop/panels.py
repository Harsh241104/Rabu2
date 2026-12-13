"""Small, local-only tools for the desktop companion."""

from datetime import date
from html import unescape

from PySide6.QtCore import Qt, QThread
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from rabu.bootstrap import ApplicationFactory

_STYLE = """
QDialog { background: #081228; }
QLabel, QLineEdit, QPlainTextEdit, QListWidget, QComboBox { color: #e7f7ff; font-size: 13px; }
QLabel#heading { font-size: 19px; font-weight: 700; color: #9ffff0; }
QLineEdit, QPlainTextEdit, QListWidget, QComboBox {
    background: #0d2637; border: 1px solid #285268; border-radius: 8px; padding: 8px;
    selection-background-color: #18596a; selection-color: white;
}
QListWidget::item { padding: 9px; border-bottom: 1px solid #285268; }
QListWidget::item:selected { background: #18596a; }
QPushButton { padding: 9px; background: #19d9a5; color: #06151b; border-radius: 8px; font-weight: 700; }
QPushButton:disabled { background: #466175; }
QPushButton:hover { background: #78f5d1; }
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
        self.key = None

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
        self.job = None
        if page == "Study":
            self.chapters = factory.chapters()
            self.label(
                "Choose a Python tutorial chapter. Only the official page is requested. No screenshot, account or AI provider is used."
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
        if self.job.key:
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
        self.label(
            "Select where your approved image and task may go. This choice lasts until you close Rabu."
        )
        try:
            choices = self.factory.choices()
        except ValueError:
            choices = []
        if self.factory.demo_mode:
            self.label("Demo mode uses local fixtures.")
            self.action("Close").clicked.connect(self.reject)
            return
        self.routes = QComboBox()
        for key, title in choices:
            self.routes.addItem(title, key)
        if self.factory.route == "custom":
            self.routes.addItem("Current custom provider", "custom")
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
        if route == "new":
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
        self.result = self.label("")
        self.action("Check syntax").clicked.connect(self.check_code)

    def check_code(self) -> None:
        self.result.setText(self.factory.check_python(self.editor.toPlainText()))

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
        self.items = QListWidget()
        self.items.setWordWrap(True)
        self.box.addWidget(self.items)
        for key, title in entries:
            item = QListWidgetItem(title)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.items.addItem(item)
        if plans:
            self.action("Resume offline").clicked.connect(self.choose_plan)
            self.items.itemDoubleClicked.connect(self.choose_plan)
        else:
            self.details = QPlainTextEdit()
            self.details.setReadOnly(True)
            self.box.addWidget(self.details)
            self.items.currentRowChanged.connect(self.show_summary)
        self.items.setCurrentRow(0)

    def choose_plan(self) -> None:
        self.plan_id = self.items.currentItem().data(Qt.ItemDataRole.UserRole)
        self.accept()

    def show_summary(self) -> None:
        item = self.items.currentItem()
        if item is None:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        try:
            self.details.setPlainText(summary_text(self.factory.summary(key)))
        except (KeyError, OSError, ValueError):
            self.details.setPlainText("This session is unavailable.")


class GateDialog(QDialog):
    """Local planner and retrieval practice share the same topic memory."""

    def __init__(self, parent, factory, pet):
        super().__init__(parent)
        self.setWindowTitle("Fird | GATE")
        self.setStyleSheet(
            _STYLE
            + """
        QTabWidget::pane {border:0}
        QTabBar::tab {background:#103244;color:#c0deee;padding:10px 18px}
        QTabBar::tab:selected {background:#19d9a5;color:#081228}
        QDateEdit {background:#e7f7ff;color:#102738;padding:6px;border-radius:6px}
        """
        )
        self.setFixedWidth(466)
        self.pet = pet
        self.book = factory.notebook
        self.today = date.today
        self.card = None
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        head = QLabel("GATE   /   Study with Fird")
        head.setObjectName("heading")
        root.addWidget(head)
        root.addWidget(
            QLabel(
                "Demo progress lasts until exit."
                if factory.demo_mode
                else "Saved on this device. No screen or network access."
            )
        )
        tabs = QTabWidget()
        root.addWidget(tabs)
        plan, quiz = QWidget(), QWidget()
        tabs.addTab(plan, "Revision plan")
        tabs.addTab(quiz, "Practice")
        box = QVBoxLayout(plan)
        box.setSpacing(10)
        box.addWidget(QLabel("Choose a topic or type your own"))
        self.topic = QComboBox()
        self.topic.setEditable(True)
        self.topic.lineEdit().setMaxLength(64)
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
        self.due.setDate(self.today())
        row.addWidget(self.due)
        self.duration = QComboBox()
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
        self.focus = QPushButton("Cancel active focus" if pet.study.isActive() else "Start focus")
        self.focus.clicked.connect(self.start_focus)
        buttons.addWidget(self.focus)
        self.listing = QListWidget()
        self.listing.itemClicked.connect(self.select_topic)
        box.addWidget(self.listing)
        self.review = QPushButton("I revised the selected topic")
        self.review.clicked.connect(self.revise)
        box.addWidget(self.review)
        self.note = QLabel("Start small. Try one problem before reading the solution.")
        self.note.setWordWrap(True)
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        box.addWidget(self.note)
        practice = QVBoxLayout(quiz)
        practice.setSpacing(10)
        practice.addWidget(QLabel("Original warm-up questions"))
        self.subject = QComboBox()
        self.subject.addItems([t for t in self.book.topics if self.book.next_card(t)])
        self.subject.setCurrentText(name)
        practice.addWidget(self.subject)
        self.question = QLabel()
        self.question.setWordWrap(True)
        self.question.setMinimumHeight(50)
        practice.addWidget(self.question)
        self.options = []
        for i in range(3):
            button = QPushButton()
            button.clicked.connect(lambda checked=False, n=i: self.answer(n))
            self.options.append(button)
            practice.addWidget(button)
        self.result = QLabel()
        self.result.setWordWrap(True)
        self.result.setMinimumHeight(48)
        practice.addWidget(self.result)
        self.advance = QPushButton("Next question")
        self.advance.clicked.connect(self.ask)
        practice.addWidget(self.advance)
        self.stats = QLabel()
        self.stats.setWordWrap(True)
        self.stats.setTextFormat(Qt.TextFormat.PlainText)
        practice.addWidget(self.stats)
        self.subject.currentIndexChanged.connect(self.ask)
        self.refresh()
        if self.listing.currentItem():
            self.select_topic(self.listing.currentItem())
        self.ask()

    def select_topic(self, item):
        name, due = item.data(Qt.ItemDataRole.UserRole)
        self.topic.setCurrentText(name)
        self.due.setDate(date.fromisoformat(due))
        self.subject.setCurrentText(name)

    def refresh(self):
        self.listing.clear()
        for name, due, count, minutes in self.book.plan():
            when = "Due now" if due <= self.today().isoformat() else due
            item = QListWidgetItem(f"{name}   /   {when}\n{count} reviews    {minutes} focus min")
            item.setData(Qt.ItemDataRole.UserRole, (name, due))
            self.listing.addItem(item)
            if name == self.topic.currentText().strip():
                self.listing.setCurrentItem(item)
        scores = self.book.scores()
        self.stats.setText(
            "\n".join(
                f"{topic}    {total - errors}/{total} correct    {pending} to retry"
                for topic, total, errors, pending in scores
            )
            or "Missed questions return for practice."
        )
        if scores and scores[0][3]:
            self.stats.setText("Revisit first - " + scores[0][0] + "\n" + self.stats.text())

    def schedule(self):
        name = self.topic.currentText().strip()
        if not name:
            self.note.setText("Enter a topic first.")
            return False
        self.book.schedule(name, self.duration.currentData(), self.due.date().toPython())
        if self.topic.findText(name) < 0:
            self.topic.addItem(name)
        self.refresh()
        self.note.setText("Saved. Try recalling the key idea from memory.")
        return True

    def start_focus(self):
        if self.pet.study.isActive():
            self.pet.toggle_study()
            self.pet.focus_topic = None
            self.focus.setText("Start focus")
            self.note.setText("Focus stopped. No minutes recorded.")
        elif self.schedule():
            self.pet.focus_topic = self.topic.currentText().strip()
            self.pet.focus_minutes = self.duration.currentData()
            self.pet.toggle_study()
            self.accept()

    def revise(self):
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

    def ask(self):
        self.card = self.book.next_card(self.subject.currentText(), self.card)
        self.question.setText(self.card.prompt)
        for button, text in zip(self.options, self.card.choices, strict=True):
            button.setText(text)
            button.setStyleSheet("")
            button.setEnabled(True)
        self.result.setText("Predict the result, then choose an answer.")
        self.advance.setEnabled(False)

    def answer(self, index):
        if self.advance.isEnabled():
            return
        good = self.book.answer(self.card, index, self.today())
        for button in self.options:
            button.setEnabled(False)
        self.options[index].setStyleSheet(
            "color:#081228;background:#78f5d1" if good else "color:#081228;background:#ffbd97"
        )
        self.advance.setEnabled(True)
        self.result.setText(
            ("Well done! " if good else "Try this again later. ") + self.card.reason
        )
        self.refresh()
