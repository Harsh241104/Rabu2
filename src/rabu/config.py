"""Application configuration and environment parsing."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


def load_environment(path: Path = Path(".env")) -> None:
    """Load simple KEY=VALUE entries without logging secret values."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key.replace("_", "").isalnum() and key[0].isalpha():
            os.environ.setdefault(key, value)


def is_local_endpoint(endpoint: str) -> bool:
    """Return True when the configured endpoint targets the local machine."""
    host = (urlparse(endpoint).hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1"}


@dataclass(frozen=True, slots=True)
class ProviderConfig:
    """Settings for a provider-neutral JSON HTTP endpoint."""

    endpoint: str
    api_key: str | None = None
    timeout_seconds: float = 30.0
    model: str | None = None
    fallback_endpoint: str | None = None
    fallback_api_key: str | None = None
    fallback_model: str | None = None
    fallback_timeout_seconds: float = 30.0

    @classmethod
    def from_environment(cls) -> ProviderConfig:
        endpoint = os.getenv("RABU_PROVIDER_ENDPOINT", "").strip()
        api_key = os.getenv("RABU_PROVIDER_API_KEY", "").strip() or None
        default_timeout = "120" if is_local_endpoint(endpoint) else "30"
        timeout = float(os.getenv("RABU_PROVIDER_TIMEOUT", default_timeout))
        model = os.getenv("RABU_PROVIDER_MODEL", "").strip() or None
        fallback_endpoint = os.getenv("RABU_PROVIDER_FALLBACK_ENDPOINT", "").strip() or None
        fallback_api_key = os.getenv("RABU_PROVIDER_FALLBACK_API_KEY", "").strip() or None
        fallback_model = os.getenv("RABU_PROVIDER_FALLBACK_MODEL", "").strip() or None
        fallback_timeout = float(
            os.getenv(
                "RABU_PROVIDER_FALLBACK_TIMEOUT",
                "120"
                if fallback_endpoint and is_local_endpoint(fallback_endpoint)
                else os.getenv("RABU_PROVIDER_TIMEOUT", "30"),
            )
        )
        if timeout <= 0:
            raise ValueError("RABU_PROVIDER_TIMEOUT must be positive")
        if fallback_timeout <= 0:
            raise ValueError("RABU_PROVIDER_FALLBACK_TIMEOUT must be positive")
        if not endpoint:
            raise ValueError(
                "RABU_PROVIDER_ENDPOINT is required; copy .env.example to .env and configure it"
            )
        if "your-provider.example" in endpoint:
            raise ValueError(
                "RABU_PROVIDER_ENDPOINT still uses the example placeholder; configure a real provider URL"
            )
        if not api_key and not is_local_endpoint(endpoint):
            raise ValueError("RABU_PROVIDER_API_KEY is required; add your provider key to .env")
        if api_key in {"replace-with-your-key", "your-api-key"}:
            raise ValueError("RABU_PROVIDER_API_KEY still uses the example placeholder")
        return cls(
            endpoint=endpoint,
            api_key=api_key,
            timeout_seconds=timeout,
            model=model,
            fallback_endpoint=fallback_endpoint,
            fallback_api_key=fallback_api_key,
            fallback_model=fallback_model,
            fallback_timeout_seconds=fallback_timeout,
        )
