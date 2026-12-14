"""Offline revision notebook. Only deliberate practice actions are stored."""

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import cast


@dataclass(frozen=True)
class Card:
    topic: str
    prompt: str
    choices: tuple[str, str, str]
    correct: int
    reason: str

    def __post_init__(self) -> None:
        fields = (self.topic, self.prompt, *self.choices, self.reason)
        if len(self.choices) != 3 or any(
            not isinstance(value, str)
            or not value.strip()
            or len(value) > limit
            or not value.isprintable()
            for value, limit in zip(fields, (64, 220, 64, 64, 64, 180), strict=True)
        ):
            raise ValueError("Use nonempty, single-line fields within the character limits.")
        if len({choice.strip().casefold() for choice in self.choices}) != 3:
            raise ValueError("Provide three different answers.")
        if type(self.correct) is not int or self.correct not in (0, 1, 2):
            raise ValueError("Choose one correct answer.")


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
    Card(
        "Python",
        "Which operation creates a shallow copy of a list named items?",
        ("copy = items", "copy = items[:]", "copy = None"),
        1,
        "Slicing makes a new outer list. Nested objects remain shared.",
    ),
    Card(
        "Python",
        "Which exception does an absent key raise when you use a normal dictionary's square brackets?",
        ("KeyError", "IndexError", "NameError"),
        0,
        "A mapping lookup fails with KeyError when that key is missing.",
    ),
    Card(
        "Python",
        "How many values does range(2, 9, 3) produce?",
        ("2", "4", "3"),
        2,
        "The sequence contains 2, 5 and 8. The stop value is excluded.",
    ),
    Card(
        "Debugging",
        "Which experiment best isolates a change that might fix a repeatable error?",
        (
            "Rewrite everything",
            "Change one input or condition at a time",
            "Ignore the failing input",
        ),
        1,
        "Holding other variables fixed helps identify which change affects the result.",
    ),
    Card(
        "Debugging",
        "Which test will catch a recurrence after a fix?",
        (
            "A regression test for the original failure",
            "A screenshot of the editor",
            "A copy of the commit message",
        ),
        0,
        "Exercise the original failing case and assert the intended result.",
    ),
    Card(
        "Debugging",
        "What is the last valid index of a nonempty zero-based array of length n?",
        ("n", "n + 1", "n - 1"),
        2,
        "Counting starts at zero, so the final position is one less than the length.",
    ),
    Card(
        "Version control",
        "Which command lists changed files and their staging state?",
        ("git status", "git branch", "git tag"),
        0,
        "Status reports staged, unstaged and untracked paths.",
    ),
    Card(
        "Version control",
        "Which command shows staged changes relative to the last commit?",
        ("git log", "git diff --cached", "git remote"),
        1,
        "The cached comparison shows the index against the current commit.",
    ),
    Card(
        "Version control",
        "Which file records shared ignore patterns for untracked paths?",
        ("README.md", "LICENSE", ".gitignore"),
        2,
        "Git reads repository ignore patterns from .gitignore.",
    ),
    Card(
        "Working with data",
        "Which statistic is least sensitive to one extremely large outlier?",
        ("Mean", "Median", "Maximum"),
        1,
        "The median depends on ordered positions rather than the magnitude of extreme values.",
    ),
    Card(
        "Working with data",
        "Which chart usually shows a time trend most directly?",
        ("Line chart", "Pie chart", "Word cloud"),
        0,
        "Connected points along a time axis make changes easier to follow.",
    ),
    Card(
        "Working with data",
        "Four observations are 2, 4, 6 and 8. What is the median?",
        ("4", "6", "5"),
        2,
        "For an even number of values, average the two middle values.",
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
        CREATE TABLE IF NOT EXISTS cards(prompt TEXT PRIMARY KEY,topic TEXT,choice_a TEXT,choice_b TEXT,choice_c TEXT,correct INTEGER,reason TEXT);
        CREATE TABLE IF NOT EXISTS timer(id INTEGER PRIMARY KEY CHECK(id=1),token TEXT UNIQUE,topic TEXT,minutes INTEGER,remaining INTEGER);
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

    def plan(self) -> list[tuple[str, str, int, int]]:
        return self.db.execute(
            "SELECT topic,due,reviews,minutes FROM revision ORDER BY due,topic"
        ).fetchall()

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

    def cards(self, topic: str | None = None) -> list[Card]:
        cards = [card for card in CARDS if topic is None or card.topic == topic]
        sql = "SELECT topic,prompt,choice_a,choice_b,choice_c,correct,reason FROM cards"
        rows = self.db.execute(
            sql + " WHERE topic=?" if topic is not None else sql,
            (topic,) if topic is not None else (),
        )
        for name, prompt, a, b, c, index, reason in rows:
            try:
                cards.append(Card(name, prompt, (a, b, c), index, reason))
            except ValueError:
                continue
        return cards

    def add_card(
        self, topic: str, prompt: str, choices: tuple[str, str, str], correct: int, reason: str
    ) -> Card:
        if len(choices) != 3:
            raise ValueError("Provide exactly three choices.")
        card = Card(
            topic.strip(),
            prompt.strip(),
            (choices[0].strip(), choices[1].strip(), choices[2].strip()),
            correct,
            reason.strip(),
        )
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if any(
                existing.prompt.casefold() == card.prompt.casefold() for existing in self.cards()
            ):
                raise ValueError("That question already exists.")
            self.db.execute(
                "INSERT INTO cards VALUES(?,?,?,?,?,?,?)",
                (card.prompt, card.topic, *card.choices, card.correct, card.reason),
            )
        return card

    def recommended_topic(self, today: date) -> str:
        scores = self.scores()
        if scores and scores[0][3]:
            return scores[0][0]
        for topic, due, _, _ in self.plan():
            if due <= today.isoformat():
                return topic
        if scores and scores[0][2]:
            return scores[0][0]
        return self.settings()[0]

    def insights(self, today: date) -> tuple[str, ...]:
        rows = self.plan()
        scores = self.scores()
        total = sum(row[1] for row in scores)
        errors = sum(row[2] for row in scores)
        missed = sum(row[3] for row in scores)
        due = sum(row[1] <= today.isoformat() for row in rows)
        topic = self.recommended_topic(today)
        action = "Retry" if missed else "Review" if due else "Practice"
        return (
            f"{sum(r[3] for r in rows)} focus min | {sum(r[2] for r in rows)} reviews | {due} due",
            f"{total - errors}/{total} correct | {missed} to retry"
            if total
            else "Practice a question to see your score.",
            f"{action} next: {topic}",
        )

    def next_card(self, topic: str, previous: Card | None = None) -> Card | None:
        stats = {
            q: (missed, attempts)
            for q, missed, attempts in self.db.execute(
                "SELECT prompt,missed,attempts FROM practice WHERE topic=?", (topic,)
            )
        }

        def priority(c: Card) -> tuple[bool, int, int]:
            missed, attempts = stats.get(c.prompt, (0, 0))
            return (c == previous, -missed, attempts)

        return min(self.cards(topic), key=priority, default=None)

    def answer(self, card: Card, index: int, today: date) -> bool:
        if type(index) is not int or index not in (0, 1, 2):
            raise ValueError("Choose one answer")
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

    def scores(self) -> list[tuple[str, int, int, int]]:
        return self.db.execute("""SELECT topic,sum(attempts),sum(errors),sum(missed)
         FROM practice GROUP BY topic ORDER BY sum(missed) DESC, 1.0*sum(errors)/sum(attempts) DESC,topic""").fetchall()

    @property
    def topics(self) -> list[str]:
        return list(dict.fromkeys([c.topic for c in self.cards()] + [r[0] for r in self.plan()]))
