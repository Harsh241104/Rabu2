"""Local companion checks. No external requests or screen capture."""

from PySide6.QtWidgets import QMessageBox

from rabu.bootstrap import ApplicationFactory
from rabu.domain.enums import GuidanceMode
from rabu.features.learning.tutor import RabuWindow


def test_confirmation_is_explicit(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(demo_mode=True, scenario=GuidanceMode.WORKFLOW)
    qtbot.addWidget(w)
    w.show()
    w._analyze.click()
    w._capture.click()
    qtbot.waitUntil(lambda: w._run is not None and w._thread is None)
    assert w._confirm.isVisible()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    w._confirm.click()
    assert not w._confirmed
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    w._confirm.click()
    assert w._confirmed == {1} and w._run.current.position == 1
    w._end.click()
    assert "Steps you confirmed: 1" in w._summary.text()


def test_display_selection_without_capture():
    from types import SimpleNamespace

    from rabu.desktop.capture import DemoCapture, FullScreenCapture

    display = object()
    service = SimpleNamespace(capture=FullScreenCapture(), uia_snapshot=object())
    assert ApplicationFactory.select_display(service, display, primary=False)
    assert service.capture.screen is display and service.uia_snapshot is None
    service.capture = DemoCapture(b"demo")
    assert not ApplicationFactory.select_display(service, display, primary=False)
    assert service.capture.calls == 0
