"""Coordinates guidance mode selection and progress."""

from __future__ import annotations

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisResponse
from rabu.guidance.bug_mode import BugGuidanceSession
from rabu.guidance.workflow_mode import WorkflowGuidanceSession


class GuidanceEngine:
    def start(self, response: AnalysisResponse) -> BugGuidanceSession | WorkflowGuidanceSession:
        if response.mode is GuidanceMode.BUG:
            return BugGuidanceSession(response)
        return WorkflowGuidanceSession(response)
