"""Local one-shot reminders in Windows wall-clock time."""

import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path


def greeting(hour: int) -> str:
    if 5 <= hour < 12:
        return "Good morning!"
    if 12 <= hour < 17:
        return "Good afternoon!"
    if 17 <= hour < 22:
        return "Good evening!"
    return "Still up? Take a break."


class Reminders:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS alerts (due TEXT, message TEXT)")

            if "state" not in {row[1] for row in db.execute("PRAGMA table_info(alerts)")}:
                db.execute("ALTER TABLE alerts ADD COLUMN state TEXT NOT NULL DEFAULT 'pending'")
        self._recover = True

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=0.1)

    def add(self, message: str, clock: str, now: datetime) -> datetime:
        due = datetime.combine(now.date(), datetime.strptime(clock, "%H:%M").time())
        if due <= now:
            due += timedelta(days=1)
        if not message.strip():
            raise ValueError("Empty reminder")
        with closing(self.connect()) as db, db:
            db.execute(
                "INSERT INTO alerts (due,message) VALUES (?, ?)", (due.isoformat(), message.strip())
            )
        return due

    def poll(self, now: datetime) -> tuple[list[tuple[int, str]], bool]:
        # Only the elected presenter polls. Opening a writer in a second instance
        # must never requeue the first instance's visible alerts.
        if self._recover:
            with closing(self.connect()) as db, db:
                db.execute("UPDATE alerts SET state='pending' WHERE state='delivered'")
            self._recover = False
        with closing(self.connect()) as db:
            rows = db.execute(
                "SELECT rowid,due,message FROM alerts WHERE state='pending' AND due<=? ORDER BY due,rowid",
                ((now + timedelta(minutes=15)).isoformat(),),
            ).fetchall()
        ready = [(key, msg) for key, due, msg in rows if due <= now.isoformat()]
        return ready, len(ready) < len(rows)

    def delivered(self, keys: tuple[int, ...]) -> None:
        with closing(self.connect()) as db, db:
            db.executemany(
                "UPDATE alerts SET state='delivered' WHERE rowid=?", [(k,) for k in keys]
            )

    def acknowledge(self, keys: tuple[int, ...]) -> None:
        with closing(self.connect()) as db, db:
            db.executemany(
                "DELETE FROM alerts WHERE state='delivered' AND rowid=?", [(k,) for k in keys]
            )
