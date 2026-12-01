from __future__ import annotations

from pathlib import Path

import pytest

from rabu.app import AnalysisService
from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest, AnalysisResponse
from rabu.privacy.consent import AnalyzeConsent
from rabu.providers.demo import DemoProvider


FIXTURES = Path(__file__).parents[2] / "demo" / "fixtures"


def test_provider_is_not_called_without_analyze_consent(tmp_path: Path) -> None:
    screenshot = tmp_path / "screenshot.txt"
    screenshot.write_text("safe screenshot", encoding="utf-8")
    provider = DemoProvider(FIXTURES)
    service = AnalysisService(provider)

    with pytest.raises(PermissionError):
        service.analyze(screenshot, consent=AnalyzeConsent())

    assert provider.calls == 0


def test_provider_is_not_called_without_approved_receipt(tmp_path: Path) -> None:
    screenshot = tmp_path / "screenshot.txt"
    screenshot.write_text("safe screenshot", encoding="utf-8")
    provider = DemoProvider(FIXTURES)
    service = AnalysisService(provider)

    with pytest.raises(PermissionError):
        service.analyze(screenshot, consent=AnalyzeConsent(approved=False))

    assert provider.calls == 0
    assert screenshot.exists()


def test_screenshot_is_redacted_and_deleted_after_success(tmp_path: Path) -> None:
    screenshot = tmp_path / "screenshot.txt"
    screenshot.write_text("api_key=secret-value", encoding="utf-8")
    provider = DemoProvider(FIXTURES)
    service = AnalysisService(provider)

    response = service.analyze(screenshot, service.consent.approve_analyze())

    assert response.mode is GuidanceMode.BUG
    assert provider.last_request is not None
    assert b"secret-value" not in provider.last_request.screenshot
    assert b"[REDACTED]" in provider.last_request.screenshot
    assert not screenshot.exists()


def test_temporary_screenshot_is_deleted_after_provider_failure(tmp_path: Path) -> None:
    screenshot = tmp_path / "screenshot.txt"
    screenshot.write_text("safe screenshot", encoding="utf-8")

    class FailingProvider:
        def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
            raise RuntimeError("provider unavailable")

    service = AnalysisService(FailingProvider())
    with pytest.raises(RuntimeError, match="provider unavailable"):
        service.analyze(screenshot, service.consent.approve_analyze())

    assert not screenshot.exists()


def test_demo_provider_returns_valid_bug_and_workflow_contracts() -> None:
    bug = DemoProvider(FIXTURES, GuidanceMode.BUG).analyze(AnalysisRequest(b"demo"))
    workflow = DemoProvider(FIXTURES, GuidanceMode.WORKFLOW).analyze(AnalysisRequest(b"demo"))

    assert bug.mode is GuidanceMode.BUG
    assert [hint.level for hint in bug.hints] == [1, 2, 3, 4]
    assert workflow.mode is GuidanceMode.WORKFLOW
    assert 10 <= len(workflow.steps) <= 20
    assert workflow.ignored_features
