"""One-step-at-a-time complex workflow roadmap."""

from __future__ import annotations

from dataclasses import dataclass

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisResponse, HighlightTarget, RoadmapStep


@dataclass
class WorkflowGuidanceSession:
    """Reveal exactly one roadmap step while preserving progress."""

    response: AnalysisResponse
    _index: int = 0

    def __post_init__(self) -> None:
        if self.response.mode is not GuidanceMode.WORKFLOW:
            raise ValueError("workflow guidance requires a workflow-mode response")
        if not 10 <= len(self.response.steps) <= 20:
            raise ValueError("workflow guidance requires 10 to 20 steps")

    @staticmethod
    def preview(step: RoadmapStep) -> RoadmapStep:
        """Allow a bounded preview without creating an incomplete session."""
        if (
            step.number != 1
            or not step.title.strip()
            or not step.explanation.strip()
            or len(step.title) > 256
            or len(step.explanation) > 4000
        ):
            raise ValueError("Invalid workflow preview")
        if step.highlight_target:
            step.highlight_target.validate()
        return step

    @property
    def current_step(self) -> RoadmapStep:
        return self.response.steps[self._index]

    @property
    def step_number(self) -> int:
        return self._index + 1

    @property
    def total_steps(self) -> int:
        return len(self.response.steps)

    @property
    def ignored_features(self) -> tuple[str, ...]:
        return self.response.ignored_features

    @property
    def highlight_target(self) -> HighlightTarget | None:
        return self.current_step.highlight_target or self.response.highlight_target

    @property
    def is_complete(self) -> bool:
        return self._index == len(self.response.steps) - 1

    def next_step(self) -> RoadmapStep:
        if not self.is_complete:
            self._index += 1
        return self.current_step

    def repeat(self) -> RoadmapStep:
        return self.current_step
