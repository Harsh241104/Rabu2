"""Opt-in review of a local single-file diff."""

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from rabu.desktop.style import DIALOG_STYLE
from rabu.features.copilot.patch_engine import PatchEngine, PatchPreview


class PatchDialog(QDialog):
    """Opt-in scoped to this modal only. Never populated by model responses."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setWindowTitle("Rabu | Local patch review")
        self.setStyleSheet(DIALOG_STYLE + "QCheckBox { color: #e7f7ff; }")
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
