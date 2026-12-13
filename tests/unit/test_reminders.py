from datetime import datetime, timedelta

from PySide6.QtWidgets import QMessageBox

from rabu.desktop.floating import FloatingPet
from rabu.reminders import Reminders, greeting


def test_local_schedule(tmp_path):
    path = tmp_path / "alerts.db"
    now = datetime(2026, 12, 31, 23, 44)
    due = Reminders(path).add("Read", "00:00", now)
    assert due == datetime(2027, 1, 1)
    store = Reminders(path)
    assert store.poll(now) == ([], False)
    assert store.poll(now + timedelta(minutes=1)) == ([], True)
    assert store.poll(due) == (["Read"], False)
    assert store.poll(due) == ([], False)
    assert len({greeting(h) for h in (8, 14, 18, 23)}) == 4


def test_alert_ui(qtbot, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    demo = FloatingPet(True)
    qtbot.addWidget(demo)
    assert not demo.alert_timer.isActive()
    assert "Add reminder" not in [a.text() for a in demo.menu.actions()]
    pet = FloatingPet()
    qtbot.addWidget(pet)
    assert "Add reminder" in [a.text() for a in pet.menu.actions()]
    pet.show()
    now = datetime.now()
    pet._store().add("<b>Read</b>", now.strftime("%H:%M"), now - timedelta(hours=1))
    pet._check_alerts()
    assert pet.sprite.pose == "wave"
    box = pet.findChild(QMessageBox)
    assert box.text() == "<b>Read</b>"
    box.close()
