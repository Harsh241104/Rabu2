"""Local-only workflow checks. No screen, network or personal data."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QMessageBox

from rabu.bootstrap import ApplicationFactory
from rabu.desktop.panels import ToolsDialog
from rabu.domain.enums import GuidanceMode
from rabu.domain.sessions import SessionEvent
from rabu.storage.repository import SessionRepository


def test_history_title_filter_and_delete(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    repo = SessionRepository(Path(".data/sessions.sqlite3"))
    key = repo.start(GuidanceMode.BUG, "Case 100%", "offline")
    repo.record(key, SessionEvent("hint", "Test", 1))
    repo.finish(key)
    active = repo.start(GuidanceMode.WORKFLOW, "Another case", "analysis")
    assert not repo.delete_finished(active)
    assert not ApplicationFactory(demo_mode=True).delete_history(key, confirmed=True)
    factory = ApplicationFactory()
    assert not factory.delete_history(key)
    dialog = ToolsDialog(None, factory, "History")
    qtbot.addWidget(dialog)
    assert dialog.items.count() == 2
    assert not dialog.remove.isEnabled()
    dialog.filter_mode.setCurrentIndex(1)
    dialog.search.setText("CASE 100%")
    assert dialog.items.count() == 1 and dialog.remove.isEnabled()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    dialog.remove.click()
    assert len(repo.get(key)[1]) == 1
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    dialog.remove.click()
    assert dialog.items.count() == 0 and not dialog.details.toPlainText()
    assert len(repo.recent()) == 1 and repo.get(active)[0].title == "Another case"
    with pytest.raises(KeyError):
        repo.get(key)
    factory.close()
