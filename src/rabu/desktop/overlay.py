"""Highlight overlay boundary independent of the Windows UI toolkit."""

from __future__ import annotations

from dataclasses import dataclass

from rabu.domain.models import HighlightTarget


@dataclass(frozen=True, slots=True)
class HighlightState:
    target: HighlightTarget
    instruction: str


class InMemoryOverlay:
    """Test/demo overlay state consumed later by a PySide6 renderer."""

    def __init__(self) -> None:
        self.current: HighlightState | None = None

    def show(self, target: HighlightTarget | None, instruction: str) -> None:
        self.current = HighlightState(target, instruction) if target else None

    def clear(self) -> None:
        self.current = None
