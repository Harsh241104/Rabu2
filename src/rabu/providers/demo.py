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
        if self.scenario is GuidanceMode.BUG:
            data.update(
                summary="The function's condition does not match the intended case.",
                hints=[
                    {
                        "level": 1,
                        "title": "Inspect the condition",
                        "text": "What case does it accept?",
                    },
                    {
                        "level": 2,
                        "title": "Boolean logic",
                        "text": "Compare the condition with the function's stated goal.",
                    },
                    {
                        "level": 3,
                        "title": "Check the branch",
                        "text": "The comparison operator in the return branch is relevant.",
                    },
                    {
                        "level": 4,
                        "title": "Resolution",
                        "text": "Replace the incorrect comparison with the intended one.",
                    },
                ],
            )
        else:
            data.update(
                summary="A basic animation workflow with advanced options intentionally omitted.",
                steps=[
                    {
                        "number": index,
                        "title": f"Workflow step {index}",
                        "explanation": "Complete this basic setup step.",
                        "highlight_target": {
                            "x": 80 + (index - 1) * 12,
                            "y": 120 + (index % 3) * 80,
                            "width": 160,
                            "height": 90,
                        },
                    }
                    for index in range(1, int(data["step_count"]) + 1)
                ],
            )
        return AnalysisResponse.from_mapping(data)
