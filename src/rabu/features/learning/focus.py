"""Timer recovery and atomic focus credit on the review notebook connection."""

import sqlite3
from typing import cast


class FocusLedger:
    db: sqlite3.Connection

    def timer(self) -> tuple[str, str | None, int, int] | None:
        return cast(
            tuple[str, str | None, int, int] | None,
            self.db.execute(
                "SELECT token,topic,minutes,remaining FROM timer WHERE id=1"
            ).fetchone(),
        )

    def begin_timer(self, token: str, topic: str | None, minutes: int) -> None:
        if minutes not in (15, 25, 45, 60):
            raise ValueError("Choose a supported duration")
        with self.db:
            self.db.execute(
                "INSERT INTO timer VALUES(1,?,?,?,?)", (token, topic, minutes, minutes * 60000)
            )

    def checkpoint(self, token: str, remaining: int) -> None:
        with self.db:
            self.db.execute(
                "UPDATE timer SET remaining=min(remaining,?) WHERE token=?",
                (max(1, remaining), token),
            )

    def finish_timer(self, token: str, *, completed: bool) -> bool:
        # Delete and credit in the same transaction. Replayed timeout signals cannot pay twice.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute(
                "SELECT topic,minutes FROM timer WHERE token=?", (token,)
            ).fetchone()
            if not row:
                return False
            if completed and row[0] is not None:
                self.db.execute(
                    "UPDATE revision SET minutes=minutes+? WHERE topic=?", (row[1], row[0])
                )
            self.db.execute("DELETE FROM timer WHERE token=?", (token,))
            return True
