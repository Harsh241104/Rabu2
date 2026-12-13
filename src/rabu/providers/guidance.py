"""Normalize recoverable provider variation before strict domain validation."""

import json
from typing import Any

from rabu.domain.models import AnalysisResponse, HighlightTarget, RoadmapStep


class GuidanceError(ValueError):
    """Safe diagnostic independent of model-provided text."""


def _target(value: object) -> dict[str, int] | None:
    if not isinstance(value, dict):
        return None
    fields = ("x", "y", "width", "height")
    if any(type(value.get(key)) is not int for key in fields):
        return None
    try:
        HighlightTarget.from_mapping(value)
    except ValueError:
        return None
    return {key: value[key] for key in fields}


def _text(obj: dict[str, Any], key: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise GuidanceError(f"Missing or invalid {key}.")
    return value.strip()


def parse_guidance(document: object) -> AnalysisResponse:
    if not isinstance(document, dict):
        raise GuidanceError("Expected a guidance object.")
    mode = _text(document, "mode").lower()
    if mode not in {"bug", "workflow"}:
        raise GuidanceError("Expected bug or workflow mode.")
    bug = mode == "bug"
    name = "hints" if bug else "steps"
    items = document.get(name)
    if not isinstance(items, list):
        raise GuidanceError(f"Missing {name} list.")
    if bug and len(items) != 4:
        raise GuidanceError(f"Received {len(items)} hints. Expected 4.")
    if not bug and not 10 <= len(items) <= 20:
        raise GuidanceError(f"Received {len(items)} steps. Expected 10 to 20.")
    data: dict[str, Any] = {
        "mode": mode,
        "title": _text(document, "title"),
        "summary": _text(document, "summary"),
        "highlight_target": _target(document.get("highlight_target")),
        "hints": [],
        "steps": [],
        "ignored_features": [],
    }
    if not bug:
        ignored = document.get("ignored_features")
        if (
            not isinstance(ignored, list)
            or not ignored
            or not all(isinstance(v, str) and v.strip() for v in ignored)
        ):
            raise GuidanceError("Missing list of omitted advanced features.")
        data["ignored_features"] = ignored
    for index, item in enumerate(items, 1):
        if not isinstance(item, dict):
            raise GuidanceError(f"Invalid entry in {name}.")
        title = _text(item, "title")
        if bug:
            level = item.get("level")
            if type(level) is not int or level != index:
                raise GuidanceError("Expected hint levels 1 through 4 in order.")
            data["hints"].append({"level": level, "title": title, "text": _text(item, "text")})
        else:
            data["steps"].append(
                {
                    "number": index,
                    "title": title,
                    "explanation": _text(item, "explanation"),
                    "highlight_target": _target(item.get("highlight_target")),
                }
            )
    return AnalysisResponse.from_mapping(data)


def first_step(prefix: str, *, requested: bool) -> RoadmapStep | None:
    """Read only the first top-level steps entry, never quoted/nested imitations."""
    decoder = json.JSONDecoder()
    pending = prefix.lstrip()
    if pending.startswith("```json"):
        pending = pending[7:].lstrip()
    if not pending.startswith("{"):
        return None
    pending = pending[1:].lstrip()
    mode = None
    try:
        while pending:
            key, end = decoder.raw_decode(pending)
            pending = pending[end:].lstrip()
            if not isinstance(key, str) or not pending.startswith(":"):
                return None
            pending = pending[1:].lstrip()
            if key == "steps" and pending.startswith("["):
                if mode != "workflow" and not (mode is None and requested):
                    return None
                item, _ = decoder.raw_decode(pending[1:].lstrip())
                if (
                    not isinstance(item, dict)
                    or type(item.get("number", 1)) is not int
                    or item.get("number", 1) != 1
                ):
                    return None
                target = _target(item.get("highlight_target"))
                return RoadmapStep(
                    1,
                    _text(item, "title"),
                    _text(item, "explanation"),
                    HighlightTarget.from_mapping(target) if target else None,
                )
            value, end = decoder.raw_decode(pending)
            if key == "mode":
                mode = value
            pending = pending[end:].lstrip()
            if not pending.startswith(","):
                return None
            pending = pending[1:].lstrip()
    except (ValueError, RecursionError):
        return None
    return None
