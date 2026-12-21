"""Shared Analyze and guidance workflows for CLI, desktop and demo mode."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from typing import Any

from rabu.application.ports import AnalysisProvider, Overlay, PlanStore, ScreenCapture, SessionStore
from rabu.domain.models import AnalysisRequest, AnalysisResponse, HighlightTarget, Hint, RoadmapStep
from rabu.domain.sessions import SessionEvent, SessionRecord
from rabu.features.history.renderer import render_summary
from rabu.features.learning.guidance.bug_mode import BugGuidanceSession
from rabu.features.learning.guidance.engine import GuidanceEngine
from rabu.features.learning.guidance.workflow_mode import WorkflowGuidanceSession
from rabu.privacy.consent import AnalyzeConsent, ConsentManager
from rabu.privacy.redaction import redact_bytes, redact_text


@dataclass(frozen=True, slots=True)
class GuidanceView:
    item: Hint | RoadmapStep
    target: HighlightTarget | None
    position: int
    can_advance: bool
    can_reveal: bool
    complete: bool
    total_steps: int = 0
    ignored: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class AnalysisRun:
    response: AnalysisResponse
    session: BugGuidanceSession | WorkflowGuidanceSession

    @property
    def current(self) -> GuidanceView:
        session = self.session
        if isinstance(session, BugGuidanceSession):
            return GuidanceView(
                session.current_hint,
                self.response.highlight_target,
                session.level,
                session.level < 3,
                session.level < 4,
                session.level == 4,
            )
        return GuidanceView(
            session.current_step,
            session.highlight_target,
            session.step_number,
            not session.is_complete,
            False,
            session.is_complete,
            session.total_steps,
            session.ignored_features,
        )


def _read_capture(path: Path | bytes) -> bytes:
    if isinstance(path, bytes):
        return path
    try:
        return path.read_bytes()
    finally:
        path.unlink(missing_ok=True)


class AnalysisService:
    def __init__(
        self,
        provider: AnalysisProvider | None,
        consent: ConsentManager | None = None,
        cache: PlanStore | None = None,
        sessions: SessionStore | None = None,
        mask_image: Callable[[bytes], bytes] | None = None,
    ) -> None:
        self.mask_image = mask_image
        self.review_upload: Callable[[bytes], bool] | None = None
        self.provider = provider
        self.consent = consent or ConsentManager()
        self.cache = cache
        self.sessions = sessions
        self._pending: tuple[float, bytes, tuple[Mapping[str, Any], ...], str, bool] | None = None

    def prepare(
        self,
        capture: ScreenCapture,
        snapshot: Callable[[], tuple[Mapping[str, Any], ...]] | None,
        goal: str = "",
        roadmap: bool = False,
    ) -> None:
        """Run capture on the GUI thread after an explicit Analyze action."""
        if self._pending is not None:
            raise RuntimeError("An analysis is already pending")
        receipt = self.consent.approve_analyze()
        self.consent.consume(receipt)
        expires = monotonic() + 15
        data = _read_capture(capture.capture())
        try:
            metadata = snapshot() if snapshot is not None else ()
        except Exception:  # noqa: BLE001 - optional metadata must not block analysis.
            metadata = ()
        self._pending = (expires, data, metadata, redact_text(goal.strip()[:500]), roadmap)

    def finish(self, plan_id: str | None) -> AnalysisResponse:
        """Consume the prepared input once, on the worker thread for the desktop."""
        pending, self._pending = self._pending, None
        if pending is None:
            raise PermissionError("Analyze requires a fresh approved capture")
        expires, data, metadata, goal, roadmap = pending
        del pending
        if monotonic() >= expires:
            raise PermissionError("Capture expired. Choose Analyze again.")
        # Drop the raw capture before waiting for a human decision.
        data, masked = self._prepare_payload(data)
        if masked and self.review_upload is not None and not self.review_upload(data):
            raise PermissionError("Sharing cancelled. No image sent.")
        return self._submit(data, plan_id, metadata, goal, roadmap)

    def analyze(
        self,
        screenshot_path: Path,
        consent: AnalyzeConsent,
        plan_id: str | None = None,
        uia_metadata: tuple[Mapping[str, Any], ...] = (),
    ) -> AnalysisResponse:
        self.consent.consume(consent)
        data, _ = self._prepare_payload(_read_capture(screenshot_path))
        return self._submit(data, plan_id, uia_metadata)

    def _prepare_payload(self, data: bytes) -> tuple[bytes, bool]:
        if self.provider is None:
            raise PermissionError("No provider is available in offline replay")
        if getattr(self.provider, "requires_cloud_mask", True) is False:
            return redact_bytes(data), False
        if self.mask_image is None:
            raise ValueError("Cloud analysis requires a local image masking adapter")
        return redact_bytes(self.mask_image(data)), True

    def _submit(
        self,
        data: bytes,
        plan_id: str | None,
        uia_metadata: tuple[Mapping[str, Any], ...],
        goal: str = "",
        roadmap: bool = False,
    ) -> AnalysisResponse:
        if self.provider is None:
            raise PermissionError("No provider is available in offline replay")
        request = AnalysisRequest(
            screenshot=data,
            goal=goal,
            roadmap=roadmap,
            uia_metadata=uia_metadata,
        )
        response = self.provider.analyze(request)
        response.validate()
        if self.cache is not None and plan_id is not None:
            self.cache.save(plan_id, response)
        return response


class RabuApplication:
    """Coordinate one approved capture and its guidance session."""

    def __init__(
        self,
        capture: ScreenCapture | None,
        provider: AnalysisProvider | None,
        overlay: Overlay | None = None,
        consent: ConsentManager | None = None,
        cache: PlanStore | None = None,
        uia_snapshot: Callable[[], tuple[Mapping[str, Any], ...]] | None = None,
        sessions: SessionStore | None = None,
        mask_image: Callable[[bytes], bytes] | None = None,
    ) -> None:
        self.capture = capture
        self.overlay = overlay
        self.analysis = AnalysisService(provider, consent, cache, sessions, mask_image)
        self.uia_snapshot = uia_snapshot
        self.guidance = GuidanceEngine()
        self.run: AnalysisRun | None = None
        self._plan_id: str | None = None
        self._session_id: str | None = None

    def analyze(self, plan_id: str | None = None) -> AnalysisRun:
        self.prepare_analysis()
        return self.finish_analysis(plan_id)

    def prepare_analysis(self, goal: str = "", *, roadmap: bool = False) -> None:
        if self.capture is None:
            raise PermissionError("A saved plan cannot capture the screen")
        self.analysis.prepare(self.capture, self.uia_snapshot, goal, roadmap)

    def stream_preview(self, notify: Callable[[RoadmapStep], None]) -> None:
        subscribe = getattr(self.analysis.provider, "subscribe_steps", None)
        if subscribe:
            subscribe(lambda step: notify(WorkflowGuidanceSession.preview(step)))

    def cancel_stream(self) -> bool:
        cancel = getattr(self.analysis.provider, "cancel_stream", None)
        return bool(cancel and cancel())

    def finish_analysis(self, plan_id: str | None = None) -> AnalysisRun:
        response = self.analysis.finish(plan_id)
        return self._start(response, plan_id, 0, "analysis")

    def resume(self, response: AnalysisResponse, plan_id: str, progress: int) -> AnalysisRun:
        response.validate()
        return self._start(response, plan_id, progress, "offline")

    def _start(
        self, response: AnalysisResponse, plan_id: str | None, progress: int, source: str
    ) -> AnalysisRun:
        session = self.guidance.start(response, progress)
        self.run = AnalysisRun(response, session)
        self._plan_id = plan_id
        if self.analysis.sessions is not None:
            self._session_id = self.analysis.sessions.start(response.mode, response.title, source)
            self._record_current("analysis")
        self._show_current()
        return self.run

    def end_session(self) -> str:
        if self.run is None:
            raise RuntimeError("Analyze must run before ending a session")
        if self.analysis.sessions is None or self._session_id is None:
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

    def confirm_step(self) -> None:
        if self.run is None or not isinstance(self.run.current.item, RoadmapStep):
            raise RuntimeError("Only workflow steps can be confirmed")
        self._record_current("confirmed")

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
        if self.run is None:
            return
        view = self.run.current
        if self.analysis.cache is not None and self._plan_id and event_type in {"hint", "step"}:
            self.analysis.cache.save(self._plan_id, self.run.response, view.position - 1)
        if self.analysis.sessions is not None and self._session_id is not None:
            self.analysis.sessions.record(
                self._session_id, SessionEvent(event_type, view.item.title, view.position)
            )

    def _show_current(self) -> None:
        if self.run is None or self.overlay is None:
            return
        view = self.run.current
        if isinstance(view.item, Hint):
            self.overlay.show(view.target, view.item.text)
        else:
            self.overlay.show(view.target, view.item.explanation, view.position)
