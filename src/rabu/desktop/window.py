"""Small Windows desktop shell for the explicit Analyze workflow."""

from __future__ import annotations

from pathlib import Path

from rabu.app import DemoApplication, AnalysisRun
from rabu.config import ProviderConfig
from rabu.desktop.capture import ApprovedFileCapture
from rabu.plans.cache import PlanCache
from rabu.providers.online import OnlineProvider


def launch_desktop() -> int:
    """Launch the optional PySide6 shell and return its exit code."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    window = RabuWindow()
    window.show()
    return app.exec()


class RabuWindow:
    """PySide6 UI kept behind an optional dependency boundary."""

    def __new__(cls) -> "RabuWindow":
        from PySide6.QtCore import QObject, QThread, Signal
        from PySide6.QtWidgets import (
            QFileDialog,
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
                    self.finished.emit(self.service.analyze())
                except Exception as exc:  # noqa: BLE001 - UI boundary converts errors to status text.
                    self.failed.emit(str(exc))

        class _Window(QMainWindow):
            def __init__(self) -> None:
                super().__init__()
                self.setWindowTitle("Rabu — privacy-first guidance")
                self.setMinimumSize(420, 300)
                self._run: AnalysisRun | None = None
                self._thread: QThread | None = None
                self._worker: QObject | None = None
                self._status = QLabel("Ready — choose an image, then Analyze.")
                self._guidance = QLabel("No screenshot has been approved.")
                self._guidance.setWordWrap(True)
                self._analyze = QPushButton("Choose screenshot and Analyze")
                self._next = QPushButton("Next")
                self._repeat = QPushButton("Repeat")
                self._reveal = QPushButton("Reveal full resolution")
                for button in (self._next, self._repeat, self._reveal):
                    button.setEnabled(False)
                layout = QVBoxLayout()
                layout.addWidget(QLabel("Rabu Tutor Mode"))
                layout.addWidget(self._status)
                layout.addWidget(self._guidance)
                layout.addWidget(self._analyze)
                layout.addWidget(self._next)
                layout.addWidget(self._repeat)
                layout.addWidget(self._reveal)
                container = QWidget()
                container.setLayout(layout)
                self.setCentralWidget(container)
                self._analyze.clicked.connect(self._choose_and_analyze)
                self._next.clicked.connect(self._next_guidance)
                self._repeat.clicked.connect(self._repeat_guidance)
                self._reveal.clicked.connect(self._reveal_guidance)

            def _choose_and_analyze(self) -> None:
                source, _ = QFileDialog.getOpenFileName(
                    self, "Choose the screenshot to analyze", "", "Images (*.png *.jpg *.jpeg *.bmp);;All files (*)"
                )
                if not source:
                    return
                try:
                    provider = OnlineProvider(ProviderConfig.from_environment())
                except (ValueError, OSError) as exc:
                    self._status.setText(f"Configuration error: {exc}")
                    return
                service = DemoApplication(
                    ApprovedFileCapture(Path(source)),
                    provider,
                )
                service.analysis.cache = PlanCache(Path(".data") / "plans")
                self._status.setText("Analyzing approved screenshot…")
                self._analyze.setEnabled(False)
                self._thread = QThread(self)
                self._worker = _Worker(service)
                self._worker.moveToThread(self._thread)
                self._thread.started.connect(self._worker.run)  # type: ignore[attr-defined]
                self._worker.finished.connect(self._analysis_finished)  # type: ignore[attr-defined]
                self._worker.failed.connect(self._analysis_failed)  # type: ignore[attr-defined]
                self._worker.finished.connect(self._thread.quit)  # type: ignore[attr-defined]
                self._worker.failed.connect(self._thread.quit)  # type: ignore[attr-defined]
                self._thread.finished.connect(self._thread.deleteLater)
                self._thread.start()

            def _analysis_finished(self, run: AnalysisRun) -> None:
                self._run = run
                self._status.setText(f"Ready: {run.response.title}")
                self._analyze.setEnabled(True)
                for button in (self._next, self._repeat, self._reveal):
                    button.setEnabled(True)
                self._render_current()

            def _analysis_failed(self, message: str) -> None:
                self._status.setText(f"Analysis failed: {message}")
                self._analyze.setEnabled(True)

            def _render_current(self) -> None:
                if self._run is None:
                    return
                session = self._run.session
                current = session.current_hint if hasattr(session, "current_hint") else session.current_step
                self._guidance.setText(getattr(current, "text", getattr(current, "explanation", "")))

            def _next_guidance(self) -> None:
                if self._run is not None:
                    self._run = AnalysisRun(self._run.response, self._run.session)
                    self._run.session.next_hint() if hasattr(self._run.session, "next_hint") else self._run.session.next_step()
                    self._render_current()

            def _repeat_guidance(self) -> None:
                if self._run is not None:
                    self._run.session.repeat()
                    self._render_current()

            def _reveal_guidance(self) -> None:
                if self._run is not None and hasattr(self._run.session, "reveal_full_resolution"):
                    self._run.session.reveal_full_resolution()
                    self._render_current()

        return _Window()
