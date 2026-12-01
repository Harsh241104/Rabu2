"""Typed, lightweight contracts shared by privacy and provider layers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from .enums import GuidanceMode


@dataclass(frozen=True, slots=True)
class HighlightTarget:
    x: int
    y: int
    width: int
    height: int

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "HighlightTarget":
        return cls(*(int(value[key]) for key in ("x", "y", "width", "height")))


@dataclass(frozen=True, slots=True)
class Hint:
    level: int
    title: str
    text: str


@dataclass(frozen=True, slots=True)
class RoadmapStep:
    number: int
    title: str
    explanation: str


@dataclass(frozen=True, slots=True)
class AnalysisRequest:
    screenshot: bytes
    source: str = "screen"


@dataclass(frozen=True, slots=True)
class AnalysisResponse:
    mode: GuidanceMode
    title: str
    summary: str
    hints: tuple[Hint, ...] = ()
    steps: tuple[RoadmapStep, ...] = ()
    ignored_features: tuple[str, ...] = ()
    highlight_target: HighlightTarget | None = None

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "AnalysisResponse":
        mode = GuidanceMode(str(value["mode"]))
        hints = tuple(
            Hint(int(item["level"]), str(item["title"]), str(item["text"]))
            for item in value.get("hints", [])
        )
        steps = tuple(
            RoadmapStep(int(item["number"]), str(item["title"]), str(item["explanation"]))
            for item in value.get("steps", [])
        )
        target = value.get("highlight_target")
        response = cls(
            mode=mode,
            title=str(value["title"]),
            summary=str(value["summary"]),
            hints=hints,
            steps=steps,
            ignored_features=tuple(str(item) for item in value.get("ignored_features", [])),
            highlight_target=HighlightTarget.from_mapping(target) if target else None,
        )
        response.validate()
        return response

    def validate(self) -> None:
        if not self.title.strip() or not self.summary.strip():
            raise ValueError("analysis response requires a title and summary")
        if self.mode is GuidanceMode.BUG:
            levels = [hint.level for hint in self.hints]
            if levels != [1, 2, 3, 4]:
                raise ValueError("bug responses must contain hint levels 1 through 4")
            if self.steps:
                raise ValueError("bug responses cannot contain workflow steps")
        elif not 10 <= len(self.steps) <= 20:
            raise ValueError("workflow responses must contain 10 to 20 steps")
