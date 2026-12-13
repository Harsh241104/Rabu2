"""Contracts owned by the application, implemented by outer adapters."""

from pathlib import Path
from typing import Protocol

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest, AnalysisResponse, HighlightTarget
from rabu.domain.sessions import SessionEvent, SessionRecord


class ScreenCapture(Protocol):
    def capture(self) -> bytes | Path:
        """Return in-memory live bytes or an owned disposable file."""
        ...


class AnalysisProvider(Protocol):
    @property
    def requires_cloud_mask(self) -> bool:
        """True if any destination, including a fallback, may be remote."""
        ...

    def analyze(self, request: AnalysisRequest) -> AnalysisResponse: ...


class Overlay(Protocol):
    def show(
        self, target: HighlightTarget | None, instruction: str, step_number: int | None = None
    ) -> None: ...


class PlanStore(Protocol):
    def save(self, plan_id: str, response: AnalysisResponse, progress: int = 0) -> Path: ...


class SessionStore(Protocol):
    def start(self, mode: GuidanceMode, title: str, source: str) -> str: ...
    def record(self, session_id: str, event: SessionEvent) -> None: ...
    def finish(self, session_id: str) -> tuple[SessionRecord, tuple[SessionEvent, ...]]: ...
