"""Small, local-only tools for the desktop companion."""

from html import unescape

from PySide6.QtCore import Qt, QThread
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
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
