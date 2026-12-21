from __future__ import annotations

from pathlib import Path

import pytest

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest
from rabu.features.learning.guidance.bug_mode import BugGuidanceSession
from rabu.features.learning.guidance.engine import GuidanceEngine
from rabu.providers.demo import DemoProvider

FIXTURES = Path(__file__).parents[2] / "demo" / "fixtures"


def bug_response():
    return DemoProvider(FIXTURES, GuidanceMode.BUG).analyze(AnalysisRequest(b"demo"))


def test_bug_mode_starts_at_level_one_and_progresses_in_order() -> None:
    session = BugGuidanceSession(bug_response())

    assert session.level == 1
    assert session.current_hint.level == 1
    assert session.next_hint().level == 2
    assert session.next_hint().level == 3
    assert session.level == 3


def test_level_four_requires_explicit_reveal() -> None:
    session = BugGuidanceSession(bug_response())
    session.next_hint()
    session.next_hint()

    with pytest.raises(PermissionError, match="explicit reveal"):
        session.next_hint()

    assert session.level == 3
    assert session.reveal_full_resolution().level == 4


def test_repeat_does_not_change_progress() -> None:
    session = BugGuidanceSession(bug_response())
    session.next_hint()

    assert session.repeat() is session.current_hint
    assert session.level == 2


def test_engine_selects_bug_guidance() -> None:
    session = GuidanceEngine().start(bug_response())

    assert session.level == 1
