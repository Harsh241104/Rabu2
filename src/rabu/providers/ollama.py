"""Optional local Ollama process lifecycle for Windows development runs."""

from __future__ import annotations

import shutil
import subprocess
import time
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import urlopen

from rabu.features.settings.config import ProviderConfig, helper_environment


class OllamaStartupError(RuntimeError):
    """Ollama was configured but could not be started or reached."""


class OllamaRuntime:
    """Start Ollama only for the configured local Ollama endpoint."""

    def __init__(self) -> None:
        self._process: subprocess.Popen[bytes] | None = None

    def ensure(self, config: ProviderConfig) -> None:
        endpoints = [config.endpoint]
        if config.fallback_endpoint:
            endpoints.append(config.fallback_endpoint)
        local_endpoint = next(
            (endpoint for endpoint in endpoints if _is_ollama_endpoint(endpoint)), None
        )
        if local_endpoint is None:
            return
        parsed = urlparse(local_endpoint)
        health_url = f"{parsed.scheme or 'http'}://{parsed.netloc}/api/tags"
        if _is_ready(health_url):
            return
        executable = shutil.which("ollama")
        if executable is None:
            raise OllamaStartupError(
                "Ollama is configured locally but 'ollama' was not found on PATH. "
                "Install Ollama or start it manually."
            )
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            self._process = subprocess.Popen(
                [executable, "serve"],
                env=helper_environment(),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creationflags,
            )
        except OSError as exc:
            raise OllamaStartupError(f"Could not start Ollama: {exc}") from exc
        for _ in range(20):
            if _is_ready(health_url):
                return
            if self._process.poll() is not None:
                break
            time.sleep(0.25)
        self.stop()
        raise OllamaStartupError("Ollama started but did not become ready within 5 seconds")

    def stop(self) -> None:
        if self._process is None or self._process.poll() is not None:
            self._process = None
            return
        self._process.terminate()
        try:
            self._process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait(timeout=2)
        self._process = None


def _is_ready(url: str) -> bool:
    try:
        with urlopen(url, timeout=0.5):
            return True
    except (OSError, URLError, ValueError):
        return False


def _is_ollama_endpoint(endpoint: str) -> bool:
    parsed = urlparse(endpoint)
    return parsed.hostname in {"localhost", "127.0.0.1", "::1"} and parsed.port == 11434
