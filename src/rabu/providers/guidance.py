"""Normalize recoverable provider variation before strict domain validation."""

from typing import Any

from rabu.domain.models import AnalysisResponse, HighlightTarget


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
