"""Local plan cache boundary.

Stores structured steps and progress metadata, never raw screenshots.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from rabu.domain.models import AnalysisResponse
from rabu.plans.validator import response_to_mapping, validate_plan


class PlanCache:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def save(self, plan_id: str, response: AnalysisResponse, progress: int = 0) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", plan_id):
            raise ValueError("plan_id must contain only letters, numbers, '_' or '-'")
        validate_plan(response)
        payload = response_to_mapping(response)
        item_count = len(response.steps) if response.steps else len(response.hints)
        payload["progress"] = max(0, min(progress, item_count - 1))
        path = self.directory / f"{plan_id}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path

    def load(self, plan_id: str) -> tuple[AnalysisResponse, int]:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", plan_id):
            raise ValueError("plan_id must contain only letters, numbers, '_' or '-'")
        payload = json.loads((self.directory / f"{plan_id}.json").read_text(encoding="utf-8"))
        progress = int(payload.pop("progress", 0))
        return AnalysisResponse.from_mapping(payload), progress
