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
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS alerts (due TEXT, message TEXT)")

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=0.1)

    def add(self, message: str, clock: str, now: datetime) -> datetime:
        due = datetime.combine(now.date(), datetime.strptime(clock, "%H:%M").time())
        if due <= now:
            due += timedelta(days=1)
        if not message.strip():
            raise ValueError("Empty reminder")
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO alerts VALUES (?, ?)", (due.isoformat(), message.strip()))
        return due

    def poll(self, now: datetime) -> tuple[list[str], bool]:
        with closing(self.connect()) as db, db:
            rows = db.execute("SELECT rowid, due, message FROM alerts ORDER BY due").fetchall()
            ready = [(key, msg) for key, due, msg in rows if due <= now.isoformat()]
            if ready:
                db.execute("BEGIN IMMEDIATE")
                messages = [
                    msg
                    for key, msg in ready
                    if db.execute("DELETE FROM alerts WHERE rowid=?", (key,)).rowcount
                ]
            else:
                messages = []
            soon = any(
                now.isoformat() < due <= (now + timedelta(minutes=15)).isoformat()
                for _, due, _ in rows
            )
            return messages, soon
