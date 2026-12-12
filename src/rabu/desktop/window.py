"""Small Windows corner companion for explicit, one-shot Analyze actions."""

# RabuWindow is a factory around an optional PySide6 implementation class.
# Its __new__ return annotation intentionally reflects the public factory type.
# ruff: noqa: PYI034

from __future__ import annotations

import itertools
from pathlib import Path
from typing import cast

from rabu.application.service import AnalysisRun, RabuApplication
from rabu.bootstrap import ApplicationFactory
from rabu.desktop.overlay import ScreenHighlightOverlay
from rabu.desktop.pet import PetDisplay, create_pet_widget
from rabu.domain.enums import GuidanceMode
from rabu.domain.models import Hint


def _default_image_directory() -> str:
    """Return an existing local directory so the Windows file dialog avoids virtual shell roots."""
    home = Path.home()
    for candidate in (home / "Pictures" / "Screenshots", home / "Pictures", home, Path.cwd()):
        if candidate.is_dir():
            return str(candidate)
    return ""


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
QLineEdit, QComboBox {
    background: #102b43; color: #e7f7ff; border: 1px solid #296078;
    padding: 8px; border-radius: 8px; selection-background-color: #17695f;
}
QLineEdit:focus, QComboBox:focus { border-color: #6fffd2; }
QProgressBar { border: none; border-radius: 3px; background: #254558; }
QProgressBar::chunk { background: #6fffd2; border-radius: 3px; }
QScrollArea, QScrollArea > QWidget > QWidget { border: none; background: transparent; }
QPushButton#toolBtn { color: #9ddedb; background: transparent; padding: 5px 4px;
    border-radius: 5px; font-size: 12px; font-weight: 600; }
QPushButton#toolBtn:hover { background: #133549; color: white; }
QPushButton#toolBtn:disabled { color: #507480; }
QLabel#brandLabel {
    color: #6fffd2;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#stateBadge {
    color: #9ffff0;
    background-color: #0d2637;
    border: 1px solid #245066;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 700;
}
QLabel#statusLabel {
    color: #f0f8ff;
    font-size: 15px;
    font-weight: 600;
}
QLabel#summaryLabel {
    color: #b7d8e6;
    font-size: 12px;
}
QFrame#guidanceBox {
    background-color: #0d2637;
    border: 1px solid #234c61;
    border-radius: 12px;
}
QLabel#guidanceLabel {
    color: #e7f7ff;
    font-size: 14px;
}
QPushButton#nextBtn, QPushButton#primaryBtn {
    background-color: #19d9a5;
    color: #06151b;
    border: none;
    border-radius: 10px;
    padding: 9px 14px;
    font-weight: 700;
    font-size: 12px;
}
QPushButton#nextBtn:hover, QPushButton#primaryBtn:hover {
    background-color: #34f0bc;
}
QPushButton#nextBtn:disabled, QPushButton#primaryBtn:disabled {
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
    font-size: 14px;
}
QPushButton#windowCtrl:hover {
    background-color: #123247;
    color: #e7f7ff;
}
QPushButton#windowCtrl:focus, QPushButton#toolBtn:focus, QPushButton#secondaryBtn:focus,
QPushButton#primaryBtn:focus, QPushButton#nextBtn:focus {
    border: 2px solid #ffce82;
}
QScrollBar:vertical { width: 9px; background: transparent; }
QScrollBar::handle:vertical { background: #497689; border-radius: 4px; min-height: 18px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""


def launch_desktop(*, demo_mode: bool = False, scenario: GuidanceMode = GuidanceMode.BUG) -> int:
    """Launch the optional PySide6 shell and return its exit code."""
    from PySide6.QtWidgets import QApplication, QMainWindow

    app = QApplication.instance() or QApplication([])
    window = cast(QMainWindow, RabuWindow(demo_mode=demo_mode, scenario=scenario, floating=True))
    window.show()
    return app.exec()


class RabuWindow:
    """Factory kept behind the optional PySide6 import boundary."""

    def __new__(
        cls,
        *,
        demo_mode: bool = False,
        scenario: GuidanceMode = GuidanceMode.BUG,
        floating: bool = False,
    ) -> RabuWindow:
        from PySide6.QtCore import QObject, QPoint, Qt, QThread, QTimer, Signal
        from PySide6.QtGui import QCloseEvent, QMouseEvent, QShowEvent
        from PySide6.QtWidgets import (
            QApplication,
            QComboBox,
            QFileDialog,
            QFrame,
            QHBoxLayout,
            QLabel,
            QLineEdit,
            QMainWindow,
            QProgressBar,
            QPushButton,
            QScrollArea,
            QVBoxLayout,
            QWidget,
        )

        from rabu.desktop.floating import FloatingPet
        from rabu.desktop.panels import ToolsDialog, summary_text

        class _Worker(QObject):
            finished = Signal(object)
            failed = Signal(str)

            def __init__(self, service: RabuApplication) -> None:
                super().__init__()
                self.service = service

            def run(self) -> None:
                try:
                    self.finished.emit(self.service.finish_analysis(plan_id="latest"))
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
                self.setFixedWidth(386)

                self._overlay = (
                    ScreenHighlightOverlay() if ScreenHighlightOverlay is not None else None
                )
                self._run: AnalysisRun | None = None
                self._service: RabuApplication | None = None
                self._thread: QThread | None = None
                self._worker: QObject | None = None
                self._last_source: Path | None = None
                self._drag_offset: QPoint | None = None
                self._positioned = False
                self._demo_mode = demo_mode
                self._factory = ApplicationFactory(desktop=True, demo_mode=demo_mode)

                card = QFrame()
                card.setObjectName("companionCard")
                card.setStyleSheet(_COMPANION_STYLESHEET)

                header = QHBoxLayout()
                header.setContentsMargins(0, 0, 0, 0)
                brand = QLabel("Rabu  /  Tutor")
                brand.setObjectName("brandLabel")
                self._state_badge = QLabel("IDLE")
                self._state_badge.setObjectName("stateBadge")
                minimize_btn = QPushButton("—")
                minimize_btn.setObjectName("windowCtrl")
                minimize_btn.setFixedSize(24, 24)
                minimize_btn.setToolTip("Minimize")
                minimize_btn.setAccessibleName("Minimize Rabu")
                minimize_btn.clicked.connect(self.showMinimized)
                close_btn = QPushButton("×")
                close_btn.setObjectName("windowCtrl")
                close_btn.setFixedSize(24, 24)
                close_btn.setToolTip("Close")
                close_btn.setAccessibleName("Close Rabu")
                close_btn.clicked.connect(self.close)
                header.addWidget(brand)
                header.addStretch(1)
                header.addWidget(self._state_badge)
                self._settings = QPushButton("Settings")
                self._settings.setObjectName("toolBtn")
                self._settings.clicked.connect(lambda: self._open_tool("Settings"))
                header.addWidget(self._settings)
                self._collapse = QPushButton("Pet")
                self._collapse.setObjectName("toolBtn")
                self._collapse.setAccessibleName("Return to floating pet")
                self._collapse.clicked.connect(lambda: self._switch_view(True))
                header.addWidget(self._collapse)
                header.addWidget(minimize_btn)
                header.addWidget(close_btn)

                pet_widget = cast(QWidget, create_pet_widget(card))
                self._pet = cast(PetDisplay, pet_widget)

                self._status = QLabel("What are you working on?")
                self._status.setObjectName("statusLabel")
                self._status.setWordWrap(True)
                self._status.setMaximumHeight(60)
                self._status.setAlignment(
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                )

                self._mode = QLabel("No screenshot shared")
                self._mode.setWordWrap(True)
                self._mode.setObjectName("summaryLabel")
                self._mode.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

                self._summary = QLabel("")
                self._summary.setObjectName("summaryLabel")
                self._summary.setWordWrap(True)
                self._summary.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
                self._summary.hide()

                self._route = QLabel(self._factory.destination())
                self._route.setObjectName("summaryLabel")
                self._route.setWordWrap(True)
                self._route.setTextFormat(Qt.TextFormat.PlainText)
                self._route.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self._goal = QLineEdit()
                self._goal.setMaxLength(500)
                self._goal.setPlaceholderText("What do you want to achieve? (optional)")
                self._goal.setAccessibleName("Task for the provider")
                self._goal.setClearButtonEnabled(True)
                self._goal.setVisible(not demo_mode)
                self._progress = QProgressBar()
                self._progress.setFixedHeight(6)
                self._progress.setTextVisible(False)
                self._progress.hide()
                self._offline = False
                guidance_box = QFrame()
                self._guidance_box = guidance_box
                guidance_box.setObjectName("guidanceBox")
                guidance_layout = QVBoxLayout(guidance_box)
                guidance_layout.setContentsMargins(12, 10, 12, 10)
                self._guidance = QLabel(
                    "Choose Analyze to capture your screen or select an image. You decide what to share."
                )
                self._guidance.setObjectName("guidanceLabel")
                self._guidance.setWordWrap(True)
                for label in (self._guidance, self._summary, self._status, self._mode):
                    label.setTextFormat(Qt.TextFormat.PlainText)
                guidance_layout.addWidget(self._progress)
                self._instruction_scroll = QScrollArea()
                self._instruction_scroll.setWidgetResizable(True)
                self._instruction_scroll.setWidget(self._guidance)
                self._instruction_scroll.setFixedHeight(48)
                guidance_layout.addWidget(self._instruction_scroll)

                self._analyze = QPushButton("Analyze")
                self._analyze.setObjectName("primaryBtn")
                self._capture = QPushButton("Capture Screen + Analyze")
                if demo_mode:
                    self._capture.setText("Run selected demo")
                    self._status.setText("Offline demo ready")
                    self._mode.setText("No capture or network needed")
                    self._guidance.setText("Choose Analyze to try a bug hint or a guided workflow.")
                self._capture.setObjectName("secondaryBtn")
                self._choose_button = QPushButton("Choose Image + Analyze")
                self._choose_button.setVisible(not demo_mode)
                self._choose_button.setObjectName("secondaryBtn")
                self._retry = QPushButton("Retry Last Image")
                self._retry.setObjectName("secondaryBtn")
                self._retry.hide()

                self._scenario = QComboBox()
                self._scenario.setAccessibleName("Demo scenario")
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

                self._next.setObjectName("nextBtn")
                self._controls = QFrame()
                self._controls.hide()
                controls = QHBoxLayout(self._controls)
                controls.setContentsMargins(0, 0, 0, 0)
                controls.setSpacing(6)
                controls.addWidget(self._next)
                controls.addWidget(self._repeat)
                controls.addWidget(self._reveal)
                controls.addWidget(self._end)

                self._actions = QFrame()
                actions_layout = QVBoxLayout(self._actions)
                actions_layout.setContentsMargins(0, 0, 0, 0)
                actions_layout.setSpacing(6)
                actions_layout.addWidget(self._goal)
                actions_layout.addWidget(self._scenario)
                actions_layout.addWidget(self._capture)
                actions_layout.addWidget(self._choose_button)
                actions_layout.addWidget(self._retry)

                self._actions.hide()

                layout = QVBoxLayout(card)
                layout.setContentsMargins(14, 12, 14, 14)
                layout.setSpacing(8)
                layout.addLayout(header)
                intro = QHBoxLayout()
                intro.addWidget(pet_widget)
                context = QVBoxLayout()
                context.setSpacing(4)
                context.addStretch()
                context.addWidget(self._status)
                context.addWidget(self._mode)
                context.addStretch()
                intro.addLayout(context, 1)
                layout.addLayout(intro)
                layout.addWidget(self._route)
                self._summary_scroll = QScrollArea()
                self._summary_scroll.setWidgetResizable(True)
                self._summary_scroll.setWidget(self._summary)
                self._summary_scroll.setFixedHeight(90)
                self._summary_scroll.hide()
                layout.addWidget(self._summary_scroll)
                self._flow = QFrame()
                flow = QHBoxLayout(self._flow)
                flow.setContentsMargins(0, 3, 0, 3)
                flow.setSpacing(4)
                for index, title in enumerate(("Analyze", "Guidance", "Practice", "Summary")):
                    if index:
                        flow.addWidget(QLabel("\u2192"))
                    node = QLabel(title)
                    node.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    node.setStyleSheet(
                        "color:#9ffff0; background:#103244; padding:6px 3px; border-radius:6px; font-size:11px;"
                    )
                    flow.addWidget(node, 1)
                self._flow.hide()
                layout.addWidget(self._flow)
                layout.addWidget(guidance_box)
                layout.addWidget(self._controls)
                layout.addWidget(self._analyze)
                layout.addWidget(self._actions)

                tools = QHBoxLayout()
                self._tools = {}
                for title in ("Saved plans", "History", "Verify Python"):
                    button = QPushButton(title)
                    button.setObjectName("toolBtn")
                    button.clicked.connect(lambda checked=False, name=title: self._open_tool(name))
                    self._tools[title] = button
                    tools.addWidget(button)
                layout.addLayout(tools)

                outer = QWidget()
                outer_layout = QVBoxLayout(outer)
                outer_layout.setContentsMargins(6, 6, 6, 6)
                outer_layout.addWidget(card)
                self._card = card
                self._floating = FloatingPet()
                self._floating.requested.connect(self._pet_action)
                outer_layout.addWidget(self._floating)
                self._floating.hide()
                self.setCentralWidget(outer)

                order = [
                    self._settings,
                    self._collapse,
                    minimize_btn,
                    close_btn,
                    self._next,
                    self._repeat,
                    self._reveal,
                    self._end,
                    self._analyze,
                    self._goal,
                    self._scenario,
                    self._capture,
                    self._choose_button,
                    self._retry,
                    *self._tools.values(),
                ]
                for before, after in itertools.pairwise(order):
                    QWidget.setTabOrder(before, after)
                self._analyze.clicked.connect(self._toggle_actions)
                self._capture.clicked.connect(self._capture_and_analyze)
                self._choose_button.clicked.connect(self._choose_and_analyze)
                self._retry.clicked.connect(self._retry_analysis)
                self._next.clicked.connect(self._next_guidance)
                self._repeat.clicked.connect(self._repeat_guidance)
                self._reveal.clicked.connect(self._reveal_guidance)
                self._end.clicked.connect(self._end_session)

                if floating:
                    self._switch_view(True)

            def _switch_view(self, compact: bool) -> None:
                anchor = self.geometry().bottomRight()
                self._card.setVisible(not compact)
                self._floating.setVisible(compact)
                self.setFixedWidth(self._floating.width() + 12 if compact else 386)
                self._fit_content()
                if self._positioned:
                    area = self.screen().availableGeometry()
                    self.move(
                        max(area.left(), min(anchor.x(), area.right()) - self.width() + 1),
                        max(area.top(), min(anchor.y(), area.bottom()) - self.height() + 1),
                    )
                if compact:
                    self._floating.setFocus()
                    self._floating.say(
                        "Hi, I'm Rabu! Click to open"
                        if self._run is None
                        else "Click to resume guidance"
                    )
                else:
                    self._analyze.setFocus()

            def _pet_action(self, action: str) -> None:
                if action == "Exit":
                    self.close()
                    return
                self._switch_view(False)
                if action == "Analyze options":
                    if self._analyze.isEnabled() and self._actions.isHidden():
                        self._toggle_actions()
                elif action != "Open tutor":
                    self._open_tool(action)

            def _open_tool(self, page: str) -> None:
                if self._thread is not None:
                    return
                dialog = None
                try:
                    dialog = ToolsDialog(self, self._factory, page)
                    if dialog.exec():
                        if dialog.plan_id:
                            self._resume(dialog.plan_id)
                        else:
                            self._route.setText(self._factory.destination())
                except (ValueError, KeyError, TypeError, OSError, RuntimeError):
                    self._status.setText("Unable to open this local item.")
                finally:
                    if dialog is not None:
                        dialog.deleteLater()

            def _resume(self, key: str) -> None:
                service = self._factory.resume(key)
                if service.run is None:
                    return
                self._actions.hide()
                self._analyze.setText("Analyze")
                self._last_source = None
                self._service = service
                self._offline = True
                self._analysis_finished(service.run)

            def _toggle_actions(self) -> None:
                visible = not self._actions.isVisible()
                self._actions.setVisible(visible)
                if not visible and self._run is not None:
                    self._route.setText(
                        "Saved plan / No network request"
                        if self._offline
                        else self._factory.result_status()
                    )
                if visible:
                    self._route.setText(self._factory.destination())
                    self._summary_scroll.hide()
                    if not self._demo_mode:
                        self._goal.setFocus()
                else:
                    self._summary_scroll.setVisible(bool(self._summary.text()))
                if self._demo_mode:
                    self._scenario.setVisible(visible)
                    if visible:
                        self._scenario.setFocus()
                self._analyze.setText("Close actions" if visible else "Analyze")
                # Nested layouts settle after hidden controls leave the layout.
                QTimer.singleShot(0, self, self._fit_content)

            def _fit_content(self) -> None:
                self.centralWidget().layout().activate()
                self.layout().activate()
                self.adjustSize()

            def resizeEvent(self, event) -> None:
                super().resizeEvent(event)
                area = self.screen().availableGeometry()
                if self.geometry().bottom() > area.bottom():
                    self.move(self.x(), max(area.top(), area.bottom() - self.height() - 18))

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
                if self._thread is not None and self._thread.isRunning():
                    event.ignore()
                    self.hide()
                    self._thread.finished.connect(self.close)
                    return
                if self._overlay is not None:
                    self._overlay.clear()
                self._factory.close()
                event.accept()

            def mousePressEvent(self, event: QMouseEvent) -> None:
                if event.button() == Qt.MouseButton.LeftButton:
                    self._drag_offset = (
                        event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                    )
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
                if self._floating.isVisible():
                    self._floating.say(
                        {
                            "analyzing": "Preparing guidance...",
                            "guiding": "Your guidance is ready",
                            "error": "Open tutor to try again",
                            "completed": "Session complete",
                        }.get(state, "Click to open tutor")
                    )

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
                self._start_analysis(selected)

            def _capture_and_analyze(self) -> None:
                self._actions.hide()
                self._scenario.hide()
                self._analyze.setText("Analyze")
                self._last_source = None
                self._start_analysis()

            def _retry_analysis(self) -> None:
                if self._last_source is not None and self._last_source.is_file():
                    self._start_analysis(self._last_source)
                else:
                    self._status.setText("The previously approved screenshot is unavailable.")
                    self._retry.setEnabled(False)
                    self._retry.hide()
                    self._set_pet_state("error")

            def _session_controls(self, active: bool) -> None:
                self._controls.setVisible(active)
                self._analyze.setObjectName("secondaryBtn" if active else "primaryBtn")
                self._analyze.style().unpolish(self._analyze)
                self._analyze.style().polish(self._analyze)
                QTimer.singleShot(0, self, self._fit_content)

            def _start_analysis(self, source: Path | None = None) -> None:
                try:
                    service = self._factory.create(
                        source=source, scenario=GuidanceMode(self._scenario.currentData())
                    )
                except (ValueError, OSError, RuntimeError) as exc:
                    self._status.setText(f"Configuration error: {exc}")
                    self._set_pet_state("error")
                    return
                if self._overlay is not None:
                    self._overlay.clear()
                self._status.setText(
                    "Loading demo" if self._demo_mode else "Analyzing approved screenshot…"
                )
                self._offline = False
                self._actions.hide()
                self._analyze.setText("Analyze")
                self._summary_scroll.hide()
                self._summary.clear()
                self._flow.hide()
                self._guidance_box.show()
                self._session_controls(False)
                self._instruction_scroll.setFixedHeight(48)
                self._progress.hide()
                self._guidance.setText("Preparing guidance...")
                self._route.setText(self._factory.destination())
                self._mode.setText(
                    "Tutor Mode - Offline demo"
                    if self._demo_mode
                    else "Tutor Mode - Analysis approved"
                )
                self._set_pet_state("analyzing")
                for tool in [self._settings, *self._tools.values()]:
                    tool.setEnabled(False)
                self._analyze.setEnabled(False)
                self._capture.setEnabled(False)
                for button in (self._next, self._repeat, self._reveal):
                    button.setEnabled(False)
                self._retry.setEnabled(False)
                self._retry.hide()
                self._end.setEnabled(False)

                self._run = None
                self._service = None
                try:
                    self.repaint()
                    service.prepare_analysis(self._goal.text() if not self._demo_mode else "")
                except Exception as exc:  # noqa: BLE001 - report capture errors to the user.
                    self._analysis_failed(str(exc))
                    return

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
                self._goal.clear()
                self._route.setText(
                    "Saved plan / No network request"
                    if self._offline
                    else self._factory.result_status()
                )
                self._status.setText(run.response.title)
                mode_name = (
                    "Simple/Bug Mode"
                    if run.response.mode.value == "bug"
                    else "Complex Workflow Mode"
                )
                source = "Offline demo" if self._demo_mode else "Screenshot approved"
                if self._offline:
                    source = "Offline replay"
                self._mode.setText(f"Tutor Mode - {mode_name} - {source}")
                for tool in [self._settings, *self._tools.values()]:
                    tool.setEnabled(True)
                self._analyze.setEnabled(True)
                self._capture.setEnabled(True)
                self._retry.setEnabled(False)
                self._retry.hide()
                self._repeat.setEnabled(True)
                self._end.setEnabled(True)
                self._flow.hide()
                self._guidance_box.show()
                self._session_controls(True)
                self._summary.setText(run.response.summary)
                self._summary_scroll.setFixedHeight(
                    max(30, min(74, self._summary.heightForWidth(305) + 8))
                )
                self._summary_scroll.verticalScrollBar().setValue(0)
                self._summary.setVisible(bool(run.response.summary.strip()))
                self._summary_scroll.setVisible(bool(run.response.summary.strip()))
                self._set_pet_state("guiding")
                self._render_current()

            def _analysis_failed(self, message: str) -> None:
                if "Invalid guidance: " in message:
                    reason = message.rsplit("Invalid guidance: ", 1)[1].split(" | ", 1)[0]
                    self._status.setText("The provider returned incomplete guidance.")
                    self._guidance.setText(
                        f"{reason}\nChoose Analyze and describe the specific task, or resume a saved plan."
                    )
                else:
                    self._status.setText(f"Analysis failed: {message}")
                    self._guidance.setText(
                        "Check the provider settings or resume a saved plan offline."
                    )
                self._instruction_scroll.setFixedHeight(92)
                self._instruction_scroll.verticalScrollBar().setValue(0)
                self.adjustSize()
                self._mode.setText("Tutor Mode - No result saved")
                for tool in [self._settings, *self._tools.values()]:
                    tool.setEnabled(True)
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
                if self._overlay is not None:
                    self._overlay.clear()
                self._session_controls(False)
                self._guidance_box.hide()
                self._flow.show()
                self._summary_scroll.setFixedHeight(164)
                self._summary.setText(summary_text(summary, include_flow=False))
                self._summary.setVisible(True)
                self._summary_scroll.show()
                self._summary_scroll.verticalScrollBar().setValue(0)
                self._status.setText("Session ended locally")
                self.adjustSize()
                self._mode.setText("Tutor Mode - Summary saved locally")
                self._end.setEnabled(False)
                self._next.setEnabled(False)
                self._repeat.setEnabled(False)
                self._reveal.setEnabled(False)
                self._set_pet_state("completed")

            def _render_current(self) -> None:
                if self._run is None:
                    return
                view = self._run.current
                item = view.item
                total = view.total_steps or 4
                self._progress.setRange(0, total)
                self._progress.setValue(view.position)
                self._progress.setAccessibleName(f"Progress {view.position} of {total}")
                self._progress.show()
                self._instruction_scroll.verticalScrollBar().setValue(0)
                self._next.setEnabled(view.can_advance)
                self._reveal.setVisible(isinstance(item, Hint))
                self._reveal.setEnabled(view.can_reveal)
                if view.complete:
                    self._set_pet_state("completed")
                if isinstance(item, Hint):
                    self._guidance.setText(f"Hint {item.level}: {item.title}\n{item.text}")
                    if self._overlay is not None:
                        self._overlay.show(view.target, item.text)
                else:
                    extra = "\nIgnoring: " + ", ".join(view.ignored) if view.ignored else ""
                    self._guidance.setText(
                        f"Step {view.position} of {view.total_steps}: "
                        f"{item.title}\n{item.explanation}{extra}"
                    )
                    if self._overlay is not None:
                        target = view.target
                        task = self._run.response.title.casefold()
                        step = (item.title + " " + item.explanation).casefold()
                        if (
                            self._service is not None
                            and hasattr(self._service.capture, "extensions_target")
                            and (
                                "visual studio code" in task
                                or "vs code" in task
                                or "vscode" in task
                            )
                            and "extensions" in step
                            and ("icon" in step or "four squares" in step)
                        ):
                            target = self._service.capture.extensions_target
                        self._overlay.show(target, item.explanation, view.position)
                self._instruction_scroll.setFixedHeight(
                    max(68, min(126, self._guidance.heightForWidth(300) + 8))
                )
                self._repeat.setEnabled(True)
                self.adjustSize()

            def _next_guidance(self) -> None:
                if self._service is not None and self._run is not None:
                    self._service.next()
                    self._set_pet_state("guiding")
                    self._render_current()

            def _repeat_guidance(self) -> None:
                if self._service is not None and self._run is not None:
                    self._service.repeat()
                    self._set_pet_state("waiting")
                    self._render_current()

            def _reveal_guidance(self) -> None:
                if self._service is not None and self._run is not None:
                    self._service.reveal()
                    self._render_current()

        return cast(RabuWindow, _Window())
