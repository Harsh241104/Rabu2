"""Guard the application boundary and one-shot capture lifecycle."""

import ast
from pathlib import Path

import pytest

from rabu.application.service import RabuApplication
from rabu.desktop.capture import DemoCapture
from rabu.privacy.consent import AnalyzeConsent, ConsentManager
from rabu.providers.demo import DemoProvider

ROOT = Path(__file__).parents[2]
PACKAGE = ROOT / "src/rabu"


def imports(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
        if isinstance(node, ast.Import):
            yield from (item.name for item in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                from importlib.util import resolve_name

                package = ".".join(path.parent.relative_to(PACKAGE.parent).parts)
                module = resolve_name("." * node.level + (node.module or ""), package)
            else:
                module = node.module
            for item in node.names:
                yield f"{module}.{item.name}"


@pytest.mark.parametrize(
    "layer,allowed",
    [
        ("domain", ("domain",)),
        ("features/learning/guidance", ("domain", "features.learning.guidance")),
        ("features/history", ("domain", "features.history")),
        (
            "application",
            (
                "application",
                "domain",
                "features.learning.guidance",
                "features.history",
                "privacy.consent",
                "privacy.redaction",
            ),
        ),
        (
            "features/learning/tutor.py",
            (
                "application",
                "domain",
                "bootstrap",
                "features.fird.pet",
                "features.fird.floating",
                "features.fird.home",
                "desktop.overlay",
                "desktop.selection",
                "desktop.uia",
                "desktop.panels",
                "features.learning.planner",
            ),
        ),
        (
            "features/fird/home.py",
            ("bootstrap", "features.fird.floating", "features.learning.exam"),
        ),
        ("features/fird/avatars.py", ("desktop.ASSET_DIR",)),
        (
            "features/fird/floating.py",
            ("features.reminders.store", "features.fird.avatars", "desktop.ASSET_DIR"),
        ),
        (
            "desktop/panels.py",
            ("bootstrap", "features.copilot.dialog", "features.fird.avatars", "desktop.style"),
        ),
        ("features/copilot/dialog.py", ("features.copilot.patch_engine", "desktop.style")),
        ("features/learning/planner.py", ("bootstrap", "desktop.style")),
        ("features/learning/notebook.py", ("features.learning.focus",)),
        ("features/learning/exam.py", ()),
        ("features/learning/focus.py", ()),
        ("__main__.py", ("bootstrap", "domain", "features.learning.tutor")),
    ],
)
def test_dependencies_point_inward(layer, allowed):
    base = PACKAGE / layer
    assert base.exists(), layer
    for path in [base] if base.is_file() else base.rglob("*.py"):
        for module in imports(path):
            if module.startswith("rabu."):
                assert any(
                    module == "rabu." + name or module.startswith(f"rabu.{name}.")
                    for name in allowed
                ), (path, module)
            if layer in {"domain", "application", "features/learning/guidance", "features/history"}:
                assert module.split(".")[0] not in {"PySide6", "sqlite3", "urllib", "subprocess"}, (
                    path
                )


def test_unknown_provider_cannot_skip_masking():
    class Unknown:
        def analyze(self, request):
            pytest.fail("An unmasked request reached an undeclared provider")

    with pytest.raises(ValueError, match="masking adapter"):
        RabuApplication(DemoCapture(b"raw"), Unknown()).analyze()


def test_consent_is_bound_to_one_issued_receipt():
    manager = ConsentManager()
    issued = manager.approve_analyze()
    for invalid in (AnalyzeConsent(), ConsentManager().approve_analyze()):
        with pytest.raises(PermissionError):
            manager.consume(invalid)
    manager.consume(issued)
    with pytest.raises(PermissionError):
        manager.consume(issued)


def test_approval_precedes_capture_and_failure_consumes_input(tmp_path, monkeypatch):
    events = []
    path = tmp_path / "capture"
    provider = DemoProvider(ROOT / "demo/fixtures")

    class Consent(ConsentManager):
        def consume(self, receipt):
            super().consume(receipt)
            events.append("approved")

    class Capture:
        def capture(self):
            events.append("captured")
            path.write_bytes(b"fixture")
            return path

    clock = [100]
    monkeypatch.setattr("rabu.application.service.monotonic", lambda: clock[0])
    app = RabuApplication(Capture(), provider, consent=Consent())
    app.prepare_analysis()
    assert events == ["approved", "captured"]
    assert not path.exists()
    clock[0] += 16
    with pytest.raises(PermissionError, match="expired"):
        app.finish_analysis()
    with pytest.raises(PermissionError, match="fresh"):
        app.finish_analysis()
    assert provider.calls == 0
    app.analyze()
    with pytest.raises(PermissionError):
        app.finish_analysis()
    assert provider.calls == 1


def test_connected_factory_masks_before_provider_and_replays_without_capture(monkeypatch, tmp_path):
    from rabu import bootstrap

    observed = []
    demo = DemoProvider(ROOT / "demo/fixtures")

    class Remote:
        requires_cloud_mask = True

        def analyze(self, request):
            observed.append(request.screenshot)
            return demo.analyze(request)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://example.test/analyze")
    monkeypatch.setenv("RABU_PROVIDER_API_KEY", "test-only")
    monkeypatch.delenv("RABU_PROVIDER_FALLBACK_ENDPOINT", raising=False)
    monkeypatch.setattr(bootstrap, "OnlineProvider", lambda config: Remote())
    monkeypatch.setattr(bootstrap, "mask_cloud_image", lambda data: b"masked")
    monkeypatch.setattr(
        bootstrap, "snapshot_interactive_controls", lambda: pytest.fail("UI capture")
    )
    source = tmp_path / "approved.png"
    source.write_bytes(b"synthetic input")
    factory = bootstrap.ApplicationFactory(desktop=True)
    try:
        app = factory.create(source=source)
        app.analyze(plan_id="approved")
        app.next()
        assert bootstrap.replay("approved").current.position == 2
        assert observed == [b"masked"]
        assert source.read_bytes() == b"synthetic input"
    finally:
        factory.close()


@pytest.mark.parametrize("failure", ["", "encode", "ocr", "expired"])
def test_live_capture_stays_in_memory(qapp, monkeypatch, tmp_path, failure):
    from types import SimpleNamespace

    from PySide6.QtCore import QBuffer
    from PySide6.QtGui import QImage

    from rabu.application import service
    from rabu.desktop import capture

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("tempfile.NamedTemporaryFile", lambda **kw: pytest.fail("disk"))
    monkeypatch.setattr(capture, "extensions_icon", lambda image: None)
    clock = [0]
    monkeypatch.setattr(service, "monotonic", lambda: clock[0])
    events = []

    class Consent(ConsentManager):
        def consume(self, receipt):
            super().consume(receipt)
            events.append("consent")

    def save(device, fmt):
        assert isinstance(device, QBuffer)
        events.append("capture")
        image = QImage(2, 2, QImage.Format.Format_RGB32)
        image.fill(0)
        return failure != "encode" and image.save(device, fmt)

    def mask(data):
        assert data.startswith(b"\x89PNG")
        events.append("ocr")
        if failure == "ocr":
            raise ValueError("OCR failed")
        return b"masked"

    class Remote:
        requires_cloud_mask = True

        def analyze(self, request):
            assert request.screenshot == b"masked"
            events.append("submit")
            return DemoProvider(ROOT / "demo/fixtures").analyze(request)

    live = capture.FullScreenCapture()
    live.screen = SimpleNamespace(
        grabWindow=lambda _: SimpleNamespace(isNull=lambda: False, save=save)
    )
    app = service.AnalysisService(Remote(), Consent(), None, None, mask)
    if failure == "encode":
        with pytest.raises(RuntimeError, match="encoded"):
            app.prepare(live, None)
    else:
        app.prepare(live, None)
        if failure:
            clock[0] = 15 if failure == "expired" else 1
            with pytest.raises(PermissionError if failure == "expired" else ValueError):
                app.finish(None)
        else:
            app.finish(None)
    with pytest.raises(PermissionError):
        app.finish(None)
    assert events == ["consent", "capture"] + (
        ["ocr"] if failure == "ocr" else [] if failure else ["ocr", "submit"]
    )
    assert not list(tmp_path.iterdir())
