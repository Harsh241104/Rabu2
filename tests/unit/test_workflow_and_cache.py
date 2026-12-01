from __future__ import annotations

from pathlib import Path

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest
from rabu.guidance.engine import GuidanceEngine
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
