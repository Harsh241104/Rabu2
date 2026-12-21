from __future__ import annotations

import sys
from pathlib import Path

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest
from rabu.features.learning.guidance.engine import GuidanceEngine
from rabu.plans.cache import PlanCache
from rabu.providers.demo import DemoProvider

FIXTURES = Path(__file__).parents[2] / "demo" / "fixtures"


def workflow_response():
    return DemoProvider(FIXTURES, GuidanceMode.WORKFLOW).analyze(AnalysisRequest(b"demo"))


def test_workflow_reveals_one_step_and_preserves_progress() -> None:
    session = GuidanceEngine().start(workflow_response())

    assert session.step_number == 1
    assert session.current_step.number == 1
    assert session.next_step().number == 2
    assert session.repeat().number == 2
    assert session.step_number == 2
    assert len(session.ignored_features) == 4
    assert session.is_complete is False


def test_workflow_stops_at_final_step() -> None:
    session = GuidanceEngine().start(workflow_response())

    for _ in range(session.total_steps):
        session.next_step()

    assert session.is_complete is True
    assert session.next_step().number == session.total_steps


def test_plan_cache_round_trips_without_screenshot_data(tmp_path: Path) -> None:
    response = workflow_response()
    cache = PlanCache(tmp_path)

    path = cache.save("workflow-demo", response, progress=2)
    loaded, progress = cache.load("workflow-demo")

    assert path.exists()
    assert loaded == response
    assert progress == 2
    assert "screenshot" not in path.read_text(encoding="utf-8")


def test_plan_cache_rejects_unsafe_plan_ids(tmp_path: Path) -> None:
    cache = PlanCache(tmp_path)

    try:
        cache.save("../outside", workflow_response())
    except ValueError:
        pass
    else:
        raise AssertionError("unsafe plan id should be rejected")


def test_guidance_engine_restores_workflow_progress() -> None:
    session = GuidanceEngine().start(workflow_response(), progress=2)

    assert session.step_number == 3
    assert session.current_step.number == 3


def test_guidance_engine_restores_bug_level() -> None:
    response = DemoProvider(FIXTURES, GuidanceMode.BUG).analyze(AnalysisRequest(b"demo"))
    session = GuidanceEngine().start(response, progress=2)

    assert session.level == 3
    assert session.current_hint.level == 3


def test_cli_replays_cached_plan_offline(tmp_path: Path, monkeypatch) -> None:
    from rabu.__main__ import main

    monkeypatch.chdir(tmp_path)
    cache = PlanCache(tmp_path / ".data" / "plans")
    cache.save("workflow-demo", workflow_response(), progress=2)
    monkeypatch.setattr(sys, "argv", ["rabu", "--offline-plan", "workflow-demo"])

    assert main() == 0
