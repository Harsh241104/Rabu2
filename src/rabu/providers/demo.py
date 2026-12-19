"""Deterministic provider for judge-friendly demo mode."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest, AnalysisResponse


class DemoProvider:
    requires_cloud_mask = False

    def __init__(self, fixture_dir: Path, scenario: GuidanceMode = GuidanceMode.BUG) -> None:
        self.fixture_dir = fixture_dir
        self.scenario = scenario
        self.calls = 0
        self.last_request: AnalysisRequest | None = None

    def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
        self.calls += 1
        self.last_request = request
        fixture_name = (
            "bug_case.json" if self.scenario is GuidanceMode.BUG else "workflow_case.json"
        )
        data: dict[str, Any] = json.loads(
            (self.fixture_dir / fixture_name).read_text(encoding="utf-8")
        )
        return AnalysisResponse.from_mapping(data)
