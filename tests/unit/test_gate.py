from datetime import date, timedelta

from PySide6.QtCore import QPoint, Qt

from rabu.desktop.panels import GateDialog
from rabu.desktop.window import RabuWindow
from rabu.plans.gate import Notebook


def test_memory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    today = date(2026, 12, 13)
    db = Notebook()
    db.schedule("Networks", 45, today)
    db.review("Networks", today)
    db.complete_focus("Networks", 45)
    card = db.next_card("Algorithms")
    assert not db.answer(card, (card.correct + 1) % 3, today)
    db.db.close()
    db = Notebook()
    assert db.settings() == ("Networks", 45)
    assert ("Networks", (today + timedelta(days=1)).isoformat(), 1, 45) in db.plan()
    assert db.next_card("Algorithms") == card
    assert db.next_card("Algorithms", card) != card
    assert db.answer(card, card.correct, today)
    assert db.scores() == [("Algorithms", 2, 1, 0)]
    assert Notebook(True).plan() == []
    db.db.close()


def test_planner_and_focus(qtbot):
    w = RabuWindow(demo_mode=True)
    qtbot.addWidget(w)
    pet = w._floating
    dialog = GateDialog(w, w._factory, pet)
    qtbot.addWidget(dialog)
    dialog.topic.setCurrentText("My review topic")
    dialog.duration.setCurrentIndex(0)
    dialog.save.click()
    dialog.review.click()
    dialog.focus.click()
    assert pet.study.interval() == 900000
    pet._break_due()
    assert dialog.book.plan()[0][2:] == (1, 15)
    dialog.start_focus()
    dialog.start_focus()
    assert not pet.study.isActive()
    assert dialog.book.plan()[0][-1] == 15
    dialog.options[(dialog.card.correct + 1) % 3].click()
    assert dialog.book.scores()[0][3] == 1
    dialog.answer(0)
    assert dialog.book.scores()[0][1] == 1
    dialog.advance.click()
    assert not dialog.advance.isEnabled()


def test_reactions(qtbot):
    w = RabuWindow(demo_mode=True, floating=True)
    qtbot.addWidget(w)
    w.show()
    pet = w._floating
    tile = pet.sprite
    assert tile.sheet.sizeInBytes() <= 2300000
    qtbot.waitUntil(tile._breath.isActive)
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication

    pos = pet.sprite.geometry().center() + QPoint(44, 0)
    assert pet.hasMouseTracking()
    QApplication.sendEvent(
        pet,
        QMouseEvent(
            QEvent.Type.MouseMove,
            pos.toPointF(),
            pet.mapToGlobal(pos).toPointF(),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        ),
    )
    qtbot.waitUntil(lambda: tile.look == 81, timeout=1200)
    qtbot.mouseClick(pet, Qt.MouseButton.LeftButton)
    assert w._pet.pose == "play"
    for pose in ("curious", "stretch", "yawn"):
        w._pet.set_state(pose)
        assert w._pet._timer.isActive()
        for _ in range(len(w._pet.sequences[pose]) - 1):
            w._pet._tick()
        assert w._pet.pose == "idle"


def test_revision_intervals_and_priority():
    today = date(2026, 12, 13)
    book = Notebook(True)
    book.schedule("Graphs", 25, today)
    for gap in (1, 3, 7, 14, 14):
        book.review("Graphs", today)
        today += timedelta(days=gap)
        assert book.plan()[0][1] == today.isoformat()
    card = None
    for topic in ("Algorithms", "Databases", "Databases"):
        card = book.next_card(topic, card)
        book.answer(card, (card.correct + 1) % 3, today)
    assert book.scores()[0] == ("Databases", 2, 2, 2)
    assert book.scores()[1] == ("Algorithms", 1, 1, 1)


def test_review_planner_menu_and_demo_isolation(qtbot, monkeypatch, tmp_path):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    monkeypatch.chdir(tmp_path)
    window = RabuWindow(demo_mode=True, floating=True)
    qtbot.addWidget(window)
    window.show()

    def start():
        dialog = QApplication.activeModalWidget()
        if isinstance(dialog, GateDialog):
            dialog.duration.setCurrentIndex(2)
            dialog.focus.click()
        elif dialog:
            dialog.reject()

    QTimer.singleShot(30, start)
    assert "Review planner" in [a.text() for a in window._floating.menu.actions()]
    window._pet_action("Review planner")
    assert window._floating.study.isActive()
    assert window._floating.focus_minutes == 45
    assert window._floating.isVisible()
    window._floating._break_due()
    assert window._factory.notebook.plan()[0][-1] == 45
    assert not (tmp_path / ".data/gate.sqlite").exists()
