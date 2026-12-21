"""Small, local-only tools for the desktop companion."""

from html import unescape

from PySide6.QtCore import Qt, QThread
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from rabu.bootstrap import ApplicationFactory
from rabu.desktop.style import DIALOG_STYLE
from rabu.features.copilot.dialog import PatchDialog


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
        self.setStyleSheet(DIALOG_STYLE)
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
        from rabu.features.fird.avatars import AVATARS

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
