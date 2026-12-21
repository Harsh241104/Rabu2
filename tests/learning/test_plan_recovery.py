"""Offline recovery after a damaged plan write."""

import json
from pathlib import Path

import pytest

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest
from rabu.plans.cache import DesktopPlanCache, PlanCache
from rabu.providers.demo import DemoProvider


def test_atomic_plan_resume_after_damage(tmp_path, monkeypatch):
    from rabu.plans import cache

    book = PlanCache(tmp_path)
    response = DemoProvider(
        Path(__file__).parents[2] / "demo/fixtures", GuidanceMode.WORKFLOW
    ).analyze(AnalysisRequest(b"demo"))
    path = book.save("latest", response, 2)
    book.save("latest", response, 3)
    with monkeypatch.context() as m:

        def crash(src, dst):
            if dst == path:
                raise OSError
            return original(src, dst)

        original = cache.os.replace
        m.setattr(cache.os, "replace", crash)
        with pytest.raises(OSError):
            book.save("latest", response, 4)
    assert book.load("latest")[1] == 3
    assert not list(tmp_path.glob("*.partial"))
    path.write_text("{")
    assert book.load("latest")[1] == 3
    path.unlink()
    assert book.list_saved()[0][0] == "latest"
    book.save("latest", response, 5)
    DesktopPlanCache(tmp_path).save("latest", response, 0)
    assert len(book.list_saved()) == 2
    assert json.loads(path.read_text())["progress"] == 0
