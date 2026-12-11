"""Small Windows corner companion for explicit, one-shot Analyze actions."""

# RabuWindow is a factory around an optional PySide6 implementation class.
# Its __new__ return annotation intentionally reflects the public factory type.
# ruff: noqa: PYI034

from __future__ import annotations

from pathlib import Path
from typing import cast

from rabu.app import AnalysisRun, DemoApplication
from rabu.config import ProviderConfig, load_environment
from rabu.desktop.capture import ApprovedFileCapture, DemoCapture, FullScreenCapture, ScreenCapture
from rabu.desktop.overlay import ScreenHighlightOverlay
from rabu.desktop.pet import PetDisplay, create_pet_widget
from rabu.desktop.uia import snapshot_interactive_controls
from rabu.domain.enums import GuidanceMode
from rabu.guidance.bug_mode import BugGuidanceSession
from rabu.plans.cache import PlanCache
from rabu.providers.demo import DemoProvider
from rabu.providers.ollama import OllamaRuntime, OllamaStartupError
from rabu.providers.online import OnlineProvider
from rabu.storage.repository import SessionRepository


def _default_image_directory() -> str:
    """Return an existing local directory so the Windows file dialog avoids virtual shell roots."""
    home = Path.home()
    for candidate in (home / "Pictures" / "Screenshots", home / "Pictures", home, Path.cwd()):
        if candidate.is_dir():
            return str(candidate)
    return ""


class _PreparedCapture:
    """Pass a screenshot path captured on the GUI thread into the analysis worker."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def capture(self) -> Path:
        return self._path


_COMPANION_STYLESHEET = """
QFrame#companionCard {
    background-color: #081228;
    border: 1px solid #1e4b61;
    border-radius: 18px;
}
QLabel {
    color: #e7f7ff;
    background: transparent;
}
QLabel#brandLabel {
    color: #6fffd2;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#stateBadge {
    color: #9ffff0;
    background-color: #0d2637;
    border: 1px solid #245066;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 10px;
    font-weight: 700;
}
QLabel#statusLabel {
    color: #9ffff0;
    font-size: 12px;
    font-weight: 600;
}
QLabel#summaryLabel {
    color: #b7d8e6;
    font-size: 11px;
}
QFrame#guidanceBox {
    background-color: #0d2637;
    border: 1px solid #234c61;
    border-radius: 12px;
}
QLabel#guidanceLabel {
    color: #e7f7ff;
    font-size: 13px;
}
QPushButton#primaryBtn {
    background-color: #19d9a5;
    color: #06151b;
    border: none;
    border-radius: 10px;
    padding: 9px 14px;
    font-weight: 700;
    font-size: 12px;
}
QPushButton#primaryBtn:hover {
    background-color: #34f0bc;
}
QPushButton#primaryBtn:disabled {
    background-color: #126d56;
    color: #06151b;
}
QPushButton#secondaryBtn {
    background-color: #0d2637;
    color: #e7f7ff;
    border: 1px solid #2c5366;
    border-radius: 9px;
    padding: 7px 10px;
    font-weight: 600;
    font-size: 12px;
}
QPushButton#secondaryBtn:hover {
    border-color: #19d9a5;
    color: #6fffd2;
}
QPushButton#secondaryBtn:disabled {
    color: #5b7887;
    border-color: #1a3747;
}
QPushButton#windowCtrl {
    background-color: transparent;
    color: #8bb4c7;
    border: none;
    border-radius: 6px;
    font-weight: 700;
    font-size: 13px;
}
QPushButton#windowCtrl:hover {
    background-color: #123247;
    color: #e7f7ff;
}
"""


def launch_desktop(
    *, demo_mode: bool = False, scenario: GuidanceMode = GuidanceMode.BUG
) -> int:
    """Launch the optional PySide6 shell and return its exit code."""
    from PySide6.QtWidgets import QApplication, QMainWindow

    app = QApplication.instance() or QApplication([])
    window = cast(QMainWindow, RabuWindow(demo_mode=demo_mode, scenario=scenario))
    window.show()
    return app.exec()


class RabuWindow:
    """Factory kept behind the optional PySide6 import boundary."""

    def __new__(
        cls,
        *,
        demo_mode: bool = False,
        scenario: GuidanceMode = GuidanceMode.BUG,
    ) -> RabuWindow:
        from PySide6.QtCore import QObject, QPoint, Qt, QThread, Signal
        from PySide6.QtGui import QCloseEvent, QMouseEvent, QShowEvent
        from PySide6.QtWidgets import (
            QApplication,
            QComboBox,
            QFileDialog,
            QFrame,
            QHBoxLayout,
            QLabel,
            QMainWindow,
            QPushButton,
            QVBoxLayout,
            QWidget,
        )

        class _Worker(QObject):
            finished = Signal(object)
            failed = Signal(str)

            def __init__(self, service: DemoApplication) -> None:
                super().__init__()
                self.service = service

            def run(self) -> None:
                try:
                    self.finished.emit(self.service.analyze(plan_id="latest"))
                except Exception as exc:  # noqa: BLE001 - UI boundary converts errors to status text.
                    self.failed.emit(str(exc))

        class _Window(QMainWindow):
            def __init__(self) -> None:
                super().__init__()
                self.setWindowTitle("Rabu - privacy-first guidance")
                self.setWindowFlags(
                    Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                )
                self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
                self.setFixedWidth(344)

                self._overlay = ScreenHighlightOverlay() if ScreenHighlightOverlay is not None else None
                self._run: AnalysisRun | None = None
                self._service: DemoApplication | None = None
                self._thread: QThread | None = None
                self._worker: QObject | None = None
                self._last_source: Path | None = None
                self._drag_offset: QPoint | None = None
                self._positioned = False
                self._demo_mode = demo_mode
                self._ollama = OllamaRuntime()
                if not demo_mode:
                    try:
                        load_environment()
                        self._ollama.ensure(ProviderConfig.from_environment())
                    except (ValueError, OllamaStartupError):
                        # Configuration errors are shown when the user starts Analyze.
                        pass

                card = QFrame()
                card.setObjectName("companionCard")
                card.setStyleSheet(_COMPANION_STYLESHEET)

                header = QHBoxLayout()
                header.setContentsMargins(0, 0, 0, 0)
                brand = QLabel("RABU • TUTOR")
                brand.setObjectName("brandLabel")
                self._state_badge = QLabel("IDLE")
                self._state_badge.setObjectName("stateBadge")
                minimize_btn = QPushButton("—")
                minimize_btn.setObjectName("windowCtrl")
                minimize_btn.setFixedSize(24, 24)
                minimize_btn.setToolTip("Minimize")
                minimize_btn.clicked.connect(self.showMinimized)
                close_btn = QPushButton("×")
                close_btn.setObjectName("windowCtrl")
                close_btn.setFixedSize(24, 24)
                close_btn.setToolTip("Close")
                close_btn.clicked.connect(self.close)
                header.addWidget(brand)
                header.addStretch(1)
                header.addWidget(self._state_badge)
                header.addWidget(minimize_btn)
                header.addWidget(close_btn)

                pet_widget = cast(QWidget, create_pet_widget(card))
                self._pet = cast(PetDisplay, pet_widget)

                self._status = QLabel("Ready — Analyze requires your approval.")
                self._status.setObjectName("statusLabel")
                self._status.setWordWrap(True)
                self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)

                self._mode = QLabel("Tutor Mode - No screenshot shared")
                self._mode.setObjectName("summaryLabel")
                self._mode.setAlignment(Qt.AlignmentFlag.AlignCenter)

                self._summary = QLabel("")
                self._summary.setObjectName("summaryLabel")
                self._summary.setWordWrap(True)
                self._summary.hide()

                guidance_box = QFrame()
                guidance_box.setObjectName("guidanceBox")
                guidance_layout = QVBoxLayout(guidance_box)
                guidance_layout.setContentsMargins(12, 10, 12, 10)
                self._guidance = QLabel("Approve a screenshot to begin.")
                self._guidance.setObjectName("guidanceLabel")
                self._guidance.setWordWrap(True)
                guidance_layout.addWidget(self._guidance)

                self._analyze = QPushButton("Analyze")
                self._analyze.setObjectName("primaryBtn")
                self._capture = QPushButton("Capture Screen + Analyze")
                self._capture.setObjectName("secondaryBtn")
                self._choose_button = QPushButton("Choose Image File")
                self._choose_button.setObjectName("secondaryBtn")
                self._retry = QPushButton("Retry Last Image")
                self._retry.setObjectName("secondaryBtn")
                self._retry.hide()

                self._scenario = QComboBox()
                self._scenario.addItem("Simple/Bug demo", GuidanceMode.BUG)
                self._scenario.addItem("Complex Workflow demo", GuidanceMode.WORKFLOW)
                self._scenario.setCurrentIndex(0 if scenario is GuidanceMode.BUG else 1)
                self._scenario.setVisible(demo_mode)

                self._next = QPushButton("Next")
                self._repeat = QPushButton("Repeat")
                self._reveal = QPushButton("Reveal")
                self._end = QPushButton("End Session")
                for button in (self._retry, self._next, self._repeat, self._reveal, self._end):
                    button.setObjectName("secondaryBtn")
                    button.setEnabled(False)

                controls = QHBoxLayout()
                controls.setSpacing(6)
                controls.addWidget(self._next)
                controls.addWidget(self._repeat)
                controls.addWidget(self._reveal)
                controls.addWidget(self._end)

                self._actions = QFrame()
                actions_layout = QVBoxLayout(self._actions)
                actions_layout.setContentsMargins(0, 0, 0, 0)
                actions_layout.setSpacing(6)
                actions_layout.addWidget(self._capture)
                actions_layout.addWidget(self._scenario)
                actions_layout.addWidget(self._choose_button)
                actions_layout.addWidget(self._retry)
                actions_layout.addLayout(controls)
                self._actions.hide()

                layout = QVBoxLayout(card)
                layout.setContentsMargins(14, 12, 14, 14)
                layout.setSpacing(8)
                layout.addLayout(header)
                layout.addWidget(pet_widget, alignment=Qt.AlignmentFlag.AlignHCenter)
                layout.addWidget(self._status)
                layout.addWidget(self._mode)
                layout.addWidget(self._summary)
                layout.addWidget(guidance_box)
                layout.addWidget(self._analyze)
                layout.addWidget(self._actions)

                outer = QWidget()
                outer_layout = QVBoxLayout(outer)
                outer_layout.setContentsMargins(6, 6, 6, 6)
                outer_layout.addWidget(card)
                self.setCentralWidget(outer)

                self._analyze.clicked.connect(self._toggle_actions)
                self._capture.clicked.connect(self._capture_and_analyze)
                self._choose_button.clicked.connect(self._choose_and_analyze)
                self._retry.clicked.connect(self._retry_analysis)
                self._next.clicked.connect(self._next_guidance)
                self._repeat.clicked.connect(self._repeat_guidance)
                self._reveal.clicked.connect(self._reveal_guidance)
                self._end.clicked.connect(self._end_session)

            def _toggle_actions(self) -> None:
                visible = not self._actions.isVisible()
                self._actions.setVisible(visible)
                if self._demo_mode:
                    self._scenario.setVisible(visible)
                self._analyze.setText("Close actions" if visible else "Analyze")

            def showEvent(self, event: QShowEvent) -> None:
                super().showEvent(event)
                if not self._positioned:
                    screen = QApplication.primaryScreen()
                    if screen is not None:
                        area = screen.availableGeometry()
                        self.adjustSize()
                        self.move(
                            area.right() - self.width() - 18,
                            area.bottom() - self.height() - 18,
                        )
                    self._positioned = True

            def closeEvent(self, event: QCloseEvent) -> None:
                if self._overlay is not None:
                    self._overlay.clear()
                self._ollama.stop()
                event.accept()

            def mousePressEvent(self, event: QMouseEvent) -> None:
                if event.button() == Qt.MouseButton.LeftButton:
                    self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                    event.accept()

            def mouseMoveEvent(self, event: QMouseEvent) -> None:
                if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
                    self.move(event.globalPosition().toPoint() - self._drag_offset)
                    event.accept()

            def mouseReleaseEvent(self, event: QMouseEvent) -> None:
                if event.button() == Qt.MouseButton.LeftButton:
                    self._drag_offset = None
                    event.accept()

            def _set_pet_state(self, state: str) -> None:
                self._pet.set_state(state)
                self._state_badge.setText(state.upper())

            def _choose_and_analyze(self) -> None:
                source, _ = QFileDialog.getOpenFileName(
                    self,
                    "Choose the screenshot to analyze",
                    _default_image_directory(),
                    "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)",
                )
                if not source:
                    self._status.setText("No local image selected — Analyze was not started.")
                    return
                selected = Path(source)
                if not selected.is_file():
                    self._status.setText("Selected item is not a readable local image file.")
                    self._set_pet_state("error")
                    return
                self._last_source = selected
                self._actions.hide()
                self._scenario.hide()
                self._analyze.setText("Analyze")
                self._start_analysis(ApprovedFileCapture(selected))

            def _capture_and_analyze(self) -> None:
                self._actions.hide()
                self._scenario.hide()
                self._analyze.setText("Analyze")
                if self._demo_mode:
                    selected = GuidanceMode(str(self._scenario.currentData()))
                    fixture_name = "bug_case.json" if selected is GuidanceMode.BUG else "workflow_case.json"
                    fixture_dir = Path(__file__).parents[3] / "demo" / "fixtures"
                    self._start_analysis(
                        DemoCapture((fixture_dir / fixture_name).read_bytes()),
                        DemoProvider(fixture_dir, selected),
                    )
                else:
                    self._start_analysis(FullScreenCapture())

            def _retry_analysis(self) -> None:
                if self._last_source is not None and self._last_source.is_file():
                    self._start_analysis(ApprovedFileCapture(self._last_source))
                else:
                    self._status.setText("The previously approved screenshot is unavailable.")
                    self._retry.setEnabled(False)
                    self._retry.hide()
                    self._set_pet_state("error")

            def _start_analysis(
                self, capture: ScreenCapture, provider: OnlineProvider | DemoProvider | None = None
            ) -> None:
                if provider is None:
                    try:
                        config = ProviderConfig.from_environment()
                        self._ollama.ensure(config)
                        provider = OnlineProvider(config)
                    except (ValueError, OSError, OllamaStartupError) as exc:
                        self._status.setText(f"Configuration error: {exc}")
                        self._set_pet_state("error")
                        return
                if self._overlay is not None:
                    self._overlay.clear()
                self._status.setText("Analyzing approved screenshot…")
                self._set_pet_state("analyzing")
                self._analyze.setEnabled(False)
                self._capture.setEnabled(False)
                self._retry.setEnabled(False)
                self._retry.hide()
                self._end.setEnabled(False)

                captured_path: Path | None = None
                try:
                    captured_path = capture.capture()
                    uia_controls = () if self._demo_mode else snapshot_interactive_controls()
                except Exception as exc:  # noqa: BLE001 - UI boundary reports safe text.
                    if captured_path is not None:
                        captured_path.unlink(missing_ok=True)
                    self._analysis_failed(str(exc))
                    return

                service = DemoApplication(
                    _PreparedCapture(captured_path),
                    provider,
                    cache=PlanCache(Path(".data") / "plans"),
                    uia_snapshot=lambda: uia_controls,
                    sessions=SessionRepository(Path(".data") / "sessions.sqlite3"),
                )
                self._service = service
                self._thread = QThread(self)
                self._worker = _Worker(service)
                self._worker.moveToThread(self._thread)
                self._thread.started.connect(self._worker.run)
                self._worker.finished.connect(self._analysis_finished)
                self._worker.failed.connect(self._analysis_failed)
                self._worker.finished.connect(self._thread.quit)
                self._worker.failed.connect(self._thread.quit)
                self._worker.finished.connect(self._worker.deleteLater)
                self._worker.failed.connect(self._worker.deleteLater)
                self._thread.finished.connect(self._thread.deleteLater)
                self._thread.finished.connect(self._clear_worker)
                self._thread.start()

            def _clear_worker(self) -> None:
                self._worker = None
                self._thread = None

            def _analysis_finished(self, run: AnalysisRun) -> None:
                self._run = run
                self._status.setText(run.response.title)
                mode_name = (
                    "Simple/Bug Mode"
                    if run.response.mode.value == "bug"
                    else "Complex Workflow Mode"
                )
                self._mode.setText(f"Tutor Mode - {mode_name} - Screenshot approved")
                self._analyze.setEnabled(True)
                self._capture.setEnabled(True)
                self._retry.setEnabled(False)
                self._retry.hide()
                self._repeat.setEnabled(True)
                self._end.setEnabled(True)
                self._summary.setText(run.response.summary)
                self._summary.setVisible(bool(run.response.summary.strip()))
                self._set_pet_state("guiding")
                self._render_current()

            def _analysis_failed(self, message: str) -> None:
                self._status.setText(f"Analysis failed: {message}")
                self._mode.setText("Tutor Mode - No result saved")
                self._analyze.setEnabled(True)
                self._capture.setEnabled(True)
                self._set_pet_state("error")
                can_retry = self._last_source is not None and self._last_source.is_file()
                self._retry.setEnabled(can_retry)
                self._retry.setVisible(can_retry)
                self._end.setEnabled(False)

            def _end_session(self) -> None:
                if self._service is None or self._run is None:
                    return
                try:
                    summary = self._service.end_session()
                except (KeyError, RuntimeError) as exc:
                    self._status.setText(f"Session could not be ended: {exc}")
                    return
                self._summary.setText(summary)
                self._summary.setVisible(True)
                self._status.setText("Session ended locally")
                self._mode.setText("Tutor Mode - Summary saved locally")
                self._end.setEnabled(False)
                self._next.setEnabled(False)
                self._repeat.setEnabled(False)
                self._reveal.setEnabled(False)
                self._set_pet_state("completed")

            def _render_current(self) -> None:
                if self._run is None:
                    return
                session = self._run.session
                if isinstance(session, BugGuidanceSession):
                    current = session.current_hint
                    self._guidance.setText(f"Hint {current.level}: {current.title}\n{current.text}")
                    self._next.setEnabled(session.level < 3)
                    self._reveal.setEnabled(session.level < 4)
                    if session.level == 4:
                        self._set_pet_state("completed")
                    if self._overlay is not None:
                        self._overlay.show(self._run.response.highlight_target, current.text)
                else:
                    step = session.current_step
                    ignored = ", ".join(session.ignored_features)
                    extra = f"\nIgnoring: {ignored}" if ignored else ""
                    self._guidance.setText(
                        f"Step {session.step_number} of {session.total_steps}: "
                        f"{step.title}\n{step.explanation}{extra}"
                    )
                    self._next.setEnabled(not session.is_complete)
                    self._reveal.setEnabled(False)
                    if session.is_complete:
                        self._set_pet_state("completed")
                    if self._overlay is not None:
                        self._overlay.show(session.highlight_target, step.explanation, session.step_number)
                self._repeat.setEnabled(True)

            def _next_guidance(self) -> None:
                if self._run is not None:
                    self._set_pet_state("guiding")
                    if hasattr(self._run.session, "next_hint"):
                        self._run.session.next_hint()
                    else:
                        self._run.session.next_step()
                    self._render_current()

            def _repeat_guidance(self) -> None:
                if self._run is not None:
                    self._run.session.repeat()
                    self._set_pet_state("waiting")
                    self._render_current()

            def _reveal_guidance(self) -> None:
                if self._run is not None and hasattr(self._run.session, "reveal_full_resolution"):
                    self._run.session.reveal_full_resolution()
                    self._render_current()

        return cast(RabuWindow, _Window())
