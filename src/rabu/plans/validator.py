"""Validation and serialization for provider-generated plans."""

from __future__ import annotations

from typing import Any

from rabu.domain.models import AnalysisResponse


def validate_plan(response: AnalysisResponse) -> AnalysisResponse:
    """Validate before a response is placed in the offline cache."""

    response.validate()
    return response


def response_to_mapping(response: AnalysisResponse) -> dict[str, Any]:
    """Return provider-neutral JSON data without screenshot input."""

    return {
        "mode": response.mode.value,
        "title": response.title,
        "summary": response.summary,
        "hints": [
            {"level": hint.level, "title": hint.title, "text": hint.text}
            for hint in response.hints
        ],
        "steps": [
            {
                "number": step.number,
                "title": step.title,
                "explanation": step.explanation,
                "highlight_target": (
                    {
                        "x": step.highlight_target.x,
                        "y": step.highlight_target.y,
                        "width": step.highlight_target.width,
                        "height": step.highlight_target.height,
                    }
                    if step.highlight_target
                    else None
                ),
            }
            for step in response.steps
        ],
        "ignored_features": list(response.ignored_features),
        "highlight_target": (
            {
                "x": response.highlight_target.x,
                "y": response.highlight_target.y,
                "width": response.highlight_target.width,
                "height": response.highlight_target.height,
            }
            if response.highlight_target
            else None
        ),
    }
