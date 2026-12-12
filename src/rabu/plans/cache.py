"""Local plan cache boundary.

Stores structured steps and progress metadata, never raw screenshots.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from uuid import uuid4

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

    def list_saved(self) -> list[tuple[str, str]]:
        entries = []
        for path in self.directory.glob("*.json"):
            try:
                response, progress = self.load(path.stem)
                total = len(response.steps) or len(response.hints)
                label = f"{progress + 1}/{total}   {response.title[:100]}"
                entries.append((path.stat().st_mtime_ns, path.stem, label))
            except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
                continue
        return [(key, label) for _, key, label in sorted(entries, reverse=True)]

    def load(self, plan_id: str) -> tuple[AnalysisResponse, int]:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", plan_id):
            raise ValueError("plan_id must contain only letters, numbers, '_' or '-'")
        payload = json.loads((self.directory / f"{plan_id}.json").read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise TypeError("Invalid plan document")
        progress = int(payload.pop("progress", 0))
        response = AnalysisResponse.from_mapping(payload)
        if not 0 <= progress < (len(response.steps) or len(response.hints)):
            raise ValueError("Invalid saved position")
        return response, progress


class DesktopPlanCache(PlanCache):
    """One instance per desktop analysis. Keep earlier tasks when replacing latest."""

    def __init__(self, directory: Path) -> None:
        super().__init__(directory)
        self._new = True

    def save(self, plan_id: str, response: AnalysisResponse, progress: int = 0) -> Path:
        latest = self.directory / "latest.json"
        if self._new and plan_id == "latest" and latest.exists():
            validate_plan(response)
            latest.rename(self.directory / f"saved-{uuid4().hex}.json")
        path = super().save(plan_id, response, progress)
        self._new = False
        return path
