"""Coordinates guidance mode selection and progress."""

from __future__ import annotations

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisResponse
from rabu.features.learning.guidance.bug_mode import BugGuidanceSession
from rabu.features.learning.guidance.workflow_mode import WorkflowGuidanceSession


class GuidanceEngine:
    def start(
        self,
        response: AnalysisResponse,
        progress: int = 0,
    ) -> BugGuidanceSession | WorkflowGuidanceSession:
        if progress < 0:
            raise ValueError("guidance progress cannot be negative")
        if response.mode is GuidanceMode.BUG:
            return BugGuidanceSession(response, _level=min(progress + 1, 4))
        return WorkflowGuidanceSession(response, _index=min(progress, len(response.steps) - 1))
