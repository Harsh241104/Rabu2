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
    assert store.poll(due) == ([(1, "Read")], False)
    assert store.poll(due)[0] == [(1, "Read")]
    store.delivered((1,))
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
    pet._check_alerts()
    box.close()
    assert len(pet.findChildren(QMessageBox)) == 1
    assert Reminders(pet._store().path).poll(now)[0] == []


def test_legacy_restart_and_ack(tmp_path):
    import sqlite3

    path = tmp_path / "old.db"
    now = datetime.now()
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE alerts (due TEXT,message TEXT)")
    db.execute("INSERT INTO alerts VALUES (?,?)", (now.isoformat(), "legacy"))
    db.commit()
    db.close()
    store = Reminders(path)
    assert store.poll(now)[0] == [(1, "legacy")]
    store.delivered((1,))
    assert not store.poll(now)[0]
    reopened = Reminders(path)
    assert reopened.poll(now)[0] == [(1, "legacy")]
    reopened.delivered((1,))
    reopened.acknowledge((1,))
    assert not Reminders(path).poll(now)[0]


def test_failed_popup_retries_in_quiet_mode(qtbot, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pet = FloatingPet()
    qtbot.addWidget(pet)
    pet.sprite.quiet = True
    now = datetime.now()
    pet._store().add("quiet", now.strftime("%H:%M"), now - timedelta(hours=1))
    with monkeypatch.context() as patch:
        patch.setattr(QMessageBox, "show", lambda self: None)
        pet._check_alerts()
    assert pet._store().poll(now)[0]
    pet._check_alerts()
    pet._check_alerts()
    boxes = [b for b in pet.findChildren(QMessageBox) if b.isVisible()]
    assert len(boxes) == 1
    boxes[0].accept()


def test_single_presenter_and_writer_isolation(qtbot, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    first, second = FloatingPet(), FloatingPet()
    qtbot.addWidget(first)
    qtbot.addWidget(second)
    now = datetime.now()
    first._store().add("once", now.strftime("%H:%M"), now - timedelta(hours=1))
    first._check_alerts()
    assert first.findChild(QMessageBox).isVisible()
    second._store()
    first._check_alerts()
    second._check_alerts()
    assert len(first.findChildren(QMessageBox)) == 1
    assert not second.findChildren(QMessageBox)
    first.findChild(QMessageBox).accept()
    first.suspend_focus()
    second._check_alerts()
    assert not second.findChildren(QMessageBox)
    second.suspend_focus()


def test_process_interruption_recovers_delivery(qtbot, tmp_path, monkeypatch):
    import os
    import subprocess
    import sys
    from pathlib import Path

    source = Path(__file__).resolve().parents[2] / "src"
    monkeypatch.chdir(tmp_path)
    script = """
import os
from datetime import datetime,timedelta
from PySide6.QtWidgets import QApplication,QMessageBox
from rabu.desktop.floating import FloatingPet
app=QApplication([])
pet=FloatingPet()
now=datetime.now()
pet._store().add("After crash",now.strftime("%H:%M"),now-timedelta(hours=1))
pet._check_alerts()
assert pet.findChild(QMessageBox).isVisible()
os._exit(17)
"""
    proc = subprocess.run(
        [sys.executable, "-c", script],
        env={**os.environ, "PYTHONPATH": str(source), "QT_QPA_PLATFORM": "offscreen"},
        timeout=20,
        check=False,
    )
    assert proc.returncode == 17
    pet = FloatingPet()
    qtbot.addWidget(pet)
    pet._check_alerts()
    box = pet.findChild(QMessageBox)
    assert box.text() == "After crash"
    box.accept()
    pet.suspend_focus()
