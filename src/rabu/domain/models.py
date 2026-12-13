"""Typed, lightweight contracts shared by privacy and provider layers."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .enums import GuidanceMode


@dataclass(frozen=True, slots=True)
class HighlightTarget:
    x: int
    y: int
    width: int
    height: int

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> HighlightTarget:
        target = cls(*(int(value[key]) for key in ("x", "y", "width", "height")))
        target.validate()
        return target

    def validate(self) -> None:
        if min(self.x, self.y) < 0:
            raise ValueError("highlight coordinates cannot be negative")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("highlight width and height must be positive")
        if self.x + self.width > 1000 or self.y + self.height > 1000:
            raise ValueError("highlight target must fit within normalized 0..1000 bounds")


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
    highlight_target: HighlightTarget | None = None


@dataclass(frozen=True, slots=True)
class AnalysisRequest:
    screenshot: bytes
    source: str = "screen"
    uia_metadata: tuple[Mapping[str, Any], ...] = ()
    goal: str = ""
    roadmap: bool = False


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
    def from_mapping(cls, value: Mapping[str, Any]) -> AnalysisResponse:
        mode = GuidanceMode(str(value["mode"]))
        hints = tuple(
            Hint(int(item["level"]), str(item["title"]), str(item["text"]))
            for item in value.get("hints", [])
        )
        steps = tuple(
            RoadmapStep(
                int(item["number"]),
                str(item["title"]),
                str(item["explanation"]),
                HighlightTarget.from_mapping(item["highlight_target"])
                if item.get("highlight_target")
                else None,
            )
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
        if self.highlight_target:
            self.highlight_target.validate()
        for step in self.steps:
            if step.highlight_target:
                step.highlight_target.validate()


@dataclass(frozen=True, slots=True)
class PatchPreview:
    relative_path: str
    diff: str
    before: str
    after: str
