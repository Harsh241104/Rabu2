"""Four-level Socratic hint ladder for isolated bugs."""

from __future__ import annotations

from dataclasses import dataclass

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisResponse, Hint


@dataclass
class BugGuidanceSession:
    """Track visible hint progress without revealing Level 4 by default."""

    response: AnalysisResponse
    _level: int = 1

    def __post_init__(self) -> None:
        if self.response.mode is not GuidanceMode.BUG:
            raise ValueError("bug guidance requires a bug-mode response")
        if [hint.level for hint in self.response.hints] != [1, 2, 3, 4]:
            raise ValueError("bug guidance requires hint levels 1 through 4")

    @property
    def current_hint(self) -> Hint:
        return self.response.hints[self._level - 1]

    @property
    def level(self) -> int:
        return self._level

    def next_hint(self) -> Hint:
        if self._level >= 3:
            raise PermissionError("Level 4 requires an explicit reveal request")
        self._level += 1
        return self.current_hint

    def reveal_full_resolution(self) -> Hint:
        self._level = 4
        return self.current_hint

    def repeat(self) -> Hint:
        return self.current_hint
