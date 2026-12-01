"""Application composition root for the connected Analyze workflow."""

from __future__ import annotations

from pathlib import Path

from rabu.domain.models import AnalysisRequest, AnalysisResponse
from rabu.privacy.consent import AnalyzeConsent, ConsentManager
from rabu.privacy.redaction import redact_bytes
from rabu.providers.base import AnalysisProvider


class AnalysisService:
    def __init__(self, provider: AnalysisProvider, consent: ConsentManager | None = None) -> None:
        self.provider = provider
        self.consent = consent or ConsentManager()

    def analyze(self, screenshot_path: Path, consent: AnalyzeConsent) -> AnalysisResponse:
        self.consent.consume(consent)
        try:
            request = AnalysisRequest(screenshot=redact_bytes(screenshot_path.read_bytes()))
            response = self.provider.analyze(request)
            response.validate()
            return response
        finally:
            screenshot_path.unlink(missing_ok=True)
