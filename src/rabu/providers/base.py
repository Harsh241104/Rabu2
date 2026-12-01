"""Provider protocol shared by demo, online, and local implementations."""

from typing import Protocol

from rabu.domain.models import AnalysisRequest, AnalysisResponse


class AnalysisProvider(Protocol):
    def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
        """Analyze already-redacted input and return validated structured data."""
