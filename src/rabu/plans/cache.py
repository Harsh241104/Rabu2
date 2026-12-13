"""Local plan cache boundary.

Stores structured steps and progress metadata, never raw screenshots.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from rabu.domain.models import AnalysisResponse
from rabu.plans.validator import response_to_mapping, validate_plan


def _publish(path: Path, data: bytes) -> None:
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, suffix=".partial", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _decode(path: Path) -> tuple[AnalysisResponse, int]:
    if path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("Oversized saved plan")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise TypeError("Invalid plan document")
        progress = payload.pop("progress", 0)
        response = validate_plan(AnalysisResponse.from_mapping(payload))
        if type(progress) is not int or not 0 <= progress < (
            len(response.steps) or len(response.hints)
        ):
            raise ValueError("Invalid saved position")
        return response, progress
    except (TypeError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise ValueError("Invalid saved plan") from exc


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
        data = json.dumps(payload, indent=2).encode()
        if len(data) > 4 * 1024 * 1024:
            raise ValueError("Oversized saved plan")
        if path.exists():
            try:
                previous, _ = _decode(path)
            except (ValueError, OSError):
                pass
            else:
                if previous == response:
                    _publish(path.with_suffix(".previous"), path.read_bytes())
                else:
                    path.with_suffix(".previous").unlink(missing_ok=True)
        _publish(path, data)
        return path

    def list_saved(self) -> list[tuple[str, str]]:
        entries = []
        paths = {
            p.with_suffix(".json")
            for pattern in ("*.json", "*.previous")
            for p in self.directory.glob(pattern)
        }
        for path in paths:
            try:
                response, progress = self.load(path.stem)
                total = len(response.steps) or len(response.hints)
                label = f"{progress + 1}/{total}   {response.title[:100]}"
                stamp = (
                    (path if path.exists() else path.with_suffix(".previous")).stat().st_mtime_ns
                )
                entries.append((stamp, path.stem, label))
            except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
                continue
        return [(key, label) for _, key, label in sorted(entries, reverse=True)]

    def load(self, plan_id: str) -> tuple[AnalysisResponse, int]:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", plan_id):
            raise ValueError("plan_id must contain only letters, numbers, '_' or '-'")
        path = self.directory / f"{plan_id}.json"
        try:
            return _decode(path)
        except (ValueError, FileNotFoundError):
            backup = path.with_suffix(".previous")
            if not backup.is_file():
                raise
            return _decode(backup)


class DesktopPlanCache(PlanCache):
    """One instance per desktop analysis. Keep earlier tasks when replacing latest."""

    def __init__(self, directory: Path) -> None:
        super().__init__(directory)
        self._new = True

    def save(self, plan_id: str, response: AnalysisResponse, progress: int = 0) -> Path:
        latest = self.directory / "latest.json"
        if self._new and plan_id == "latest" and latest.exists():
            validate_plan(response)
            try:
                previous, position = self.load("latest")
            except (ValueError, OSError):
                pass
            else:
                super().save(f"saved-{uuid4().hex}", previous, position)
            latest.with_suffix(".previous").unlink(missing_ok=True)
        path = super().save(plan_id, response, progress)
        self._new = False
        return path
