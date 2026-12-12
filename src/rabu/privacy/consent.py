"""Explicit, one-shot consent for screenshot analysis."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AnalyzeConsent:
    """A receipt proving the user explicitly clicked Analyze."""

    approved: bool = True


class ConsentManager:
    def __init__(self) -> None:
        self._pending: AnalyzeConsent | None = None

    def approve_analyze(self) -> AnalyzeConsent:
        self._pending = AnalyzeConsent()
        return self._pending

    def consume(self, consent: AnalyzeConsent) -> None:
        if consent is not self._pending or not consent.approved:
            raise PermissionError("screenshot analysis requires an explicit Analyze action")
        self._pending = None
