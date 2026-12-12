"""Session data shared by storage and summary rendering."""

from dataclasses import dataclass

from rabu.domain.enums import GuidanceMode


@dataclass(frozen=True, slots=True)
class SessionEvent:
    event_type: str
    detail: str
    progress: int | None = None


@dataclass(frozen=True, slots=True)
class SessionRecord:
    session_id: str
    started_at: str
    ended_at: str | None
    mode: GuidanceMode
    title: str
    source: str
