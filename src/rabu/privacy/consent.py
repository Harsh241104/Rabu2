"""Explicit, one-shot consent for screenshot analysis."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AnalyzeConsent:
    """A receipt proving the user explicitly clicked Analyze."""

    approved: bool = True


class ConsentManager:
    def __init__(self) -> None:
        self._approved = False

    def approve_analyze(self) -> AnalyzeConsent:
        self._approved = True
        return AnalyzeConsent()

    def consume(self, consent: AnalyzeConsent) -> None:
        if not self._approved or not consent.approved:
            raise PermissionError("screenshot analysis requires an explicit Analyze action")
        self._approved = False
