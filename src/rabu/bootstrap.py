"""Composition root for the CLI and Windows desktop."""

import sys
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlparse

if TYPE_CHECKING:
    from PySide6.QtGui import QScreen
from functools import cached_property
from uuid import uuid4

from rabu.application.service import AnalysisRun, RabuApplication
from rabu.config import ProviderConfig, is_local_endpoint, load_environment
from rabu.desktop.capture import ApprovedFileCapture, DemoCapture, FullScreenCapture
from rabu.desktop.uia import snapshot_interactive_controls
from rabu.domain.enums import GuidanceMode
from rabu.domain.sessions import SessionRecord
from rabu.guidance.engine import GuidanceEngine
from rabu.plans.cache import DesktopPlanCache, PlanCache
from rabu.plans.gate import Notebook
from rabu.plans.study import CHAPTERS, fetch_chapter
from rabu.privacy.windows_ocr import mask_cloud_image
from rabu.providers.demo import DemoProvider
from rabu.providers.ollama import OllamaRuntime, OllamaStartupError
from rabu.providers.online import OnlineProvider, ProviderError
from rabu.storage.repository import SessionRepository
from rabu.summary.renderer import render_summary
from rabu.verification.python_checks import verify_python_source


def replay(plan_id: str) -> AnalysisRun:
    response, progress = PlanCache(Path(".data/plans")).load(plan_id)
    return AnalysisRun(response, GuidanceEngine().start(response, progress))


class ApplicationFactory:
    """Keep runtime ownership outside the UI, including Ollama shutdown."""

    def __init__(self, *, desktop: bool = False, demo_mode: bool = False) -> None:
        self.desktop = desktop
        self.demo_mode = demo_mode
        self.runtime = OllamaRuntime()
        self.route = "auto"
        self._custom: ProviderConfig | None = None
        self._active: OnlineProvider | None = None
        if not demo_mode:
            load_environment()

    def chapters(self) -> dict[str, str]:
        return {} if self.demo_mode else CHAPTERS.copy()

    def study(self, chapter: str) -> str:
        if chapter not in self.chapters():
            raise ValueError("Choose an available chapter")
        plan = fetch_chapter(chapter)
        key = "study-" + uuid4().hex
        PlanCache(Path(".data/plans")).save(key, plan)
        return key

    def use_custom(self, endpoint: str, model: str, key: str) -> None:
        """Use a fresh credential only for the exact endpoint supplied by the user."""
        if self.demo_mode:
            raise ValueError("Provider settings are unavailable in demo mode.")
        endpoint = endpoint.strip()
        model = model.strip()
        try:
            parsed = urlparse(endpoint)
            valid = bool(parsed.hostname) and parsed.port != 0
        except ValueError:
            valid = False
        if (
            not valid
            or parsed.username is not None
            or parsed.query
            or parsed.fragment
            or any(c.isspace() for c in endpoint)
            or "\\" in endpoint
            or not endpoint.isascii()
        ):
            raise ValueError("Enter a complete URL without credentials, query or fragment.")
        local = is_local_endpoint(endpoint)
        if parsed.scheme != "https" and not (local and parsed.scheme == "http"):
            raise ValueError("Remote providers require HTTPS.")
        if not local and not key.strip():
            raise ValueError("Enter a key for this cloud provider.")
        path = parsed.path.lower().rstrip("/")
        if path.endswith(("/chat/completions", "/api/chat")):
            if not model:
                raise ValueError("Enter a model name for chat endpoints.")
        elif not path.endswith(":generatecontent"):
            raise ValueError("Use a chat/completions, api/chat or :generateContent endpoint.")
        self._custom = ProviderConfig(
            endpoint, key.strip() or None, 120 if local else 30, model or None
        )
        self.route = "custom"

    def _config(self) -> ProviderConfig:
        if self.route == "custom":
            if self._custom is None:
                raise ValueError("Choose a provider first")
            return self._custom
        config = ProviderConfig.from_environment()
        if self.route == "primary":
            return replace(config, fallback_endpoint=None)
        if self.route == "fallback":
            if not config.fallback_endpoint:
                raise ValueError("No secondary provider configured")
            return ProviderConfig(
                endpoint=config.fallback_endpoint,
                model=config.fallback_model or config.model,
                timeout_seconds=config.fallback_timeout_seconds,
                api_key=config.fallback_api_key,
            )
        return config

    @staticmethod
    def _label(endpoint: str) -> str:
        parsed = urlparse(endpoint)
        if not parsed.hostname or parsed.scheme not in {"http", "https"}:
            raise ValueError("Invalid provider address")
        if is_local_endpoint(endpoint):
            return "Local / Ollama" if parsed.port == 11434 else "Local / " + parsed.hostname
        return "Cloud / " + parsed.hostname

    def choices(self) -> list[tuple[str, str]]:
        if self.demo_mode:
            return []
        config = ProviderConfig.from_environment()
        primary = self._label(config.endpoint)
        if not config.fallback_endpoint:
            return [("auto", primary)]
        fallback = self._label(config.fallback_endpoint)
        return [
            ("auto", f"{primary} then {fallback}"),
            ("primary", primary + " only"),
            ("fallback", fallback + " only"),
        ]

    def destination(self) -> str:
        if self.demo_mode:
            return "Offline demo  /  No image leaves this device"
        try:
            config = self._config()
            endpoints = [config.endpoint]
            if config.fallback_endpoint:
                endpoints.append(config.fallback_endpoint)
            route = " then ".join(self._label(e) for e in endpoints)
            if any(not is_local_endpoint(e) for e in endpoints):
                return route + "\nLocal OCR before upload. Check for sensitive text."
            return route + "\nLocal analysis only"
        except ValueError:
            return "Check provider configuration in Settings"

    def result_status(self) -> str:
        if self.demo_mode or self._active is None:
            return self.destination()
        config = self._active.config
        used = self._active.used_fallback
        endpoint = config.fallback_endpoint if used else config.endpoint
        status = ("Fallback used: " if used else "Analyzed by ") + self._label(
            endpoint or config.endpoint
        )
        if self._active.requires_cloud_mask:
            status += " / OCR checked"
        return status

    @staticmethod
    def plans() -> list[tuple[str, str]]:
        return PlanCache(Path(".data/plans")).list_saved()

    @staticmethod
    def history() -> list[tuple[str, str]]:
        records = SessionRepository(Path(".data/sessions.sqlite3")).recent()
        return [
            (row.session_id, f"{row.started_at[:16].replace('T', ' ')} UTC   {row.title[:80]}")
            for row in records
        ]

    @staticmethod
    def history_matches(query: str, mode: str) -> tuple[SessionRecord, ...]:
        return SessionRepository(Path(".data/sessions.sqlite3")).recent(query, mode)

    def delete_history(self, key: str, *, confirmed: bool = False) -> bool:
        if self.demo_mode or confirmed is not True:
            return False
        return SessionRepository(Path(".data/sessions.sqlite3")).delete_finished(key)

    @staticmethod
    def summary(key: str) -> str:
        return render_summary(*SessionRepository(Path(".data/sessions.sqlite3")).get(key))

    @staticmethod
    def resume(key: str) -> RabuApplication:
        cache = PlanCache(Path(".data/plans"))
        response, progress = cache.load(key)
        app = RabuApplication(
            None, None, cache=cache, sessions=SessionRepository(Path(".data/sessions.sqlite3"))
        )
        app.resume(response, key, progress)
        return app

    @staticmethod
    def check_python(code: str) -> str:
        if not code.strip():
            return "Paste Python code first."
        if len(code) > 50000:
            return "Check a snippet under 50,000 characters."
        try:
            result = verify_python_source(code)
        except (ValueError, RecursionError):
            return "Cannot parse this snippet."
        return f"Line {result.line}: {result.message}" if result.line else result.message

    @staticmethod
    def select_display(service: RabuApplication, screen: "QScreen", *, primary: bool) -> bool:
        if not isinstance(service.capture, FullScreenCapture):
            return False
        service.capture.screen = screen
        if not primary:
            service.uia_snapshot = None
        return True

    @cached_property
    def notebook(self) -> Notebook:
        return Notebook(self.demo_mode)

    def create(
        self, *, source: Path | None = None, scenario: GuidanceMode = GuidanceMode.BUG
    ) -> RabuApplication:
        sessions = SessionRepository(Path(".data/sessions.sqlite3")) if self.desktop else None
        if self.demo_mode:
            fixtures = Path(getattr(sys, "_MEIPASS", Path(__file__).parents[2])) / "demo/fixtures"
            payload = (fixtures / f"{scenario.value}_case.json").read_bytes()
            return RabuApplication(
                DemoCapture(payload), DemoProvider(fixtures, scenario), sessions=sessions
            )
        if source is None and not self.desktop:
            raise ValueError("The CLI requires an approved image")
        config = self._config()
        self._active = OnlineProvider(config)
        self._active.prepare_endpoint = self._prepare_endpoint
        return RabuApplication(
            FullScreenCapture() if source is None else ApprovedFileCapture(source),
            self._active,
            cache=(DesktopPlanCache if self.desktop else PlanCache)(Path(".data/plans")),
            sessions=sessions,
            uia_snapshot=snapshot_interactive_controls if source is None else None,
            mask_image=mask_cloud_image,
        )

    def _prepare_endpoint(self, endpoint: str) -> None:
        if is_local_endpoint(endpoint):
            try:
                self.runtime.ensure(ProviderConfig(endpoint))
            except OllamaStartupError as exc:
                raise ProviderError("Local Ollama is unavailable") from exc

    def close(self) -> None:
        self._custom = None
        self._active = None
        self.runtime.stop()
