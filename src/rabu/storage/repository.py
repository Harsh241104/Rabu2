"""SQLite repository for privacy-safe local session history."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path

from rabu.domain.enums import GuidanceMode
from rabu.domain.sessions import SessionEvent, SessionRecord
from rabu.privacy.redaction import redact_text
from rabu.storage.database import connect


class SessionRepository:
    """Persist only structured session metadata and guidance events."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def start(self, mode: GuidanceMode, title: str, source: str = "unknown") -> str:
        session_id = uuid.uuid4().hex
        started_at = _now()
        with connect(self.path) as database:
            database.execute(
                "INSERT INTO sessions(session_id, started_at, mode, title, source) VALUES (?, ?, ?, ?, ?)",
                (session_id, started_at, mode.value, _safe_detail(title), source),
            )
            database.commit()
        return session_id

    def record(self, session_id: str, event: SessionEvent) -> None:
        detail = _safe_detail(event.detail)
        with connect(self.path) as database:
            row = database.execute(
                "SELECT COALESCE(MAX(sequence), -1) + 1 FROM session_events WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            sequence = int(row[0])
            database.execute(
                "INSERT INTO session_events(session_id, sequence, event_type, detail, progress) VALUES (?, ?, ?, ?, ?)",
                (session_id, sequence, event.event_type, detail, event.progress),
            )
            database.commit()

    def finish(self, session_id: str) -> tuple[SessionRecord, tuple[SessionEvent, ...]]:
        with connect(self.path) as database:
            database.execute(
                "UPDATE sessions SET ended_at = ? WHERE session_id = ?", (_now(), session_id)
            )
            row = database.execute(
                "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
            ).fetchone()
            if row is None:
                raise KeyError(f"unknown session: {session_id}")
            events = database.execute(
                "SELECT event_type, detail, progress FROM session_events WHERE session_id = ? ORDER BY sequence",
                (session_id,),
            ).fetchall()
        return _record(row), tuple(SessionEvent(item[0], item[1], item[2]) for item in events)

    def recent(self, query: str = "", mode: str = "") -> tuple[SessionRecord, ...]:
        if not self.path.is_file():
            return ()
        with connect(self.path) as database:
            rows = database.execute(
                """SELECT * FROM sessions
                   WHERE instr(lower(title),lower(?)) > 0 AND (? = '' OR mode = ?)
                   ORDER BY started_at DESC, rowid DESC LIMIT 100""",
                (query.strip()[:200], mode, mode),
            ).fetchall()
        return tuple(_record(row) for row in rows)

    def delete_finished(self, session_id: str) -> bool:
        """Delete a single closed session and cascade through its events."""
        if not self.path.is_file():
            return False
        with connect(self.path) as database:
            result = database.execute(
                "DELETE FROM sessions WHERE session_id=? AND ended_at IS NOT NULL", (session_id,)
            )
            return result.rowcount == 1

    def get(self, session_id: str) -> tuple[SessionRecord, tuple[SessionEvent, ...]]:
        with connect(self.path) as database:
            row = database.execute(
                "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
            ).fetchone()
            if row is None:
                raise KeyError(f"unknown session: {session_id}")
            events = database.execute(
                "SELECT event_type, detail, progress FROM session_events WHERE session_id = ? ORDER BY sequence",
                (session_id,),
            ).fetchall()
        return _record(row), tuple(SessionEvent(item[0], item[1], item[2]) for item in events)


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _safe_detail(detail: str) -> str:
    """Store bounded plain text, never arbitrary model markup or binary data."""
    return redact_text(" ".join(str(detail).split())[:2000])


def _record(record: sqlite3.Row) -> SessionRecord:
    row = dict(record)
    return SessionRecord(
        session_id=str(row["session_id"]),
        started_at=str(row["started_at"]),
        ended_at=str(row["ended_at"]) if row["ended_at"] else None,
        mode=GuidanceMode(str(row["mode"])),
        title=str(row["title"]),
        source=str(row["source"]),
    )
