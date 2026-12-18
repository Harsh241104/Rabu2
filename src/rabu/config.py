"""Application configuration and environment parsing."""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import ParseResult, urlparse


def provider_file() -> Path:
    """Frozen builds must never pick up credentials from a random launch folder."""
    if not getattr(sys, "frozen", False):
        return Path(".env")
    home = os.getenv("LOCALAPPDATA")
    if home:
        profile = Path(home) / "Rabu" / ".env"
        if profile.is_file():
            return profile
    return Path(sys.executable).with_name(".env")


def load_environment(path: Path | None = None) -> None:
    """Load simple KEY=VALUE entries without logging secret values."""
    path = provider_file() if path is None else path
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        # Keep reminders and offline tools available even with a broken profile.
        return
    settings: dict[str, str] = {}
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().upper()
        value = value.strip().strip('"').strip("'")
        if key.startswith("RABU_PROVIDER_") and key.isidentifier():
            settings.setdefault(key, value)

    # A process override must never redirect a file credential, or vice versa.
    for prefix in ("RABU_PROVIDER_", "RABU_PROVIDER_FALLBACK_"):
        endpoint, secret = prefix + "ENDPOINT", prefix + "API_KEY"
        if endpoint in os.environ:
            if os.environ[endpoint].strip() != settings.get(endpoint):
                settings.pop(secret, None)
        elif os.environ.get(secret):
            settings.pop(endpoint, None)
    for key, value in settings.items():
        os.environ.setdefault(key, value)


def helper_environment() -> dict[str, str]:
    """Keep provider settings out of OCR and local model child processes."""
    return {k: v for k, v in os.environ.items() if not k.upper().startswith("RABU_PROVIDER_")}


def _timeout(name: str, default: str) -> float:
    try:
        seconds = float(os.getenv(name, default))
    except ValueError:
        # Conversion errors include the raw environment value.
        raise ValueError(f"{name} must be positive") from None
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError(f"{name} must be positive")
    return seconds


def is_local_endpoint(endpoint: str) -> bool:
    """Return True when the configured endpoint targets the local machine."""
    host = (urlparse(endpoint).hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1"}


def validate_endpoint(endpoint: str) -> ParseResult:
    """Apply the same transport policy to settings, primary and fallback."""
    try:
        parsed = urlparse(endpoint)
        valid = bool(parsed.hostname) and parsed.port != 0
    except ValueError:
        raise ValueError("Invalid provider URL.") from None
    if (
        not valid
        or parsed.username is not None
        or parsed.query
        or parsed.fragment
        or any(c.isspace() for c in endpoint)
        or "\\" in endpoint
        or not endpoint.isascii()
        or not endpoint.isprintable()
    ):
        raise ValueError("Enter a complete URL without credentials, query or fragment.")
    if parsed.scheme != "https" and not (is_local_endpoint(endpoint) and parsed.scheme == "http"):
        raise ValueError("Remote providers require HTTPS.")
    return parsed


@dataclass(frozen=True, slots=True)
class ProviderConfig:
    """Settings for a provider-neutral JSON HTTP endpoint."""

    endpoint: str
    api_key: str | None = field(default=None, repr=False)
    timeout_seconds: float = 30.0
    model: str | None = None
    fallback_endpoint: str | None = None
    fallback_api_key: str | None = field(default=None, repr=False)
    fallback_model: str | None = None
    fallback_timeout_seconds: float = 30.0

    @classmethod
    def from_environment(cls) -> ProviderConfig:
        endpoint = os.getenv("RABU_PROVIDER_ENDPOINT", "").strip()
        api_key = os.getenv("RABU_PROVIDER_API_KEY", "").strip() or None
        if endpoint:
            validate_endpoint(endpoint)
        default_timeout = "120" if is_local_endpoint(endpoint) else "30"
        timeout = _timeout("RABU_PROVIDER_TIMEOUT", default_timeout)
        model = os.getenv("RABU_PROVIDER_MODEL", "").strip() or None
        fallback_endpoint = os.getenv("RABU_PROVIDER_FALLBACK_ENDPOINT", "").strip() or None
        if fallback_endpoint:
            validate_endpoint(fallback_endpoint)
        fallback_api_key = os.getenv("RABU_PROVIDER_FALLBACK_API_KEY", "").strip() or None
        fallback_model = os.getenv("RABU_PROVIDER_FALLBACK_MODEL", "").strip() or None
        fallback_timeout = _timeout(
            "RABU_PROVIDER_FALLBACK_TIMEOUT",
            "120"
            if fallback_endpoint and is_local_endpoint(fallback_endpoint)
            else os.getenv("RABU_PROVIDER_TIMEOUT", "30"),
        )
        if not endpoint:
            raise ValueError(
                "Choose a provider in Settings before analyzing. Offline study tools are available."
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
