"""Review schedule, practice cards and focus controls."""

from datetime import date
from typing import Protocol

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QFormLayout,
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

from rabu.bootstrap import ApplicationFactory, Card
from rabu.desktop.style import DIALOG_STYLE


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
            DIALOG_STYLE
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
