"""Synthetic desktop navigation, without provider calls or desktop capture."""

from datetime import datetime, timedelta

import pytest
from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
)

from rabu.domain.enums import GuidanceMode
from rabu.features.fird.home import CARDS
from rabu.features.learning.tutor import RabuWindow


@pytest.fixture(autouse=True)
def isolated(qapp, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # Offscreen Qt has no system font catalogue on Windows.
    if "Segoe UI" not in QFontDatabase.families():
        for face in ("segoeui.ttf", "seguisb.ttf", "segoeuib.ttf", "segmdl2.ttf"):
            QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + face)


def open_home(qtbot, demo=False):
    w = RabuWindow(floating=True, demo_mode=demo)
    qtbot.addWidget(w)
    w.show()
    qtbot.mouseClick(w._floating, Qt.MouseButton.LeftButton)
    assert w._home.isVisible()
    return w, w._home


def control(home, name):
    buttons = home.scroller.widget().findChildren(QPushButton)
    matches = [b for b in buttons if name in (b.text(), b.accessibleName())]
    assert len(matches) == 1, [b.text() or b.accessibleName() for b in buttons]
    return matches[0]


@pytest.mark.parametrize("mask", range(8))
def test_cards_restart_and_recovery(qtbot, mask):
    w, h = open_home(qtbot)
    control(h, "Customize").click()
    page = h.scroller.widget()
    page.findChild(QLineEdit).setText("Sam")
    page.findChild(QComboBox).setCurrentText("Developer")
    checks = page.findChildren(QCheckBox)
    assert len(checks) == 3 and all(c.isChecked() for c in checks)
    for i, check in enumerate(checks):
        check.setChecked(bool(mask & (1 << i)))
    control(h, "Save changes").click()
    expected = [k for i, k in enumerate(CARDS) if mask & (1 << i)]
    assert h.selected == expected
    w.close()
    _, other = open_home(qtbot)
    assert other.user == "Sam" and other.profile == "Developer"
    assert [
        b.accessibleName() for b in other.scroller.widget().findChildren(QPushButton, "tile")
    ] == expected
    control(other, "All tools  →").click()
    for name in ("Learn", "Code", "Study", "Reminders", "My Library"):
        assert control(other, name).isEnabled()
    control(other, "Customize").click()
    control(other, "Reset cards").click()
    control(other, "Save changes").click()
    assert other.selected == ["Learn", "Study"]


@pytest.mark.parametrize(
    "name,action,roadmap",
    [
        ("Learn", "Screen, region or image", False),
        ("Learn", "Step-by-step roadmap", True),
        ("Code", "Debug with hints", False),
    ],
)
def test_navigation_cannot_capture(qtbot, name, action, roadmap):
    w, h = open_home(qtbot)
    assert not h.user
    control(h, "All tools  →").click()
    control(h, name).click()
    control(h, action).click()
    assert w._actions.isVisible() and not h.isVisible()
    assert w._roadmap.isChecked() == roadmap
    if name == "Code":
        assert w._goal.text() == "Debug with hints"
    assert w._service is None and w._thread is None and w._run is None


@pytest.mark.parametrize("mode", list(GuidanceMode))
def test_demo_lessons_and_resume(qtbot, mode, tmp_path):
    w, h = open_home(qtbot, True)
    assert "Reminders" not in h.available
    control(h, "Customize").click()
    control(h, "Save changes").click()
    assert not (tmp_path / ".data/companion.ini").exists()
    qtbot.keyClick(control(h, "Learn"), Qt.Key.Key_Space)
    control(h, "Try a bug hint" if mode == GuidanceMode.BUG else "Try a guided workflow").click()
    qtbot.waitUntil(lambda: w._thread is None and w._run is not None)
    assert w._run.response.mode == mode
    w._next.click()
    w._collapse.click()
    qtbot.keyClick(w._floating, Qt.Key.Key_Home)
    control(h, "Resume guidance").click()
    assert w._run.current.position == 2 and w._controls.isVisible()
    w._end.click()
    assert w._summary.isVisible()


def test_focus_settings_and_reminders(qtbot):
    w, h = open_home(qtbot)
    control(h, "Study").click()
    control(h, "Start 25-minute focus").click()
    assert w._floating.study.isActive()
    w._pet_action("Home")
    control(h, "Study").click()
    control(h, "Pause focus").click()
    assert not w._floating.study.isActive()
    menu = w._floating.menu.actions()
    assert [a.text() for a in menu] == ["Settings", "Hide to tray", "Close"]
    menu[0].trigger()
    h.scroller.widget().findChild(QCheckBox).click()
    assert w._floating.sprite.quiet
    now = datetime.now()
    w._floating._store().add("Read", now.strftime("%H:%M"), now - timedelta(hours=1))
    control(h, "‹  Home").click()
    control(h, "All tools  →").click()
    control(h, "Reminders").click()
    assert control(h, "Add reminder").isEnabled()
    assert any(
        "Overdue" in c.text() and "Read" in c.text()
        for c in h.scroller.widget().findChildren(QLabel)
    )


def test_continue_saved_work(qtbot, tmp_path):
    from rabu.features.learning.study import chapter_plan
    from rabu.plans.cache import PlanCache

    cache = PlanCache(tmp_path / ".data/plans")
    plan = chapter_plan("Modules", "".join(f"<h2>Section {i}</h2>" for i in range(8)))
    cache.save("module", plan, progress=4)
    w, h = open_home(qtbot)
    control(h, "Continue offline").click()
    assert w._offline and w._run.current.position == 5
    assert w._thread is None and w._controls.isVisible()


def test_missing_plan_recovery(qtbot, monkeypatch):
    w, h = open_home(qtbot)
    monkeypatch.setattr(w._factory, "plans", lambda: [("gone", "1/10 synthetic")])
    h.home()
    control(h, "Continue offline").click()
    assert "unavailable" in w._status.text() and w._thread is None


@pytest.mark.parametrize("demo,dark", [(True, False), (False, True)])
def test_narrow_layout(qtbot, demo, dark):
    _, h = open_home(qtbot, demo)
    h.user = "W" * 28
    h._retheme(Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
    h.resize(340, 440)
    for show in (h.setup, h.settings, h.home, lambda: h.home(True), lambda: h.group("Study")):
        show()
        qtbot.wait(15)
        assert not h.grab().isNull()
        assert h.scroller.horizontalScrollBar().maximum() == 0


def test_exam_ui(qtbot, monkeypatch):
    w, h = open_home(qtbot)
    control(h, "Settings").click()
    control(h, "Exam Companion").click()
    page = h.scroller.widget()
    checks = {c.text(): c for c in page.findChildren(QCheckBox)}
    assert checks["Show countdown"].isChecked() and not checks["Exam reminders"].isChecked()
    control(h, "Save exam").click()
    assert w._floating._store().exam() is None
    page.findChild(QLineEdit).setText("GATE")
    page.findChild(QDateEdit).setDate(QDate.currentDate().addDays(10))
    checks["Exam reminders"].click()
    control(h, "Save exam").click()
    store = w._floating._store()
    assert len(store.pending()) == 3
    assert "10 days left" in control(h, "GATE").accessibleDescription()
    control(h, "Exam options").menu().actions()[0].trigger()
    assert not store.exam().countdown and len(store.pending()) == 3
    control(h, "All tools  →").click()
    control(h, "Exam options").menu().actions()[1].trigger()
    assert not store.pending()
    control(h, "Settings").click()
    control(h, "Exam Companion").click()
    checks = h.scroller.widget().findChildren(QCheckBox)
    checks[0].click()
    checks[1].click()
    control(h, "Save exam").click()
    assert "Estimated date" in control(h, "GATE").accessibleDescription()
    control(h, "GATE").click()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    control(h, "Remove exam").click()
    assert store.exam() is not None
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    control(h, "Remove exam").click()
    assert store.exam() is None


def test_demo_isolated_from_exam(qtbot, tmp_path):
    w, h = open_home(qtbot, True)
    h.edit_exam()
    h.home(True)
    assert w._floating.reminders is None
    assert not (tmp_path / ".data/reminders.sqlite3").exists()
    assert all(
        "exam" not in b.text().lower() for b in h.scroller.widget().findChildren(QPushButton)
    )


def test_first_click_goes_directly_to_tools(qtbot):
    w, h = open_home(qtbot)
    assert "Click me" in w._floating.bubble.text()
    assert h.scroller.widget().findChild(QLineEdit) is None
    assert control(h, "Learn").isVisible() and control(h, "Study").isVisible()
    assert not w._floating.prefs.contains("home/cards")
    control(h, "Customize").click()
    h.scroller.widget().findChild(QLineEdit).setText("Discard")
    control(h, "‹  Home").click()
    assert not h.user and not w._floating.prefs.contains("home/cards")
    assert w._thread is None and w._service is None


def test_tutor_home_button_opens_offline_tools(qtbot):
    w = RabuWindow(demo_mode=True)
    qtbot.addWidget(w)
    w.show()
    w._home_button.click()
    h = w._home
    assert h.isVisible() and control(h, "Study").isVisible()
    control(h, "Study").click()
    qtbot.waitUntil(control(h, "Start 25-minute focus").isVisible)
    assert w._service is None and w._thread is None
