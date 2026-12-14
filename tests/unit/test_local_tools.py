"""Local-only workflow checks. No screen, network or personal data."""

import json
from datetime import date
from pathlib import Path

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from rabu.bootstrap import ApplicationFactory
from rabu.desktop.panels import GateDialog, ToolsDialog
from rabu.desktop.window import RabuWindow
from rabu.domain.enums import GuidanceMode
from rabu.domain.sessions import SessionEvent
from rabu.plans.study import chapter_plan, fetch_chapter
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


@pytest.mark.parametrize(
    "chapter,domain",
    [("SQLite SELECT", "www.sqlite.org"), ("JavaScript functions", "developer.mozilla.org")],
)
def test_additional_official_sources_offline(tmp_path, monkeypatch, chapter, domain):
    monkeypatch.chdir(tmp_path)
    html = "".join(f"<h2>Topic {i}</h2>" for i in range(8))

    def fetch(title):
        return chapter_plan(title, html)

    monkeypatch.setattr("rabu.bootstrap.fetch_chapter", fetch)
    factory = ApplicationFactory()
    assert domain in factory.chapters()[chapter]
    key = factory.study(chapter)
    payload = json.loads(Path(f".data/plans/{key}.json").read_text(encoding="utf8"))
    assert "<h2>" not in str(payload)
    response = factory.resume(key).run.response
    assert len(response.steps) == 14 and domain in response.summary
    with pytest.raises(KeyError):
        fetch_chapter("https://invalid.test/")
    factory.close()


def test_custom_card_and_recommendation(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    window = RabuWindow(demo_mode=True)
    qtbot.addWidget(window)
    planner = GateDialog(window, window._factory, window._floating)
    qtbot.addWidget(planner)
    planner.topic.setCurrentText("New topic")
    planner.schedule()

    def enter_card():
        editor = QApplication.activeModalWidget()
        editor.prompt.setText("<b>Literal</b>")
        editor.reason.setText("Think it through")
        for i, line in enumerate(editor.answers):
            line.setText("Answer & " + str(i))
        editor.correct.setCurrentIndex(0)
        editor.save.click()

    QTimer.singleShot(20, enter_card)
    planner.add_question.click()
    assert planner.card.topic == "New topic"
    assert planner.question.text() == "<b>Literal</b>"
    planner.options[1].click()
    assert "New topic" in planner.insights.toPlainText()
    planner.suggest.click()
    assert planner.tabs.currentIndex() == 1
    assert planner.book.recommended_topic(date.today()) == "New topic"
    assert not Path(".data/gate.sqlite").exists()


def test_study_omits_navigation_and_noncontent():
    doc = "<nav><h2>Ignore</h2></nav><h2>Heading <script>code</script></h2>"
    doc += "".join(f"<h3>Topic {i}</h3>" for i in range(5))
    plan = chapter_plan("JavaScript functions", doc)
    assert plan.steps[1].title == "Heading"
    assert len(plan.steps) == 12
