from pathlib import Path

import pytest

from rabu import bootstrap
from rabu.desktop.panels import ToolsDialog
from rabu.domain.enums import GuidanceMode
from rabu.features.learning.tutor import RabuWindow
from rabu.plans.cache import DesktopPlanCache, PlanCache
from rabu.providers.demo import DemoProvider

FIXTURES = Path(__file__).parents[2] / "demo/fixtures"


@pytest.fixture
def configured(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://example.test/generateContent")
    monkeypatch.setenv("RABU_PROVIDER_API_KEY", "fake-key")
    monkeypatch.setenv("RABU_PROVIDER_FALLBACK_ENDPOINT", "http://localhost:11434/api/chat")
    monkeypatch.setenv("RABU_PROVIDER_FALLBACK_MODEL", "local-model")
    monkeypatch.delenv("RABU_PROVIDER_FALLBACK_API_KEY", raising=False)
    monkeypatch.setattr(
        bootstrap.OllamaRuntime, "ensure", lambda *_: pytest.fail("Unexpected startup")
    )
    window = RabuWindow()
    qtbot.addWidget(window)
    window.show()
    return window


def test_settings_route_status_and_keys(configured, qtbot):
    window = configured
    assert "Cloud" in window._route.text() and "OCR" in window._route.text()
    dialog = ToolsDialog(window, window._factory, "Settings")
    qtbot.addWidget(dialog)
    assert dialog.routes.count() == 4
    dialog.routes.setCurrentIndex(2)
    dialog.apply_route()
    config = window._factory._config()
    assert config.api_key is None
    assert config.fallback_endpoint is None
    assert config.model == "local-model"
    assert "Cloud" not in window._factory.destination()
    assert "fake-key" not in window._factory.destination()
    window._factory.route = "primary"
    assert window._factory._config().fallback_endpoint is None


@pytest.mark.parametrize("allow", [True, False])
def test_file_goal_mask_and_fallback_status(configured, monkeypatch, qtbot, allow):
    window = configured
    source = Path("fixture.png")
    source.write_bytes(b"synthetic")
    captured = []
    demo = DemoProvider(FIXTURES)

    class Adapter:
        requires_cloud_mask = True
        used_fallback = True

        def __init__(self, config):
            self.config = config

        def analyze(self, request):
            captured.append(request)
            return demo.analyze(request)

    monkeypatch.setattr(bootstrap, "OnlineProvider", Adapter)
    monkeypatch.setattr(bootstrap.OllamaRuntime, "ensure", lambda *_: None)
    monkeypatch.setattr(bootstrap, "mask_cloud_image", lambda _: b"masked")
    reviewed = []

    def review(parent, data, destination):
        reviewed.append((data, destination))
        return allow

    monkeypatch.setattr("rabu.desktop.selection.review_upload", review)
    window._analyze.click()
    window._goal.setText("Fix this loop, password=hidden-value")
    assert not captured
    window._start_analysis(source)
    qtbot.waitUntil(lambda: window._thread is None)
    assert reviewed == [(b"masked", window._factory.destination())]
    if not allow:
        assert not captured
        assert not Path(".data/plans/latest.json").exists()
        return
    assert captured[0].screenshot == b"masked"
    assert "Fix this loop" in captured[0].goal
    assert "hidden-value" not in captured[0].goal
    assert not window._goal.text()
    assert "Fallback used: Local / Ollama" in window._route.text()
    assert "hidden-value" not in Path(".data/plans/latest.json").read_text()
    assert window._progress.value() == 1
    assert window._progress.maximum() == 4


def test_resume_advance_and_review_history_offline(configured, qtbot):
    window = configured
    response = (
        bootstrap.ApplicationFactory(demo_mode=True)
        .create(scenario=GuidanceMode.WORKFLOW)
        .analyze()
        .response
    )
    folder = Path(".data/plans")
    DesktopPlanCache(folder).save("latest", response, 3)
    DesktopPlanCache(folder).save("latest", response)
    (folder / "invalid.json").write_text("not JSON")
    dialog = ToolsDialog(window, window._factory, "Saved plans")
    qtbot.addWidget(dialog)
    assert dialog.items.count() == 2
    row = next(i for i in range(2) if dialog.items.item(i).text().startswith("4/"))
    dialog.items.setCurrentRow(row)
    dialog.choose_plan()
    window._resume(dialog.plan_id)
    assert window._progress.value() == 4
    assert "Offline replay" in window._mode.text()
    assert "No network" in window._route.text()
    window._next.click()
    assert PlanCache(folder).load(dialog.plan_id)[1] == 4
    assert PlanCache(folder).load("latest")[1] == 0
    window._end.click()
    assert window._flow.isVisible()
    assert "mermaid" not in window._summary.text()
    history = ToolsDialog(window, window._factory, "History")
    qtbot.addWidget(history)
    assert "Last guidance position: 5" in history.details.toPlainText()
    assert "Source: offline" in history.details.toPlainText()


def test_syntax_check_does_not_execute(configured, qtbot):
    panel = ToolsDialog(configured, configured._factory, "Verify Python")
    qtbot.addWidget(panel)
    panel.editor.setPlainText("if True")
    panel.check_code()
    assert "Line 1" in panel.result_label.text()
    panel.editor.setPlainText("raise RuntimeError('never execute')")
    panel.check_code()
    assert "valid" in panel.result_label.text()


def test_demo_tools_and_empty_library(qtbot, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    window = RabuWindow(demo_mode=True)
    qtbot.addWidget(window)
    window.show()
    window._analyze.click()
    assert not window._goal.isVisible()
    assert not window._factory.choices()
    for page in ("Saved plans", "History", "Settings"):
        panel = ToolsDialog(window, window._factory, page)
        qtbot.addWidget(panel)
        assert not hasattr(panel, "items")


def test_custom_provider_is_isolated_from_configured_credentials(configured, qtbot, monkeypatch):
    factory = configured._factory
    dialog = ToolsDialog(configured, factory, "Settings")
    qtbot.addWidget(dialog)
    dialog.routes.setCurrentIndex(dialog.routes.findData("new"))
    dialog.model.setText("example")
    dialog.endpoint.setText("http://example.test/v1/chat/completions")
    dialog.apply_route()
    assert "HTTPS" in dialog.warning.text()
    assert factory.route == "auto"
    dialog.endpoint.setText("https://example.test/v1/chat/completions")
    dialog.apply_route()
    assert "key" in dialog.warning.text()
    dialog.secret.setText("temporary-value")
    dialog.apply_route()
    assert not dialog.secret.text()
    assert factory._config().fallback_endpoint is None
    assert factory._config().api_key == "temporary-value"
    assert "temporary-value" not in factory.destination()
    assert not Path(".env").exists()
    factory.use_custom("http://localhost:11434/api/chat", "local", "")
    assert factory._config().api_key is None
    assert "Local analysis only" in factory.destination()


def test_local_runtime_is_deferred_until_local_target(configured, monkeypatch):
    calls = []
    factory = configured._factory
    monkeypatch.setattr(factory.runtime, "ensure", lambda config: calls.append(config.endpoint))
    app = factory.create(source=Path("unused.png"))
    prepare = app.analysis.provider.prepare_endpoint
    prepare("https://example.test/generateContent")
    assert calls == []
    prepare("http://localhost:11434/api/chat")
    assert calls == ["http://localhost:11434/api/chat"]


def test_local_preset_without_credentials(configured, qtbot, monkeypatch):
    monkeypatch.delenv("RABU_PROVIDER_ENDPOINT")
    dialog = ToolsDialog(configured, configured._factory, "Settings")
    qtbot.addWidget(dialog)
    assert dialog.routes.currentData() == "ollama"
    dialog.apply_route()
    config = configured._factory._config()
    assert config.endpoint == "http://127.0.0.1:11434/api/chat"
    assert not config.api_key and not config.fallback_endpoint


@pytest.mark.parametrize("accept", [False, True])
def test_mask_review_defaults_to_cancel(configured, accept):
    from PySide6.QtCore import QBuffer, QIODevice, QTimer
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import QApplication, QPushButton

    from rabu.desktop.selection import review_upload

    image = QImage(100, 80, QImage.Format.Format_RGB32)
    image.fill(0xFF000000)
    stream = QBuffer()
    stream.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(stream, "PNG")

    def respond():
        modal = QApplication.activeModalWidget()
        buttons = modal.findChildren(QPushButton)
        assert [b.text() for b in buttons if b.isDefault()] == ["Cancel"]
        next(
            b for b in buttons if b.text() == ("Send reviewed image" if accept else "Cancel")
        ).click()

    QTimer.singleShot(50, respond)
    assert review_upload(configured, bytes(stream.data()), "Cloud / example.test") is accept
    assert not review_upload(configured, b"broken", "Cloud / example.test")
