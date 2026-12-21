from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from rabu.features.learning.exam import Exam
from rabu.features.reminders.store import Reminders


def test_exam_calendar_and_defaults():
    now = datetime(2026, 12, 24, 8)
    exam = Exam("GATE", now.date())
    assert exam.status(now.date()).startswith("Today")
    assert exam.status(now.date() + timedelta(days=1)).startswith("Date passed")
    assert exam.status(now.date() - timedelta(days=1)).startswith("1 day left")
    assert exam.schedule(now) == []
    approximate = replace(exam, approximate=True, reminders=True)
    assert approximate.status(now.date()).startswith("Estimated date")
    assert "Estimated exam date" in approximate.schedule(now)[0][1]
    assert not approximate.schedule(now + timedelta(hours=2))
    with pytest.raises(ValueError):
        Exam(" ", now.date())


def test_exam_restart_reschedule_disable_and_isolation(tmp_path):
    store = Reminders(tmp_path / "alerts.db")
    now = datetime(2026, 12, 24, 10)
    tomorrow = now + timedelta(days=1)
    exam = Exam("GATE", now.date() + timedelta(days=10), reminders=True)
    personal = store.add("GATE", "11:00", now)
    store.save_exam(exam, now, previous=None)
    reopened = Reminders(store.path)
    assert reopened.exam() == exam
    assert [due for due, _ in reopened.pending()] == [
        personal,
        *(now.replace(hour=9) + timedelta(days=d) for d in (3, 9, 10)),
    ]
    changed = replace(exam, day=tomorrow.date())
    reopened.save_exam(changed, now, previous=exam)
    with pytest.raises(ValueError, match="elsewhere"):
        store.save_exam(None, now, previous=exam)
    assert len(store.pending()) == 2
    hidden = replace(changed, countdown=False)
    store.save_exam(hidden, tomorrow, previous=changed)
    assert len(store.poll(tomorrow)[0]) == 2
    disabled = replace(hidden, reminders=False)
    store.save_exam(disabled, tomorrow, previous=hidden)
    assert store.pending() == [(personal, "GATE")]
    store.save_exam(exam, now, previous=disabled)
    store.save_exam(None, now, previous=exam)
    assert store.exam() is None and store.pending() == [(personal, "GATE")]
