"""Synthetic local capture, targeting, keyboard and persistence regressions."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QApplication, QDialog, QInputDialog

from rabu.desktop import uia
from rabu.desktop.capture import FullScreenCapture
from rabu.desktop.selection import RegionDialog
from rabu.desktop.window import RabuWindow
from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest, HighlightTarget
from rabu.plans.cache import DesktopPlanCache, PlanCache
from rabu.privacy import windows_ocr
from rabu.privacy.redaction import redact_text
from rabu.providers.demo import DemoProvider


def test_region_has_no_capture_until_explicit_approval(qtbot):
    picker = RegionDialog(QApplication.primaryScreen())
    qtbot.addWidget(picker)
    picker.show()
    assert not picker.accept_button.isEnabled()
    qtbot.mousePress(picker, Qt.MouseButton.LeftButton, pos=QPoint(250, 280))
    qtbot.mouseRelease(picker, Qt.MouseButton.LeftButton, pos=QPoint(150, 130))
    assert picker.area == QRect(150, 130, 101, 151)
    assert picker.accept_button.isEnabled()
    qtbot.keyClick(picker, Qt.Key.Key_Escape)
    assert picker.result() == QDialog.DialogCode.Rejected


def test_region_scale_and_display_mapping(qapp):
    calls = []

    def grab(*args):
        calls.append(args)
        image = QPixmap(400, 200)
        image.setDevicePixelRatio(2)
        image.fill(Qt.GlobalColor.green)
        return image

    adapter = FullScreenCapture()
    adapter.screen = SimpleNamespace(geometry=lambda: QRect(-1000, 0, 1000, 500), grabWindow=grab)
    adapter.region = (100, 50, 200, 100)
    assert QImage.fromData(adapter.capture()).width() == 400
    assert calls == [(0, 100, 50, 200, 100)]
    assert adapter.display_target(HighlightTarget(500, 500, 500, 500)) == HighlightTarget(
        200, 200, 100, 100
    )
    adapter.region = (-1, 0, 50, 50)
    with pytest.raises(ValueError):
        adapter.capture()
    assert len(calls) == 1


@pytest.mark.parametrize("disconnect", [False, True], ids=["connected", "removed-after-approval"])
def test_region_submission_omits_all_desktop_metadata(qtbot, monkeypatch, tmp_path, disconnect):
    from rabu.application.service import RabuApplication

    monkeypatch.chdir(tmp_path)
    w = RabuWindow()
    qtbot.addWidget(w)
    w.show()
    adapter = FullScreenCapture()
    calls = []
    monkeypatch.setattr(adapter, "capture", lambda: calls.append(adapter.region) or b"fake")
    service = RabuApplication(
        adapter,
        DemoProvider(Path(__file__).parents[2] / "demo/fixtures"),
        uia_snapshot=lambda: pytest.fail("out-of-region metadata"),
    )
    monkeypatch.setattr(w._factory, "create", lambda **kw: service)

    # Keep a stable primary display while the queued submit waits for the compositor.
    # A second case removes it between approval and submit. The real picker and
    # device-pixel conversion are exercised separately above.
    # Qt can destroy its offscreen QScreen between events even when Python
    # retains a wrapper. Use a synthetic display for the full approval window.
    display = SimpleNamespace(
        availableGeometry=lambda: QRect(0, 0, 1280, 900),
        geometry=lambda: QRect(0, 0, 1280, 900),
        devicePixelRatio=lambda: 1,
    )
    bound = []
    if w._overlay is not None:
        monkeypatch.setattr(w._overlay, "bind_display", bound.append)
    screens = [display]
    monkeypatch.setattr(w, "screen", lambda: display)
    monkeypatch.setattr(QApplication, "screens", staticmethod(lambda: screens.copy()))
    monkeypatch.setattr(QApplication, "primaryScreen", staticmethod(lambda: display))
    qtbot.waitExposed(w)

    def fake_picker(self, screen):
        QDialog.__init__(self, w)
        self.area = QRect()

    monkeypatch.setattr(RegionDialog, "__init__", fake_picker)
    monkeypatch.setattr(RegionDialog, "exec", lambda self: 0)
    w._select_region()
    assert not calls and w._thread is None

    def approve(self):
        self.area = QRect(20, 20, 100, 150)
        return 1

    monkeypatch.setattr(RegionDialog, "exec", approve)
    w._select_region()
    assert not w.isEnabled() and not calls
    if disconnect:
        screens.clear()
    qtbot.waitUntil(lambda: w.isEnabled() and w._thread is None)
    if disconnect:
        assert not calls and not bound and w._run is None and w.windowOpacity() == 1
        return
    assert w._run is not None, w._status.text()
    assert adapter.screen is display
    if w._overlay is not None:
        assert bound == [display]
    assert calls == [(20, 20, 100, 150)] and service.uia_snapshot is None
    assert w.windowOpacity() == 1


def test_disconnected_screen_suppresses_target():
    def disconnected():
        raise RuntimeError("screen removed")

    adapter = FullScreenCapture()
    adapter.screen = SimpleNamespace(geometry=disconnected, devicePixelRatio=disconnected)
    adapter.region = (10, 10, 100, 100)
    assert adapter.display_target(HighlightTarget(50, 50, 100, 100)) is None
    adapter.region = None
    adapter.controls = ({"name": "Save"},)
    assert adapter.match("Save") is None


def test_targeting_rejects_duplicates_and_sensitive_labels(monkeypatch):
    bounds = (1920, 1080)

    def button(name):
        return uia._item(name, "ButtonControl", 192, 108, 384, 216, bounds)

    for name in ("password=testing", "ID 123456789", "a@example.test"):
        assert button(name) is None
    label = button("Save As")
    assert uia.match_control("Choose Save As.", (button("Save"), label), bounds) == HighlightTarget(
        100, 100, 200, 200
    )
    assert uia.match_control("Save As", (label, label), bounds) is None
    assert uia.match_control("Autosave", (button("Save"),), bounds) is None
    monkeypatch.setattr(uia, "snapshot_interactive_controls", lambda: (label,))
    assert uia.inspect_label("save as") and not uia.inspect_label("save")


def test_approved_local_check_cancelled(qtbot, monkeypatch, tmp_path):
    from rabu.application.service import RabuApplication

    monkeypatch.chdir(tmp_path)
    w = RabuWindow()
    qtbot.addWidget(w)
    from PySide6.QtWidgets import QApplication

    w.move(QApplication.primaryScreen().availableGeometry().topLeft())
    w.show()
    obj = RabuApplication(None, None, uia_snapshot=lambda: ())
    response = DemoProvider(
        Path(__file__).parents[2] / "demo/fixtures", GuidanceMode.WORKFLOW
    ).analyze(AnalysisRequest(b"demo"))
    w._service = obj
    w._run = obj.resume(response, "test", 0)
    calls = []
    monkeypatch.setattr(uia, "inspect_label", lambda label: calls.append(label) or True)
    monkeypatch.setattr(QInputDialog, "exec", lambda self: 0)
    w._verify_visible_control()
    assert calls == []

    def allow(self):
        self.setTextValue("Save")
        return 1

    monkeypatch.setattr(QInputDialog, "exec", allow)
    w._verify_visible_control()
    assert calls == ["Save"] and w._run.current.position == 1


@pytest.mark.parametrize(
    "secret",
    [
        '"api_key": "hidden phrase"',
        "client-secret = 'hidden phrase'",
        "registration number: hidden",
        "-----BEGIN PRIVATE KEY-----\nhidden\n-----END PRIVATE KEY-----",
        "student_id=hidden",
        'RABU_PROVIDER_FALLBACK_API_KEY="first hidden phrase"',
        "DB_PASSWORD='first hidden phrase'",
        "Authorization: Bearer hidden",
        "postgres://user:hidden@example.test/db",
    ],
)
def test_mask_contextual_secrets(secret):
    assert "hidden" not in redact_text(secret)
    assert redact_text("count = 12345") == "count = 12345"


def test_invalid_ocr_regions_fail_closed(qapp, monkeypatch):
    from PySide6.QtCore import QBuffer, QIODevice

    image = QImage(32, 32, QImage.Format.Format_RGB32)
    image.fill(0)
    b = QBuffer()
    b.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(b, "PNG")
    monkeypatch.setattr(
        windows_ocr.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout=b"[[0,-1]]")
    )
    with pytest.raises(ValueError, match="stopped"):
        windows_ocr.mask_cloud_image(bytes(b.data()))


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


def test_small_screen_and_hidden_tool_shortcuts(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(demo_mode=True)
    qtbot.addWidget(w)
    w.show()
    w._shortcut("Ctrl+Shift+A")
    qtbot.wait(30)
    w._size_tutor(QRect(0, 0, 385, 320))
    assert w.height() <= 320 and w.width() <= 385
    assert w._viewport.verticalScrollBar().maximum() > 0
    w._shortcut("Esc")
    calls = []
    monkeypatch.setattr(w, "_open_tool", calls.append)
    w._shortcut("Ctrl+H")
    assert calls == ["History"]


@pytest.mark.parametrize("scenario", list(GuidanceMode))
def test_keyboard_only_walkthrough(qtbot, tmp_path, monkeypatch, scenario):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(demo_mode=True, scenario=scenario, floating=True)
    qtbot.addWidget(w)
    w.show()
    w.activateWindow()
    w._floating.setFocus()
    qtbot.waitUntil(w.isActiveWindow)

    def key(k, mod=Qt.KeyboardModifier.NoModifier):
        qtbot.keyClick(w.focusWidget(), k, mod)

    def tab_to(widget):
        for _ in range(32):
            if w.focusWidget() == widget:
                return
            key(Qt.Key.Key_Tab)
        pytest.fail("Control unreachable by keyboard")

    key(Qt.Key.Key_Return)
    tab_to(w._analyze)
    key(Qt.Key.Key_Space)
    assert w._thread is None
    tab_to(w._capture)
    key(Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: w._thread is None and w._run is not None)
    tab_to(w._next)
    for _ in range(22):
        key(Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier)
    if scenario == GuidanceMode.BUG:
        assert w._run.current.position == 3
        tab_to(w._reveal)
        key(Qt.Key.Key_Space)
        assert w._run.current.position == 4
    else:
        assert w._run.current.complete
    tab_to(w._end)
    key(Qt.Key.Key_Space)
    assert w._summary.isVisible()


def test_windows_ocr_split_labels_and_empty_result():
    """Replay the separate OCR text blocks seen on Windows, without a screen."""
    import os
    import subprocess

    if os.name != "nt":
        pytest.skip("Windows PowerShell")
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    rules = windows_ocr._OCR[windows_ocr._OCR.index("if (!$result") :]
    fixture = """
    $ErrorActionPreference = 'Stop'
    function New-TestLine($text,$y) {
        @{Text=$text; Words=@(@{BoundingRect=@{Y=$y;Height=12}})}
    }
    $result=@{Text='synthetic';Lines=@(
        (New-TestLine 'student ID' 10)
        (New-TestLine 'candidate ID' 40)
        (New-TestLine 'counter' 70)
        (New-TestLine 'SYNTHETICDATA' 10)
        (New-TestLine '= SYNTHETICDATA' 40)
    )}
    """

    def run(script):
        return subprocess.run(
            [str(shell), "-NoProfile", "-NonInteractive", "-Command", script + rules],
            check=False,
            capture_output=True,
            timeout=12,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    masked = run(fixture)
    assert masked.returncode == 0
    assert json.loads(masked.stdout) == [[10, 12], [40, 12]]
    assert run(fixture + "$result.Text = ''\n").returncode != 0
