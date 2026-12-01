"""User-triggered screen capture adapters.

Capture must only be called after explicit consent from the Analyze action.
"""

from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Protocol


class ScreenCapture(Protocol):
    def capture(self) -> Path:
        """Return a temporary screenshot path after the user approves Analyze."""


class DemoCapture:
    """Write deterministic fixture bytes to a temporary path for offline demos."""

    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.calls = 0

    def capture(self) -> Path:
        self.calls += 1
        with NamedTemporaryFile(prefix="rabu-demo-", suffix=".screen", delete=False) as handle:
            handle.write(self.payload)
            return Path(handle.name)
