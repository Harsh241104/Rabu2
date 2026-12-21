"""Exam countdown and local reminder dates."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta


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
