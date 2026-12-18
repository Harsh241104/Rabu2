"""Local one-shot reminders in Windows wall-clock time."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from secrets import randbits


def greeting(hour: int) -> str:
    if 5 <= hour < 12:
        return "Good morning!"
    if 12 <= hour < 17:
        return "Good afternoon!"
    if 17 <= hour < 22:
        return "Good evening!"
    return "Still up? Take a break."


@dataclass(frozen=True)
class Exam:
    name: str
    day: date
    approximate: bool = False
    countdown: bool = True
    reminders: bool = False

    def __post_init__(self) -> None:
        if not self.name.strip() or len(self.name) > 48:
            raise ValueError("Use an exam name of 1 to 48 characters.")

    def status(self, today: date) -> str:
        when = self.day.strftime("%d %b %Y")
        if self.approximate:
            return "Estimated date · " + when
        gap = (self.day - today).days
        if gap < 0:
            return "Date passed · " + when
        if gap == 0:
            return "Today · " + when
        return f"{gap} {'day' if gap == 1 else 'days'} left · {when}"

    def schedule(self, now: datetime) -> list[tuple[str, str]]:
        if not self.reminders:
            return []
        when = self.day.strftime("%d %b %Y")
        description = "Estimated exam date" if self.approximate else "Exam date"
        message = f"{self.name} — {description} {when}"
        # Absolute dates stay accurate even when Rabu reopens after the due time.
        due = datetime.combine(self.day, time(9))
        return [
            (moment.isoformat(), message)
            for days in (7, 1, 0)
            if (moment := due - timedelta(days=days)) > now
        ]


class Reminders:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS alerts (due TEXT, message TEXT)")

            if "state" not in {row[1] for row in db.execute("PRAGMA table_info(alerts)")}:
                db.execute("ALTER TABLE alerts ADD COLUMN state TEXT NOT NULL DEFAULT 'pending'")
            if "exam" not in {row[1] for row in db.execute("PRAGMA table_info(alerts)")}:
                db.execute("ALTER TABLE alerts ADD COLUMN exam INTEGER NOT NULL DEFAULT 0")
            db.execute(
                "CREATE TABLE IF NOT EXISTS exam (id INTEGER PRIMARY KEY CHECK(id=1),"
                "name TEXT NOT NULL, day TEXT NOT NULL, approximate INTEGER NOT NULL,"
                "countdown INTEGER NOT NULL, reminders INTEGER NOT NULL)"
            )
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

    @staticmethod
    def _read_exam(db: sqlite3.Connection) -> Exam | None:
        row = db.execute(
            "SELECT name,day,approximate,countdown,reminders FROM exam WHERE id=1"
        ).fetchone()
        if row is None:
            return None
        return Exam(row[0], date.fromisoformat(row[1]), bool(row[2]), bool(row[3]), bool(row[4]))

    def exam(self) -> Exam | None:
        with closing(self.connect()) as db:
            return self._read_exam(db)

    def save_exam(self, exam: Exam | None, now: datetime, *, previous: Exam | None) -> None:
        """Keep the singleton and only its own alerts in sync, even across windows."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if self._read_exam(db) != previous:
                raise ValueError("Exam changed elsewhere. Reopen it and try again.")
            if exam is None:
                db.execute("DELETE FROM alerts WHERE exam=1")
                db.execute("DELETE FROM exam WHERE id=1")
                return
            db.execute(
                "INSERT OR REPLACE INTO exam VALUES(1,?,?,?,?,?)",
                (exam.name, exam.day.isoformat(), exam.approximate, exam.countdown, exam.reminders),
            )
            if previous and (
                previous.name,
                previous.day,
                previous.approximate,
                previous.reminders,
            ) == (exam.name, exam.day, exam.approximate, exam.reminders):
                return
            db.execute("DELETE FROM alerts WHERE exam=1")
            # Never reuse a replaced alert's ID for a callback from a still-open popup.
            db.executemany(
                "INSERT INTO alerts(rowid,due,message,exam) VALUES(?,?,?,1)",
                [(randbits(62) + 1, due, message) for due, message in exam.schedule(now)],
            )

    def pending(self) -> list[tuple[datetime, str]]:
        with closing(self.connect()) as db:
            return [
                (datetime.fromisoformat(due), message)
                for due, message in db.execute(
                    "SELECT due,message FROM alerts WHERE state='pending' ORDER BY due,rowid"
                )
            ]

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
