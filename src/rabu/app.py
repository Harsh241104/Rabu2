"""Application composition root for the connected Analyze workflow."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rabu.desktop.capture import ScreenCapture
from rabu.desktop.overlay import InMemoryOverlay
from rabu.domain.models import AnalysisRequest, AnalysisResponse
from rabu.guidance.bug_mode import BugGuidanceSession
from rabu.guidance.engine import GuidanceEngine
from rabu.guidance.workflow_mode import WorkflowGuidanceSession
from rabu.plans.cache import PlanCache
from rabu.privacy.consent import AnalyzeConsent, ConsentManager
from rabu.privacy.redaction import redact_bytes
from rabu.providers.base import AnalysisProvider
from rabu.storage.repository import SessionEvent, SessionRecord, SessionRepository
from rabu.summary.renderer import render_summary


@dataclass(frozen=True, slots=True)
class AnalysisRun:
    response: AnalysisResponse
    session: BugGuidanceSession | WorkflowGuidanceSession


class AnalysisService:
    def __init__(
        self,
        provider: AnalysisProvider,
        consent: ConsentManager | None = None,
        cache: PlanCache | None = None,
        sessions: SessionRepository | None = None,
    ) -> None:
        self.provider = provider
        self.consent = consent or ConsentManager()
        self.cache = cache
        self.sessions = sessions

    def analyze(
        self,
        screenshot_path: Path,
        consent: AnalyzeConsent,
        plan_id: str | None = None,
        uia_metadata: tuple[Mapping[str, Any], ...] = (),
    ) -> AnalysisResponse:
        self.consent.consume(consent)
        try:
            request = AnalysisRequest(
                screenshot=redact_bytes(screenshot_path.read_bytes()),
                uia_metadata=uia_metadata,
            )
            response = self.provider.analyze(request)
            response.validate()
            if self.cache is not None and plan_id is not None:
                self.cache.save(plan_id, response)
            return response
        finally:
            screenshot_path.unlink(missing_ok=True)


class DemoApplication:
    """Wire capture, analysis, guidance, and highlight state for the demo."""

    def __init__(
        self,
        capture: ScreenCapture,
        provider: AnalysisProvider,
        overlay: InMemoryOverlay | None = None,
        consent: ConsentManager | None = None,
        cache: PlanCache | None = None,
        uia_snapshot: Callable[[], tuple[Mapping[str, Any], ...]] | None = None,
        sessions: SessionRepository | None = None,
    ) -> None:
        self.capture = capture
        self.overlay = overlay or InMemoryOverlay()
        self.analysis = AnalysisService(provider, consent, cache, sessions)
        self.uia_snapshot = uia_snapshot
        self.guidance = GuidanceEngine()
        self.run: AnalysisRun | None = None

    def analyze(self, plan_id: str | None = None) -> AnalysisRun:
        receipt = self.analysis.consent.approve_analyze()
        path = self.capture.capture()
        try:
            metadata = self.uia_snapshot() if self.uia_snapshot is not None else ()
        except Exception:  # noqa: BLE001 - optional UIA must not bypass screenshot cleanup.
            metadata = ()
        response = self.analysis.analyze(path, receipt, plan_id, metadata)
        session = self.guidance.start(response)
        self.run = AnalysisRun(response, session)
        if self.analysis.sessions is not None:
            self._session_id = self.analysis.sessions.start(response.mode, response.title, "analysis")
            self._record_current("analysis")
        self._show_current()
        return self.run

    def end_session(self) -> str:
        if self.run is None:
            raise RuntimeError("Analyze must run before ending a session")
        if self.analysis.sessions is None or getattr(self, "_session_id", None) is None:
            return render_summary(
                SessionRecord(
                    session_id="local",
                    started_at="",
                    ended_at=None,
                    mode=self.run.response.mode,
                    title=self.run.response.title,
                    source="local",
                ),
                (),
            )
        record, events = self.analysis.sessions.finish(self._session_id)
        return render_summary(record, events)

    def next(self) -> object:
        if self.run is None:
            raise RuntimeError("Analyze must run before guidance can advance")
        session = self.run.session
        if isinstance(session, BugGuidanceSession):
            result = session.next_hint()
            self._record_current("hint")
            self._show_current()
            return result
        workflow_result = session.next_step()
        self._record_current("step")
        self._show_current()
        return workflow_result

    def repeat(self) -> object:
        if self.run is None:
            raise RuntimeError("Analyze must run before guidance can repeat")
        result = self.run.session.repeat()
        self._record_current("repeat")
        self._show_current()
        return result

    def reveal(self) -> object:
        if self.run is None or not isinstance(self.run.session, BugGuidanceSession):
            raise RuntimeError("full resolution is only available for an analyzed bug")
        result = self.run.session.reveal_full_resolution()
        self._record_current("hint")
        self._show_current()
        return result

    def _record_current(self, event_type: str) -> None:
        if self.analysis.sessions is None or getattr(self, "_session_id", None) is None or self.run is None:
            return
        session = self.run.session
        if isinstance(session, BugGuidanceSession):
            self.analysis.sessions.record(
                self._session_id,
                SessionEvent(event_type, session.current_hint.title, session.level),
            )
        else:
            self.analysis.sessions.record(
                self._session_id,
                SessionEvent(event_type, session.current_step.title, session.step_number),
            )

    def _show_current(self) -> None:
        if self.run is None:
            return
        session = self.run.session
        if isinstance(session, BugGuidanceSession):
            hint = session.current_hint
            self.overlay.show(self.run.response.highlight_target, hint.text)
        else:
            step = session.current_step
            self.overlay.show(session.highlight_target, step.explanation, session.step_number)
