"""Compatibility imports for existing Rabu clients."""

from rabu.application.service import AnalysisRun, AnalysisService, RabuApplication

DemoApplication = RabuApplication

__all__ = ["AnalysisRun", "AnalysisService", "DemoApplication", "RabuApplication"]
