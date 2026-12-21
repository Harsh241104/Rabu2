"""Small Windows corner companion for explicit, one-shot Analyze actions."""

# RabuWindow is a factory around an optional PySide6 implementation class.
# Its __new__ return annotation intentionally reflects the public factory type.
# ruff: noqa: PYI034

from __future__ import annotations

import itertools
import sqlite3
from pathlib import Path
from threading import Event
from typing import cast

from rabu.application.service import AnalysisRun, RabuApplication
from rabu.bootstrap import ApplicationFactory, FullScreenCapture
from rabu.desktop.overlay import ScreenHighlightOverlay
from rabu.domain.enums import GuidanceMode
from rabu.domain.models import HighlightTarget, Hint, RoadmapStep


def _default_image_directory() -> str:
    """Return an existing local directory so the Windows file dialog avoids virtual shell roots."""
    home = Path.home()
    for candidate in (home / "Pictures" / "Screenshots", home / "Pictures", home, Path.cwd()):
        if candidate.is_dir():
            return str(candidate)
    return ""


_COMPANION_STYLESHEET = """
QLabel, QPushButton, QLineEdit, QComboBox, QCheckBox { font-family: "Segoe UI"; }
QFrame#companionCard {
    background-color: #111e2b;
    border: 1px solid #1e4b61;
    border-radius: 18px;
}
QLabel {
    color: #e7f7ff;
    background: transparent;
}
QCheckBox { color:#e1fbf2; padding:3px; }
QLineEdit, QComboBox {
    background: #102b43; color: #e7f7ff; border: 1px solid #296078;
    padding: 8px; border-radius: 8px; selection-background-color: #17695f;
}
QLineEdit:focus, QComboBox:focus { border-color: #6fffd2; }
QProgressBar { border: none; border-radius: 3px; background: #254558; }
QProgressBar::chunk { background: #6fffd2; border-radius: 3px; }
QScrollArea, QScrollArea > QWidget > QWidget { border: none; background: transparent; }
QPushButton#toolBtn { color: #9ddedb; background: transparent; padding: 5px 4px; border: 2px solid transparent;
    border-radius: 5px; font-size: 12px; font-weight: 600; }
QPushButton#toolBtn:hover { background: #133549; color: white; }
QPushButton#toolBtn:disabled { color: #507480; }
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
    font-size: 18px;
    font-weight: 600;
}
QLabel#summaryLabel {
    color: #c6ddea;
    font-size: 13px;
}
QFrame#guidanceBox {
    background-color: transparent;
    border: none;
    border-radius: 12px;
}
QLabel#guidanceLabel {
    background: #e1fbf2; color: #102c38; border-radius: 14px; border-top-left-radius: 2px; padding: 9px;
    font-size: 15px;
}
QPushButton#nextBtn, QPushButton#primaryBtn {
    background-color: #83f1cf;
    color: #06151b;
    border: none;
    border-radius: 10px;
    padding: 10px 13px;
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
    border-color: #83f1cf;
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
    window = cast(
        QMainWindow, RabuWindow(demo_mode=demo_mode, scenario=scenario, floating=not demo_mode)
    )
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
        from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, QThread, QTimer, Signal
        from PySide6.QtGui import (
            QCloseEvent,
            QKeyEvent,
            QKeySequence,
            QMouseEvent,
            QResizeEvent,
            QScreen,
            QShowEvent,
        )
        from PySide6.QtWidgets import (
            QApplication,
            QCheckBox,
            QComboBox,
            QFileDialog,
            QFrame,
            QHBoxLayout,
            QLabel,
            QLineEdit,
            QMainWindow,
            QMessageBox,
            QProgressBar,
            QPushButton,
            QScrollArea,
            QVBoxLayout,
            QWidget,
        )

        from rabu.desktop.panels import ToolsDialog, summary_text
        from rabu.desktop.selection import RegionDialog
        from rabu.features.fird.floating import EmotionPreview, FloatingPet, Mascot
        from rabu.features.fird.home import CompanionHome
        from rabu.features.learning.planner import GateDialog

        class _Worker(QThread):
            review = Signal(object)
            preview = Signal(object)
            result: AnalysisRun | None = None
            error = ""

            def __init__(self, service: RabuApplication) -> None:
                super().__init__()
                self.service = service
                self.review_done = Event()
                self.approved = False

            def confirm(self, masked: bytes) -> bool:
                if self.isInterruptionRequested():
                    return False
                self.review.emit(masked)
                return (
                    self.review_done.wait(60)
                    and self.approved
                    and not self.isInterruptionRequested()
                )

            def run(self) -> None:
                try:
                    self.service.analysis.review_upload = self.confirm
                    self.service.stream_preview(self.preview.emit)
                    self.result = self.service.finish_analysis(plan_id="latest")
                except Exception as exc:  # noqa: BLE001 - UI boundary converts errors to status text.
                    self.error = str(exc)
                finally:
                    self.service.analysis.review_upload = None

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
                self._thread: _Worker | None = None
                self._last_source: Path | None = None
                self._drag_offset: QPoint | None = None
                self._positioned = False
                QTimer.singleShot(0, self, self._fit_content)
                self._demo_mode = demo_mode
                self._demo_welcome = demo_mode
                self._factory = ApplicationFactory(desktop=True, demo_mode=demo_mode)

                card = QFrame()
                card.setObjectName("companionCard")
                card.setStyleSheet(_COMPANION_STYLESHEET)

                header = QHBoxLayout()
                header.setContentsMargins(0, 0, 0, 0)
                brand = QPushButton("Home")
                self._home_button = brand
                brand.setAccessibleName("Open Fird Home")
                brand.clicked.connect(lambda: self._pet_action("Home"))
                brand.setObjectName("toolBtn")
                self._state_badge = QLabel("IDLE")
                self._state_badge.setObjectName("stateBadge")
                minimize_btn = QPushButton("—")
                minimize_btn.setObjectName("windowCtrl")
                minimize_btn.setFixedSize(24, 24)
                minimize_btn.setToolTip("Minimize")
                minimize_btn.setAccessibleName("Minimize Rabu")
                minimize_btn.clicked.connect(lambda: self._floating.minimize())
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

                pet_widget = Mascot(card)
                self._pet = pet_widget

                self._status = QLabel("What are you working on?")
                self._status.setObjectName("statusLabel")
                self._status.setWordWrap(True)
                self._status.setMaximumHeight(120)
                self._status.setMinimumWidth(0)
                self._status.setTextFormat(Qt.TextFormat.PlainText)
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
                self._route.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                self._route.setMinimumWidth(0)
                self._status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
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
                guidance_layout.setContentsMargins(0, 11, 0, 11)
                self._guidance = QLabel(
                    "I'll give you one hint at a time. You decide when to see the answer."
                    if demo_mode
                    else "Choose Analyze to review where your image will go. Nothing is shared until you approve."
                )
                self._guidance.setObjectName("guidanceLabel")
                self._guidance.setWordWrap(True)
                self._guidance.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                self._guidance.setAccessibleName("Current guidance")
                for label in (self._guidance, self._summary, self._status, self._mode):
                    label.setTextFormat(Qt.TextFormat.PlainText)
                guidance_layout.addWidget(self._progress)
                self._instruction_scroll = QScrollArea()
                self._instruction_scroll.setWidgetResizable(True)
                self._instruction_scroll.setWidget(self._guidance)
                self._instruction_scroll.setFixedHeight(74)
                guidance_layout.addWidget(self._instruction_scroll)

                self._analyze = QPushButton("Analyze")
                self._analyze.setObjectName("primaryBtn")
                self._capture = QPushButton("Capture this display + Analyze")
                self._quick_demo = QPushButton()
                self._quick_demo.setVisible(demo_mode)
                if demo_mode:
                    self._quick_demo.setObjectName("primaryBtn")
                    self._quick_demo.clicked.connect(self._capture_and_analyze)
                    self._analyze.setObjectName("secondaryBtn")
                    self._analyze.setText("Switch lesson")
                    self._capture.setText("Start lesson")
                    self._status.setText("Hi, I'm Fird!")
                    self._mode.setText("Your desktop study buddy")

                self._capture.setObjectName("primaryBtn" if demo_mode else "secondaryBtn")
                self._capture.setToolTip(
                    "Use local demo data"
                    if demo_mode
                    else "Share this display after local privacy checks. Select region for a smaller area."
                )
                self._region = QPushButton("Select region...")
                self._region.setObjectName("secondaryBtn")
                self._region.setAccessibleName("Select a screen region before approving analysis")
                self._region.setVisible(not demo_mode)
                self._region.clicked.connect(self._select_region)
                self._choose_button = QPushButton("Choose Image + Analyze")
                self._choose_button.setVisible(not demo_mode)
                self._choose_button.setObjectName("secondaryBtn")
                self._retry = QPushButton("Retry Last Image")
                self._retry.setObjectName("secondaryBtn")
                self._retry.hide()

                self._scenario = QComboBox()
                self._scenario.setAccessibleName("Demo scenario")
                self._scenario.addItem("Python  ·  Find the bug", GuidanceMode.BUG)
                self._scenario.addItem("Blender  ·  Animate a cube", GuidanceMode.WORKFLOW)
                self._scenario.setCurrentIndex(0 if scenario is GuidanceMode.BUG else 1)
                self._scenario.setVisible(demo_mode)
                if demo_mode:
                    self._scenario.currentIndexChanged.connect(self._update_demo_label)
                    self._update_demo_label()

                self._next = QPushButton("Next")
                self._repeat = QPushButton("Repeat")
                self._reveal = QPushButton("Reveal")
                self._confirm = QPushButton("Check step")
                self._confirm.setObjectName("secondaryBtn")
                self._confirm.clicked.connect(self._confirm_step)
                self._confirm.hide()
                self._verify_step = QPushButton("Analyze controls locally...")
                self._verify_step.setObjectName("toolBtn")
                self._verify_step.setToolTip(
                    "Look once for a visible control on this primary display. No screenshot or upload."
                )
                self._verify_step.hide()
                self._verify_step.clicked.connect(self._verify_visible_control)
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
                controls.addWidget(self._confirm)
                controls.addWidget(self._end)

                self._actions = QFrame()
                actions_layout = QVBoxLayout(self._actions)
                actions_layout.setContentsMargins(0, 0, 0, 0)
                actions_layout.setSpacing(6)
                self._roadmap = QCheckBox("Request a 10-step roadmap")
                self._roadmap.setVisible(not demo_mode)
                actions_layout.addWidget(self._goal)
                actions_layout.addWidget(self._roadmap)
                actions_layout.addWidget(self._scenario)
                actions_layout.addWidget(self._capture)
                actions_layout.addWidget(self._region)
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
                layout.addWidget(self._verify_step)
                layout.addWidget(self._quick_demo)
                layout.addWidget(self._analyze)
                layout.addWidget(self._actions)

                self._library = QPushButton("Show study tools")
                self._library.setObjectName("toolBtn")
                self._library.setCheckable(True)
                self._library.toggled.connect(self._toggle_library)
                layout.addWidget(self._library)
                tools = QHBoxLayout()
                self._tools = {}
                titles = ["Saved plans", "History", "Verify Python"]
                if not demo_mode:
                    titles.insert(0, "Study")
                for title in titles:
                    button = QPushButton(title)
                    button.setObjectName("toolBtn")
                    button.clicked.connect(lambda checked=False, name=title: self._open_tool(name))
                    self._tools[title] = button
                    button.hide()
                    tools.addWidget(button)
                layout.addLayout(tools)
                gate = QPushButton("Review planner   /   Plan and practice")
                gate.setObjectName("toolBtn")
                gate.clicked.connect(lambda: self._open_tool("Review planner"))
                self._tools["Review planner"] = gate
                gate.hide()
                layout.addWidget(gate)

                outer = QWidget()
                outer_layout = QVBoxLayout(outer)
                outer_layout.setContentsMargins(6, 6, 6, 6)
                self._viewport = QScrollArea()
                self._viewport.setFrameShape(QFrame.Shape.NoFrame)
                self._viewport.setStyleSheet(
                    "QScrollArea, QScrollArea > QWidget > QWidget {background: transparent;}"
                )
                self._viewport.setWidgetResizable(True)
                self._viewport.setWidget(card)
                self._viewport.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                outer_layout.addWidget(self._viewport)
                self._card = card
                self._floating: FloatingPet = FloatingPet(demo_mode)
                self._floating.bind_focus(lambda: self._factory.notebook)
                self._pet.quiet = self._floating.sprite.quiet
                self._pet.set_avatar(self._floating.sprite.avatar)
                self._floating.avatar_changed.connect(self._pet.set_avatar)
                self._home: CompanionHome | None = None
                self._floating.requested.connect(self._pet_action)
                outer_layout.addWidget(self._floating)
                self._floating.hide()
                self.setCentralWidget(outer)

                order = [
                    brand,
                    self._settings,
                    self._collapse,
                    minimize_btn,
                    close_btn,
                    self._next,
                    self._repeat,
                    self._reveal,
                    self._confirm,
                    self._end,
                    self._verify_step,
                    self._quick_demo,
                    self._analyze,
                    self._goal,
                    self._roadmap,
                    self._scenario,
                    self._capture,
                    self._region,
                    self._choose_button,
                    self._retry,
                    self._library,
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

                self._bindings = {
                    "Ctrl+Shift+A": self._analyze,
                    "Ctrl+Right": self._next,
                    "Ctrl+Shift+R": self._repeat,
                    "Ctrl+Shift+L": self._tools["Saved plans"],
                    "Ctrl+H": self._tools["History"],
                    "Ctrl+Shift+P": self._tools["Verify Python"],
                    "Ctrl+,": self._settings,
                }
                for control in card.findChildren(QPushButton):
                    control.installEventFilter(self)
                for key, button in self._bindings.items():
                    button.setToolTip(button.text() + " (" + key + ")")
                self._notice = QLabel("Focus complete. Take a short break.")
                self._notice.setObjectName("stateBadge")
                self._notice.hide()
                layout.insertWidget(1, self._notice)
                if floating:
                    self._switch_view(True)
                elif demo_mode:
                    self._quick_demo.setFocus()

            def eventFilter(self, watched: QObject, event: QEvent) -> bool:
                # Qt buttons otherwise consume arrow keys to move focus.
                if (
                    event.type() == QEvent.Type.KeyPress
                    and isinstance(event, QKeyEvent)
                    and event.key() == Qt.Key.Key_Right
                    and event.modifiers() == Qt.KeyboardModifier.ControlModifier
                ):
                    if not event.isAutoRepeat():
                        self._shortcut("Ctrl+Right")
                    return True
                return super().eventFilter(watched, event)

            def keyPressEvent(self, event: QKeyEvent) -> None:
                # Handle only unconsumed keys from this window. Editors and modal
                # dialogs get first refusal and no global hotkeys are registered.
                key = QKeySequence(event.keyCombination()).toString(
                    QKeySequence.SequenceFormat.PortableText
                )
                if key in self._bindings or key in ("Esc", "F1"):
                    if not event.isAutoRepeat():
                        self._shortcut(key)
                    event.accept()
                    return
                super().keyPressEvent(event)

            def _shortcut(self, key: str) -> None:
                if QApplication.activeModalWidget() or QApplication.activePopupWidget():
                    return
                if key == "F1":
                    self._pet_action("Shortcuts")
                    return
                if key == "Esc":
                    if self._thread and self._service and self._service.cancel_stream():
                        self._status.setText("Cancelling workflow...")
                        return
                    if self._actions.isVisible():
                        self._toggle_actions()
                        self._analyze.setFocus()
                    elif self._card.isVisible():
                        self._switch_view(True)
                    else:
                        self._floating.bubble.hide()
                    return
                if isinstance(self.focusWidget(), QLineEdit) and key != "Ctrl+Shift+A":
                    return
                button = self._bindings[key]
                if not button.isEnabled() or (
                    button.isHidden() and button not in self._tools.values()
                ):
                    return
                if self._floating.isVisible():
                    self._switch_view(False)
                if button is self._analyze:
                    if self._actions.isHidden():
                        self._toggle_actions()
                    (self._scenario if self._demo_mode else self._goal).setFocus()
                elif button.isVisible() or button in self._tools.values():
                    button.click()

            def _switch_view(self, compact: bool) -> None:
                anchor = self.geometry().bottomRight()
                self._viewport.setVisible(not compact)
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
                    self._floating.greet(self._pet.pose)
                else:
                    (self._quick_demo if self._quick_demo.isVisible() else self._analyze).setFocus()

            def _resume_home(self, key: str) -> None:
                self._switch_view(False)
                if self._thread is not None:
                    return
                try:
                    self._resume(key)
                except (OSError, ValueError, sqlite3.Error):
                    self._status.setText("Plan unavailable. Choose another in Saved plans.")

            def _pet_action(self, action: str) -> None:
                if action in ("Home", "Home settings"):
                    if self._thread is not None:
                        self._switch_view(False)
                        return
                    if self._home is None:
                        self._home = CompanionHome(self, self._floating, self._factory)
                        self._home.navigate.connect(self._pet_action)
                        self._home.resume.connect(self._resume_home)
                    self._home.present(
                        settings=action == "Home settings",
                        active=self._run is not None and self._end.isEnabled(),
                    )
                    return
                if action in ("Focus", "Pause"):
                    if action == "Pause":
                        self._floating.pause_focus()
                    else:
                        self._floating.toggle_study()
                    return
                if action == "Break due":
                    if self._floating.focus_topic:
                        self._floating.focus_topic = None
                        self._notice.setText("Great work! Take five minutes to recharge.")
                        gate = QApplication.activeModalWidget()
                        if isinstance(gate, GateDialog):
                            gate.refresh()
                            gate.focus.setText("Start focus")
                            gate.note.setText("Nice work! Take a five-minute break.")
                    if self._floating.tray and self._floating.tray.isVisible():
                        self._floating.tray.showMessage(
                            "Rabu", "Focus complete. Take a short break."
                        )
                    elif self._floating.isVisible():
                        self._floating.say("Time for a short break")
                    else:
                        self._notice.show()
                        self._fit_content()
                        QTimer.singleShot(8000, self._notice, self._notice.hide)
                        QTimer.singleShot(8010, self, self._fit_content)
                    return
                if action == "Preview emotions":
                    gallery = EmotionPreview(self)
                    gallery.sound_button.setChecked(
                        self._floating.sprite.sound and not self._floating.sprite.quiet
                    )
                    gallery.exec()
                    gallery.deleteLater()
                    return
                if action == "Shortcuts":
                    lines = [key + "   " + button.text() for key, button in self._bindings.items()]
                    QMessageBox.information(
                        self,
                        "Rabu shortcuts",
                        "\n".join(
                            [
                                *lines,
                                "Esc   Close actions or return to pet",
                                "Home   Dashboard from pet",
                                "Enter   Tutor from pet",
                                "Shift+F10   Pet menu",
                                "F1   Shortcuts",
                                "Tab to Reveal and press Space for hint 4.",
                            ]
                        ),
                    )
                    return
                if action == "Quiet mode":
                    self._pet.quiet = self._floating.sprite.quiet
                    self._pet.set_state(self._pet.pose)
                    return
                if action in ("130", "166", "206"):
                    self._floating.resize_pet(int(action))
                    if self._floating.prefs:
                        self._floating.prefs.setValue("size", action)
                    self._switch_view(True)
                    return
                if action == "Exit":
                    self.close()
                    return
                self._switch_view(False)
                if action == "Resume guidance":
                    if self._actions.isVisible():
                        self._toggle_actions()
                    self._next.setFocus()
                    return
                if action in ("Bug demo", "Workflow demo"):
                    if self._demo_mode and self._thread is None:
                        self._scenario.setCurrentIndex(int(action == "Workflow demo"))
                        self._capture_and_analyze()
                    return
                if action in ("Analyze options", "Roadmap", "Debug"):
                    if action == "Debug" and not self._goal.text().strip():
                        self._goal.setText("Debug with hints")
                    if action != "Analyze options":
                        self._roadmap.setChecked(action == "Roadmap")
                    if self._analyze.isEnabled() and self._actions.isHidden():
                        self._toggle_actions()
                elif action == "Open tutor" and self._pet.pose == "idle" and not self._pet.quiet:
                    self._pet.set_state("play")
                elif action in self._tools or action == "Settings":
                    self._open_tool(action)

            def _open_tool(self, page: str) -> None:
                if self._thread is not None:
                    return
                dialog: GateDialog | ToolsDialog | None = None
                try:
                    if page == "Review planner":
                        dialog = GateDialog(self, self._factory, self._floating)
                        if dialog.exec():
                            self._switch_view(True)
                            self._floating.say("One step at a time!")
                        return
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
                self._demo_welcome = False
                self._actions.hide()
                self._style_analyze(False)
                self._last_source = None
                self._service = service
                self._offline = True
                self._analysis_finished(service.run)

            def _toggle_library(self, expanded: bool) -> None:
                self._library.setText("Hide study tools" if expanded else "Show study tools")
                for button in self._tools.values():
                    button.setVisible(expanded)
                QTimer.singleShot(0, self, self._fit_content)

            def _update_demo_label(self) -> None:
                if self._demo_welcome:
                    self._guidance.setText(
                        "Can you spot the Python bug? Start with a hint. Reveal shows the full fix."
                        if self._scenario.currentData() == GuidanceMode.BUG
                        else "Animate a cube in Blender. I’ll guide you through 12 steps, one at a time."
                    )
                self._quick_demo.setText(
                    "Try a bug hint"
                    if self._scenario.currentData() == GuidanceMode.BUG
                    else "Try a guided workflow"
                )

            def _style_analyze(self, visible: bool) -> None:
                self._analyze.setText("Close actions" if visible else "Analyze")
                if self._demo_mode:
                    self._quick_demo.setVisible(self._demo_welcome and not visible)
                    self._analyze.setText(
                        "Back"
                        if visible
                        else "Switch lesson"
                        if self._demo_welcome or self._end.isEnabled()
                        else "Choose a lesson"
                    )
                    self._analyze.setObjectName(
                        "secondaryBtn"
                        if visible or self._demo_welcome or self._end.isEnabled()
                        else "primaryBtn"
                    )
                    self._analyze.style().unpolish(self._analyze)
                    self._analyze.style().polish(self._analyze)

            def _toggle_actions(self) -> None:
                visible = not self._actions.isVisible()
                self._actions.setVisible(visible)
                self._controls.setVisible(not visible and self._end.isEnabled())
                if (
                    self._run
                    and self._service
                    and self._service.uia_snapshot
                    and not self._offline
                    and not self._demo_mode
                ):
                    self._verify_step.setVisible(
                        not visible and not isinstance(self._run.current.item, Hint)
                    )
                self._guidance_box.setVisible(
                    (not visible or self._run is None) and not self._flow.isVisible()
                )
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
                self._style_analyze(visible)
                # Nested layouts settle after hidden controls leave the layout.
                QTimer.singleShot(0, self, self._fit_content)

            def _fit_content(self) -> None:
                for widget in (self._guidance_box, self._card, self.centralWidget(), self):
                    if widget is not None and (layout := widget.layout()) is not None:
                        layout.invalidate()
                        layout.activate()
                if not self._viewport.isHidden():
                    self._size_tutor(self.screen().availableGeometry())
                else:
                    self.resize(self.width(), self.sizeHint().height())

            def _size_tutor(self, area: QRect) -> None:
                # Keep the whole panel keyboard-accessible even on short displays.
                self.setFixedWidth(min(386, area.width()))
                width = max(1, self.width() - 12)
                self._card.setMinimumHeight(0)
                height = max(
                    self._card.minimumSizeHint().height(),
                    self._card.heightForWidth(width),
                    self._card.sizeHint().height(),
                )
                available = max(100, area.height() - 32)
                self._card.setMinimumHeight(height)
                self._viewport.setFixedHeight(min(height, available))
                for widget in (self.centralWidget(), self):
                    if widget is not None and (layout := widget.layout()) is not None:
                        layout.activate()
                self.resize(self.width(), min(height, available) + 12)
                if self._positioned:
                    self.move(
                        max(area.left(), min(self.x(), area.right() - self.width() + 1)),
                        max(area.top(), min(self.y(), area.bottom() - self.height() + 1)),
                    )

            def resizeEvent(self, event: QResizeEvent) -> None:
                super().resizeEvent(event)
                area = self.screen().availableGeometry()
                if self.geometry().bottom() > area.bottom():
                    self.move(self.x(), max(area.top(), area.bottom() - self.height() - 18))

            def showEvent(self, event: QShowEvent) -> None:
                super().showEvent(event)
                self._fit_content()
                if not self._positioned:
                    screen = QApplication.primaryScreen()
                    if screen is not None:
                        area = screen.availableGeometry()
                        self.adjustSize()
                        self.move(
                            area.right() - self.width() - 18,
                            area.bottom() - self.height() - 18,
                        )
                    prefs = self._floating.prefs
                    saved = prefs.value("position") if prefs else None
                    if isinstance(saved, QPoint):
                        display = QApplication.screenAt(saved)
                        if display:
                            bounds = display.availableGeometry()
                            self.move(
                                max(
                                    bounds.left(), min(saved.x(), bounds.right() - self.width() + 1)
                                ),
                                max(
                                    bounds.top(),
                                    min(saved.y(), bounds.bottom() - self.height() + 1),
                                ),
                            )
                    self._positioned = True

            def closeEvent(self, event: QCloseEvent) -> None:
                if self._thread is not None and self._thread.isRunning():
                    self._thread.requestInterruption()
                    self._thread.review_done.set()
                    if self._service:
                        self._service.cancel_stream()
                    event.ignore()
                    self.hide()
                    self._thread.finished.connect(self.close)
                    return
                if self._overlay is not None:
                    self._overlay.clear()
                if self._home:
                    self._home.close()
                self._floating.suspend_focus()
                if self._floating.tray:
                    self._floating.tray.hide()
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
                    cursor = event.globalPosition().toPoint()
                    target = cursor - self._drag_offset
                    area = (QApplication.screenAt(cursor) or self.screen()).availableGeometry()
                    self.move(
                        max(area.left(), min(target.x(), area.right() - self.width() + 1)),
                        max(area.top(), min(target.y(), area.bottom() - self.height() + 1)),
                    )
                    event.accept()

            def mouseReleaseEvent(self, event: QMouseEvent) -> None:
                if event.button() == Qt.MouseButton.LeftButton:
                    self._drag_offset = None
                    event.accept()

            def _set_pet_state(self, state: str) -> None:
                self._pet.set_state(state)
                self._state_badge.setText(state.upper())
                if self._floating.isVisible():
                    self._floating.sprite.set_state(state)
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
                self._guidance_box.show()
                self._scenario.hide()
                self._style_analyze(False)
                self._start_analysis(selected)

            def _select_region(self) -> None:
                if self._demo_mode or self._thread is not None:
                    return
                display = self.screen()
                picker = RegionDialog(display)
                self.setWindowOpacity(0)
                if self._overlay:
                    self._overlay.clear()
                approved = picker.exec()
                bounds = (
                    picker.area.x(),
                    picker.area.y(),
                    picker.area.width(),
                    picker.area.height(),
                )
                picker.deleteLater()
                if not approved or min(bounds[2:]) < 16 or display not in QApplication.screens():
                    self.setWindowOpacity(1)
                    self._region.setFocus()
                    return
                self._last_source = None
                self.setEnabled(False)

                # Let the compositor remove the picker before reading the approved rectangle.
                def submit() -> None:
                    try:
                        if self.isVisible() and display in QApplication.screens():
                            self._start_analysis(region=bounds, selected_display=display)
                    finally:
                        self.setWindowOpacity(1)
                        self.setEnabled(True)

                QTimer.singleShot(80, self, submit)

            def _capture_and_analyze(self) -> None:
                self._demo_welcome = False
                self._actions.hide()
                self._guidance_box.show()
                self._scenario.hide()
                self._style_analyze(False)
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
                if not active:
                    self._verify_step.hide()
                # Keep the action style stable while Qt drains the worker's queued signals.
                QTimer.singleShot(0, self, self._fit_content)

            def _start_analysis(
                self,
                source: Path | None = None,
                *,
                region: tuple[int, int, int, int] | None = None,
                selected_display: QScreen | None = None,
            ) -> None:
                try:
                    service = self._factory.create(
                        source=source, scenario=GuidanceMode(self._scenario.currentData())
                    )
                except (ValueError, OSError, RuntimeError) as exc:
                    self._controls.setVisible(self._end.isEnabled())
                    self._status.setText(f"Configuration error: {exc}")
                    self._settings.setFocus()
                    self._set_pet_state("error")
                    return
                if self._overlay is not None:
                    self._overlay.clear()
                self._status.setText(
                    "Loading demo" if self._demo_mode else "Analyzing approved screenshot…"
                )
                self._offline = False
                self._actions.hide()
                self._style_analyze(False)
                self._summary_scroll.hide()
                self._summary.clear()
                self._flow.hide()
                self._guidance_box.show()
                self._session_controls(False)
                self._instruction_scroll.setFixedHeight(74)
                self._progress.hide()
                self._guidance.setMinimumHeight(0)
                self._guidance.setText("Preparing guidance...")
                self._route.setText(self._factory.destination())
                self._mode.setText(
                    "Tutor Mode - Offline demo"
                    if self._demo_mode
                    else "Tutor Mode - Analysis approved"
                )
                self._set_pet_state("analyzing")
                for tool in [self._home_button, self._settings, *self._tools.values()]:
                    tool.setEnabled(False)
                self._analyze.setEnabled(False)
                self._capture.setEnabled(False)
                self._region.setEnabled(False)
                self._verify_step.hide()
                for button in (self._next, self._repeat, self._reveal):
                    button.setEnabled(False)
                self._retry.setEnabled(False)
                self._retry.hide()
                self._end.setEnabled(False)

                self._run = None
                self._service = None
                try:
                    self.repaint()
                    display = selected_display or self.screen()
                    live = ApplicationFactory.select_display(
                        service, display, primary=display == QApplication.primaryScreen()
                    )
                    if region is not None:
                        if not live:
                            raise ValueError("Region capture requires a live screen")
                        cast(FullScreenCapture, service.capture).region = region
                        service.uia_snapshot = None
                    if live and service.uia_snapshot:
                        snapshot = service.uia_snapshot

                        adapter = cast(FullScreenCapture, service.capture)

                        def remember_controls() -> tuple[()]:
                            adapter.controls = tuple(dict(item) for item in snapshot())
                            # Native labels are local targeting hints only.
                            return ()

                        service.uia_snapshot = remember_controls
                    if live and self._overlay is not None:
                        self._overlay.bind_display(display)
                    service.prepare_analysis(
                        self._goal.text() if not self._demo_mode else "",
                        roadmap=not self._demo_mode and self._roadmap.isChecked(),
                    )
                except Exception as exc:  # noqa: BLE001 - report capture errors to the user.
                    self._analysis_failed(str(exc))
                    return

                self._service = service
                self._thread = _Worker(service)
                self._thread.review.connect(self._confirm_upload)
                self._thread.preview.connect(self._preview_step)
                self._thread.finished.connect(self._clear_worker)
                self._thread.start()

            def _confirm_upload(self, data: bytes) -> None:
                from rabu.desktop.selection import review_upload

                worker = self._thread
                if worker is None or worker is not self.sender():
                    return
                try:
                    if self.isVisible() and not worker.isInterruptionRequested():
                        worker.approved = review_upload(self, data, self._factory.destination())
                finally:
                    worker.review_done.set()

            def _preview_step(self, step: RoadmapStep) -> None:
                self._status.setText("Building roadmap... Esc cancels")
                self._guidance.setText(f"Step 1 (preview): {step.title}\n{step.explanation}")
                self._instruction_scroll.verticalScrollBar().setValue(0)
                self._fit_content()

            def _clear_worker(self) -> None:
                worker, self._thread = self._thread, None
                if worker is None:
                    return
                worker.deleteLater()
                if worker.result is None:
                    self._analysis_failed(worker.error or "Analysis interrupted")
                else:
                    self._analysis_finished(worker.result)

            def _analysis_finished(self, run: AnalysisRun) -> None:
                self._confirmed: set[int] = set()
                self._run = run
                self._goal.clear()
                self._roadmap.setChecked(False)
                self._route.setText(
                    "Saved plan / No network request"
                    if self._offline
                    else self._factory.result_status()
                )
                self._status.setText(run.response.title)
                self._status.setAccessibleDescription(run.response.title)
                self._status.setToolTip(run.response.title.replace("<", "&lt;"))
                mode_name = (
                    "Simple/Bug Mode"
                    if run.response.mode.value == "bug"
                    else "Complex Workflow Mode"
                )
                source = "Offline demo" if self._demo_mode else "Screenshot approved"
                if self._offline:
                    source = "Offline replay"
                self._mode.setText(
                    (
                        "Python  ·  4 hints"
                        if run.response.mode == GuidanceMode.BUG
                        else f"Blender  ·  {len(run.response.steps)} steps"
                    )
                    if self._demo_mode and not self._offline
                    else f"Tutor Mode - {mode_name} - {source}"
                )
                for tool in [self._home_button, self._settings, *self._tools.values()]:
                    tool.setEnabled(True)
                self._analyze.setEnabled(True)
                self._capture.setEnabled(True)
                self._region.setEnabled(not self._demo_mode)
                self._retry.setEnabled(False)
                self._retry.hide()
                self._repeat.setEnabled(True)
                self._end.setEnabled(True)
                if self._demo_mode:
                    self._style_analyze(False)
                self._flow.hide()
                self._guidance_box.show()
                self._session_controls(True)
                self._summary.setStyleSheet(
                    'font:14px "Consolas"; color:#dcfff5; background:#203341; border-radius:9px; padding:9px;'
                    if self._demo_mode and run.response.mode == GuidanceMode.BUG
                    else ""
                )
                self._summary.setText(run.response.summary)
                self._summary_scroll.setFixedHeight(
                    max(30, min(110, self._summary.heightForWidth(305) + 8))
                )
                self._summary_scroll.verticalScrollBar().setValue(0)
                self._summary.setVisible(bool(run.response.summary.strip()))
                self._summary_scroll.setVisible(bool(run.response.summary.strip()))
                self._set_pet_state("guiding")
                self._render_current()
                self._next.setFocus()

            def _analysis_failed(self, message: str) -> None:
                if message in ("Workflow cancelled", "Sharing cancelled. No image sent."):
                    self._status.setText(message)
                    self._guidance.setText(
                        "Choose a lesson to start again."
                        if self._demo_mode
                        else "Choose Analyze to start again."
                    )
                elif "Invalid guidance: " in message:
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
                self._guidance.setMinimumHeight(0)
                self._instruction_scroll.setFixedHeight(92)
                self._instruction_scroll.verticalScrollBar().setValue(0)
                self.adjustSize()
                self._mode.setText("Tutor Mode - No result saved")
                for tool in [self._home_button, self._settings, *self._tools.values()]:
                    tool.setEnabled(True)
                self._analyze.setEnabled(True)
                self._capture.setEnabled(True)
                self._region.setEnabled(not self._demo_mode)
                self._set_pet_state("error")
                can_retry = self._last_source is not None and self._last_source.is_file()
                self._retry.setEnabled(can_retry)
                self._retry.setVisible(can_retry)
                self._end.setEnabled(False)

            def _end_session(self) -> None:
                if self._thread and self._service and self._service.cancel_stream():
                    return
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
                QTimer.singleShot(0, self, self._fit_content)
                self._summary.setStyleSheet("")
                self._summary.setText(summary_text(summary, include_flow=False))
                self._summary.setVisible(True)
                self._summary_scroll.show()
                self._summary_scroll.verticalScrollBar().setValue(0)
                self._status.setText("Session summary")
                self._status.setAccessibleDescription("")
                self.adjustSize()
                self._mode.setText("Saved on this device in History")
                self._end.setEnabled(False)
                self._next.setEnabled(False)
                self._repeat.setEnabled(False)
                self._reveal.setEnabled(False)
                self._set_pet_state("completed")
                if self._demo_mode:
                    self._style_analyze(False)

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
                self._confirm.setVisible(not isinstance(item, Hint))
                self._verify_step.setVisible(
                    not isinstance(item, Hint)
                    and not self._demo_mode
                    and not self._offline
                    and self._service is not None
                    and self._service.uia_snapshot is not None
                )
                checked = view.position in self._confirmed
                self._confirm.setText("Checked" if checked else "Check step")
                self._confirm.setEnabled(not checked)
                self._reveal.setVisible(isinstance(item, Hint))
                self._reveal.setEnabled(view.can_reveal)
                if view.complete:
                    self._set_pet_state("completed")
                if isinstance(item, Hint):
                    self._guidance.setText(f"Hint {item.level}: {item.title}\n{item.text}")
                    if self._overlay is not None:
                        self._overlay.show(
                            None
                            if self._offline or self._last_source
                            else self._display_target(view.target),
                            item.text,
                        )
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
                            and getattr(self._service.capture, "region", None) is None
                        ):
                            target = cast(
                                FullScreenCapture, self._service.capture
                            ).extensions_target
                        if self._service and hasattr(self._service.capture, "match"):
                            target = (
                                cast(FullScreenCapture, self._service.capture).match(step) or target
                            )
                        target = self._display_target(target)
                        self._overlay.show(
                            None if self._offline or self._last_source else target,
                            item.explanation,
                            view.position,
                        )
                        if not view.complete and self._pet.state == "guiding":
                            if target:
                                vertical = "Up" if target.y + target.height / 2 < 500 else "Down"
                                horizontal = (
                                    "Left" if target.x + target.width / 2 < 500 else "Right"
                                )
                                self._pet.direction = self._floating.sprite.direction = (
                                    vertical + horizontal
                                )
                            self._pet.set_state("point" if target else "reach")
                self._guidance.ensurePolished()
                self._guidance.setMinimumHeight(0)
                required = max(74, self._guidance.heightForWidth(295) + 12)
                self._guidance.setMinimumHeight(required)
                self._instruction_scroll.setFixedHeight(min(202, required))
                if self._floating.isVisible() and not view.complete:
                    self._floating.sprite.set_state(self._pet.pose)
                    self._floating.say(
                        f"Hint {view.position} ready"
                        if isinstance(item, Hint)
                        else f"Step {view.position} of {total} ready"
                    )
                self._repeat.setEnabled(True)
                self._fit_content()
                QTimer.singleShot(0, self, self._fit_content)

            def _verify_visible_control(self) -> None:
                if (
                    self._demo_mode
                    or self._offline
                    or not self._run
                    or not self._service
                    or not self._service.uia_snapshot
                    or self.screen() != QApplication.primaryScreen()
                ):
                    return
                from PySide6.QtWidgets import QInputDialog

                from rabu.desktop.uia import inspect_label

                prompt = QInputDialog(self)
                prompt.setWindowTitle("Check the current step locally")
                prompt.setLabelText(
                    "Which button or menu label should be visible now?\nAnalyze reads visible control labels once on the primary display. No image or network. A match alone cannot prove completion."
                )
                prompt.setOkButtonText("Analyze controls once")
                if not prompt.exec() or not prompt.textValue().strip():
                    return
                matched = inspect_label(prompt.textValue())
                self._notice.setText(
                    "Matching control found. Check the result."
                    if matched
                    else "No clear match. Check the step manually."
                )
                self._notice.show()
                self._fit_content()
                QTimer.singleShot(8000, self._notice, self._notice.hide)

            def _display_target(self, target: HighlightTarget | None) -> HighlightTarget | None:
                if self._service and hasattr(self._service.capture, "display_target"):
                    return cast(FullScreenCapture, self._service.capture).display_target(target)
                return target

            def _confirm_step(self) -> None:
                if not self._run or not self._service or isinstance(self._run.current.item, Hint):
                    return
                item = self._run.current.item
                cue = f"{item.title}\n{item.explanation}".replace("<", "\u2039").replace(
                    ">", "\u203a"
                )
                choice = QMessageBox.question(
                    self,
                    "Check this step",
                    f"Step {self._run.current.position} / {cue[:420]}\n\nWhat changed? Did it match your prediction?\nYes saves your own confirmation locally. No screen capture.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if choice == QMessageBox.StandardButton.Yes:
                    self._service.confirm_step()
                    self._confirmed.add(self._run.current.position)
                    self._confirm.setEnabled(False)
                    self._confirm.setText("Checked")
                    self._pet.set_state("guiding")
                else:
                    self._repeat_guidance()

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
