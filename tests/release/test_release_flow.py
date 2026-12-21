from pathlib import Path

import pytest

from rabu.app import DemoApplication
from rabu.desktop.capture import DemoCapture
from rabu.domain.enums import GuidanceMode
from rabu.features.learning.tutor import RabuWindow
from rabu.plans.cache import PlanCache
from rabu.providers.demo import DemoProvider

FIXTURES = Path(__file__).parents[2] / "demo" / "fixtures"


@pytest.mark.parametrize("mode", list(GuidanceMode))
def test_desktop_demo_to_summary(mode, qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    window = RabuWindow(demo_mode=True, scenario=mode)
    qtbot.addWidget(window)
    window.show()
    window._analyze.click()
    assert not window._choose_button.isVisible()
    window._capture.click()
    qtbot.waitUntil(lambda: window._thread is None, timeout=10000)
    assert window._run is not None, window._status.text()
    assert window._run.response.mode == mode
    assert window._next.isVisible()
    window._repeat.click()
    if mode == GuidanceMode.BUG:
        assert "return score > 50" in window._summary.text()
        assert not window._overlay.isVisible()
        window._next.click()
        window._next.click()
        assert not window._next.isEnabled()
        assert window._guidance.text().startswith("Hint 3")
        assert ">=" not in window._guidance.text()
        window._reveal.click()
        assert "return score >= 50" in window._guidance.text()
        assert window._guidance.text().startswith("Hint 4")
    else:
        assert "Ignoring:" in window._guidance.text()
        assert not window._overlay.isVisible()
        for _ in window._run.response.steps[1:]:
            window._next.click()
        assert window._run.session.is_complete
    window._end.click()
    assert window._status.text() == "Session summary"
    assert window._summary.isVisible()
    assert not window._overlay.isVisible()
    assert not Path(".data/plans/latest.json").exists()


@pytest.mark.parametrize("mode", list(GuidanceMode))
def test_progress_survives_restart(mode, tmp_path):
    cache = PlanCache(tmp_path)
    app = DemoApplication(DemoCapture(b"fixture"), DemoProvider(FIXTURES, mode), cache=cache)
    app.analyze(plan_id="saved")
    app.next()
    assert cache.load("saved")[1] == 1


def test_cli_analyze_saves_named_plan(tmp_path, monkeypatch):
    import sys

    from rabu import __main__ as cli
    from rabu import bootstrap

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://provider.test")
    monkeypatch.setenv("RABU_PROVIDER_API_KEY", "test-only")
    monkeypatch.setattr(bootstrap, "OnlineProvider", lambda _: DemoProvider(FIXTURES))
    monkeypatch.setattr(bootstrap, "ApprovedFileCapture", lambda _: DemoCapture(b"fixture"))
    monkeypatch.setattr(sys, "argv", ["rabu", "--analyze", "fixture.png", "--plan-id", "named"])
    assert cli.main() == 0
    assert PlanCache(Path(".data/plans")).load("named")[0].mode == GuidanceMode.BUG


@pytest.mark.parametrize("mode", list(GuidanceMode))
def test_packaged_acceptance_runner(mode, tmp_path, monkeypatch, qapp):
    from rabu.desktop.verify_demo import verify_demo

    monkeypatch.chdir(tmp_path)
    assert verify_demo(mode) == 0


def test_cloud_fallback_requires_mask_before_transport():
    from rabu.features.settings.config import ProviderConfig
    from rabu.providers.online import OnlineProvider

    provider = OnlineProvider(
        ProviderConfig(
            endpoint="http://localhost:11434/api/chat",
            model="test",
            fallback_endpoint="https://example.test",
            fallback_api_key="test",
        ),
        transport=lambda *_: pytest.fail("transport called without OCR"),
    )

    def unavailable(_data):
        raise ValueError("OCR unavailable")

    with pytest.raises(ValueError, match="OCR unavailable"):
        DemoApplication(DemoCapture(b"fixture"), provider, mask_image=unavailable).analyze()


def test_mask_covers_full_row_and_removes_metadata(monkeypatch):
    import subprocess

    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage

    from rabu.privacy.windows_ocr import mask_cloud_image

    image = QImage(100, 60, QImage.Format.Format_RGB32)
    image.fill(0xFFFFFFFF)
    image.setText("comment", "sensitive")
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, "PNG")
    monkeypatch.setenv("RABU_PROVIDER_API_KEY", "test-only")

    def simulate_ocr(*args, **kwargs):
        assert "RABU_PROVIDER_API_KEY" not in kwargs["env"]
        return subprocess.CompletedProcess([], 0, b"[[20,10]]")

    monkeypatch.setattr(subprocess, "run", simulate_ocr)
    masked = QImage.fromData(mask_cloud_image(bytes(buffer.data())))
    assert masked.pixelColor(99, 24).name() == "#000000"
    assert masked.pixelColor(0, 50).name() == "#ffffff"
    assert not masked.text("comment")
