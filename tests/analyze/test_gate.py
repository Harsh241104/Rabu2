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
    dialog.show()
    assert dialog.empty_plan.isVisible() and not dialog.listing.isVisible()
    assert not dialog.review.isEnabled()
    dialog.topic.setCurrentText("My review topic")
    dialog.duration.setCurrentIndex(0)
    dialog.save.click()
    assert dialog.listing.isVisible() and not dialog.empty_plan.isVisible()
    assert dialog.review.isEnabled()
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
    assert w._home.isVisible()
    w._home.reject()
    qtbot.keyClick(pet, Qt.Key.Key_Return)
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
    assert "Review planner" in window._tools
    window._pet_action("Review planner")
    assert window._floating.study.isActive()
    assert window._floating.focus_minutes == 45
    assert window._floating.isVisible()
    window._floating._break_due()
    assert window._factory.notebook.plan()[0][-1] == 45
    assert not (tmp_path / ".data/gate.sqlite").exists()


def test_custom_cards_and_practice_insights(tmp_path, monkeypatch):
    import pytest

    from rabu.plans.gate import CARDS

    monkeypatch.chdir(tmp_path)
    today = date(2026, 12, 13)
    book = Notebook()
    assert len(CARDS) == 24 and len({q.prompt for q in CARDS}) == 24
    book.schedule("Review soon", 25, today)
    assert book.recommended_topic(today) == "Review soon"
    c = book.add_card(
        "Custom", "Which is even?", ("Two", "Three", "Five"), 0, "Two is divisible by two."
    )
    assert "Custom" in book.topics
    assert book.next_card("Custom") == c
    with pytest.raises(ValueError):
        book.add_card("Other", c.prompt.upper(), c.choices, 0, "Reason")
    for choices, index in [
        (("abc", "ABC", "def"), 0),
        (("a", "b", "c"), -1),
        (("a", "b", "c"), True),
    ]:
        with pytest.raises(ValueError):
            book.add_card("Topic", "Test", choices, index, "Reason")
    assert not book.answer(c, 1, today)
    assert book.recommended_topic(today) == "Custom"
    assert "1 to retry" in book.insights(today)[1]
    book.db.close()
    book = Notebook()
    assert book.next_card("Custom") == c
    assert book.answer(c, 0, today)
    assert "1/2 correct" in book.insights(today)[1]
    assert Notebook(True).next_card("Custom") is None
    book.db.close()


def test_focus_pause_resume_and_recovery(tmp_path, monkeypatch, qtbot):
    from rabu.desktop.floating import FloatingPet

    monkeypatch.chdir(tmp_path)
    book = Notebook()
    book.schedule("Topic", 15, date.today())
    first = FloatingPet()
    qtbot.addWidget(first)
    first.bind_focus(lambda: book)
    first.focus_topic = "Topic"
    first.focus_minutes = 15
    assert first.toggle_study()
    assert first.study.isActive()
    first.study.start(43210)
    first.pause_focus()
    assert first.has_focus() and not first.study.isActive()
    remaining = book.timer()[-1]
    assert 0 < remaining <= 43210
    assert book.plan()[0][-1] == 0
    second = FloatingPet()
    qtbot.addWidget(second)
    second.bind_focus(lambda: book)
    assert not second.toggle_study()
    first.suspend_focus()
    second.bind_focus(lambda: book)
    assert second.has_focus() and not second.study.isActive()
    assert second.focus_topic == "Topic"
    second.pause_focus()
    assert second.study.interval() == remaining
    token = book.timer()[0]
    second._break_due()
    assert not book.finish_timer(token, completed=True)
    assert book.plan()[0][-1] == 15
    assert book.timer() is None
    second.suspend_focus()
    book.db.close()


def test_quiet_gesture_recovery(qtbot):
    from rabu.desktop.floating import FloatingPet

    pet = FloatingPet(True)
    qtbot.addWidget(pet)
    pet.show()
    pet.sprite.set_state("idle")
    pet.toggle_study()
    pet.pause_focus()
    assert pet.sprite.pose == "stretch"
    pet.pause_focus()
    assert pet.sprite.pose == "glance"
    pet._quiet(True)
    assert not pet.sprite._timer.isActive() and not pet.rest.isActive()
    pet._break_due()
    assert not pet.sprite._timer.isActive()
    pet._quiet(False)
    assert pet.rest.isActive() and pet.adjust_bag.isActive()
