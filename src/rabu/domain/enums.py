"""Small, provider-neutral enums used at module boundaries."""

from enum import StrEnum


class GuidanceMode(StrEnum):
    BUG = "bug"
    WORKFLOW = "workflow"


class OperatingMode(StrEnum):
    TUTOR = "tutor"
    COPILOT = "copilot"
