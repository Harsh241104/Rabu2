"""Application composition root for the connected Analyze workflow."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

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
    ) -> None:
        self.provider = provider
        self.consent = consent or ConsentManager()
        self.cache = cache

    def analyze(
        self,
        screenshot_path: Path,
        consent: AnalyzeConsent,
        plan_id: str | None = None,
    ) -> AnalysisResponse:
        self.consent.consume(consent)
        try:
            request = AnalysisRequest(screenshot=redact_bytes(screenshot_path.read_bytes()))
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
    ) -> None:
        self.capture = capture
        self.overlay = overlay or InMemoryOverlay()
        self.analysis = AnalysisService(provider, consent)
        self.guidance = GuidanceEngine()
        self.run: AnalysisRun | None = None

    def analyze(self) -> AnalysisRun:
        receipt = self.analysis.consent.approve_analyze()
        path = self.capture.capture()
        response = self.analysis.analyze(path, receipt)
        session = self.guidance.start(response)
        self.run = AnalysisRun(response, session)
        self._show_current()
        return self.run

    def next(self) -> object:
        if self.run is None:
            raise RuntimeError("Analyze must run before guidance can advance")
        session = self.run.session
        if isinstance(session, BugGuidanceSession):
            result = session.next_hint()
            self._show_current()
            return result
        result = session.next_step()
        self._show_current()
        return result

    def repeat(self) -> object:
        if self.run is None:
            raise RuntimeError("Analyze must run before guidance can repeat")
        result = self.run.session.repeat()
        self._show_current()
        return result

    def reveal(self) -> object:
        if self.run is None or not isinstance(self.run.session, BugGuidanceSession):
            raise RuntimeError("full resolution is only available for an analyzed bug")
        result = self.run.session.reveal_full_resolution()
        self._show_current()
        return result

    def _show_current(self) -> None:
        if self.run is None:
            return
        session = self.run.session
        if isinstance(session, BugGuidanceSession):
            hint = session.current_hint
            self.overlay.show(self.run.response.highlight_target, hint.text)
        else:
            step = session.current_step
            self.overlay.show(self.run.response.highlight_target, step.explanation)
