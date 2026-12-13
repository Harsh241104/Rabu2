"""Offline revision notebook. Only deliberate practice actions are stored."""

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Card:
    topic: str
    prompt: str
    choices: tuple[str, str, str]
    correct: int
    reason: str


CARDS = (
    Card(
        "Algorithms",
        "A sorted array has 1,024 values. After five exact halvings, how many candidates remain?",
        ("16", "32", "64"),
        1,
        "Divide 1,024 by 2 to the power of five.",
    ),
    Card(
        "Algorithms",
        "Which traversal finds minimum edge counts from a source in an unweighted graph?",
        ("BFS", "DFS", "Inorder"),
        0,
        "A queue explores vertices one distance layer at a time.",
    ),
    Card(
        "Algorithms",
        "What is the tight worst-case bound for standard merge sort?",
        ("Theta(n)", "Theta(n squared)", "Theta(n log n)"),
        2,
        "Each level merges n items across logarithmically many levels.",
    ),
    Card(
        "Operating systems",
        "A page holds 4 KiB. How many address bits specify a byte within it?",
        ("10", "12", "16"),
        1,
        "4,096 byte locations need twelve bits.",
    ),
    Card(
        "Operating systems",
        "Three empty FIFO frames receive 1, 2, 3, 1, 4. Which page leaves first?",
        ("1", "2", "3"),
        0,
        "The hit on 1 does not change FIFO insertion order.",
    ),
    Card(
        "Operating systems",
        "All processes request locks in the same strict order. Which deadlock condition is prevented?",
        ("Hold and wait", "Mutual exclusion", "Circular wait"),
        2,
        "A cycle would require a lock earlier than itself in the order.",
    ),
    Card(
        "Databases",
        "A table has values 2, NULL, 2 in column x. What is COUNT(x)?",
        ("1", "2", "3"),
        1,
        "COUNT(x) skips NULL and counts duplicates.",
    ),
    Card(
        "Databases",
        "R(A,B,C) has only A -> B and B -> C. Which is a candidate key?",
        ("A", "B", "AB"),
        0,
        "A determines B and then C. AB is not minimal.",
    ),
    Card(
        "Databases",
        "How many rows does the cross join of tables with 3 and 4 rows return?",
        ("4", "7", "12"),
        2,
        "Each left row pairs with all four right rows.",
    ),
    Card(
        "General aptitude",
        "A price rises 20% and then falls 20%. What is the net change?",
        ("No change", "4% decrease", "4% increase"),
        1,
        "Start at 100. The new price is 120 times 0.8.",
    ),
    Card(
        "General aptitude",
        "A and B finish a task alone in 6 and 3 hours respectively. Together at constant rates?",
        ("2 hours", "3 hours", "4.5 hours"),
        0,
        "Add their hourly rates. They finish half the work per hour.",
    ),
    Card(
        "General aptitude",
        "The average of five scores is 18. Removing one gives an average of 16. Which score left?",
        ("20", "24", "26"),
        2,
        "Subtract the remaining total of 64 from the original 90.",
    ),
)


class Notebook:
    def __init__(self, demo: bool = False):
        if not demo:
            Path(".data").mkdir(exist_ok=True)
        self.db = sqlite3.connect(":memory:" if demo else ".data/gate.sqlite")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS revision(topic TEXT PRIMARY KEY,due TEXT, reviews INTEGER DEFAULT 0, minutes INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS practice(prompt TEXT PRIMARY KEY,topic TEXT, attempts INTEGER, errors INTEGER, missed INTEGER);
        CREATE TABLE IF NOT EXISTS preference(id INTEGER PRIMARY KEY,topic TEXT,duration INTEGER);
        """)

    def settings(self) -> tuple[str, int]:
        return self.db.execute("SELECT topic,duration FROM preference WHERE id=1").fetchone() or (
            CARDS[0].topic,
            25,
        )

    def schedule(self, topic: str, duration: int, due: date) -> None:
        if not topic.strip() or len(topic) > 64 or duration not in (15, 25, 45, 60):
            raise ValueError("Invalid session")
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO preference VALUES(1,?,?)", (topic, duration))
            self.db.execute(
                "INSERT INTO revision(topic,due) VALUES(?,?) ON CONFLICT(topic) DO UPDATE SET due=excluded.due",
                (topic, due.isoformat()),
            )

    def complete_focus(self, topic: str, minutes: int) -> None:
        with self.db:
            self.db.execute("UPDATE revision SET minutes=minutes+? WHERE topic=?", (minutes, topic))

    def review(self, topic: str, today: date) -> None:
        count = self.db.execute("SELECT reviews FROM revision WHERE topic=?", (topic,)).fetchone()[
            0
        ]
        due = today + timedelta(days=(1, 3, 7, 14)[min(count, 3)])
        with self.db:
            self.db.execute(
                "UPDATE revision SET reviews=reviews+1,due=? WHERE topic=?",
                (due.isoformat(), topic),
            )

    def plan(self):
        return self.db.execute(
            "SELECT topic,due,reviews,minutes FROM revision ORDER BY due,topic"
        ).fetchall()

    def next_card(self, topic: str, previous: Card | None = None) -> Card | None:
        stats = {
            q: (missed, attempts)
            for q, missed, attempts in self.db.execute(
                "SELECT prompt,missed,attempts FROM practice WHERE topic=?", (topic,)
            )
        }

        def priority(c):
            missed, attempts = stats.get(c.prompt, (0, 0))
            return (c == previous, -missed, attempts)

        return min((c for c in CARDS if c.topic == topic), key=priority, default=None)

    def answer(self, card: Card, index: int, today: date) -> bool:
        missed = int(index != card.correct)
        with self.db:
            self.db.execute(
                """INSERT INTO practice VALUES(?,?,1,?,?) ON CONFLICT(prompt)
            DO UPDATE SET attempts=attempts+1,errors=errors+excluded.errors,missed=excluded.missed""",
                (card.prompt, card.topic, missed, missed),
            )
            if missed:
                self.db.execute(
                    """INSERT INTO revision(topic,due) VALUES(?,?)
                ON CONFLICT(topic) DO UPDATE SET due=min(due,excluded.due)""",
                    (card.topic, today.isoformat()),
                )
        return not missed

    def scores(self):
        return self.db.execute("""SELECT topic,sum(attempts),sum(errors),sum(missed)
         FROM practice GROUP BY topic ORDER BY sum(missed) DESC, 1.0*sum(errors)/sum(attempts) DESC,topic""").fetchall()

    @property
    def topics(self):
        return list(dict.fromkeys([c.topic for c in CARDS] + [r[0] for r in self.plan()]))
