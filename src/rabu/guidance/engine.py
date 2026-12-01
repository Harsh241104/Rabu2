"""Coordinates guidance mode selection and progress."""

from __future__ import annotations

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisResponse
from rabu.guidance.bug_mode import BugGuidanceSession


class GuidanceEngine:
    def start(self, response: AnalysisResponse) -> BugGuidanceSession:
        if response.mode is not GuidanceMode.BUG:
            raise NotImplementedError("workflow guidance is not implemented yet")
        return BugGuidanceSession(response)
