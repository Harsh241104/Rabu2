from __future__ import annotations

import os
import sys

import pytest

from rabu.features.settings.config import ProviderConfig, helper_environment, load_environment


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    for key in list(os.environ):
        if key.startswith("RABU_PROVIDER_"):
            del os.environ[key]


def test_provider_config_reads_documented_environment_variables(monkeypatch) -> None:
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://provider.test/analyze")
    monkeypatch.setenv("RABU_PROVIDER_API_KEY", "test-key")
    monkeypatch.setenv("RABU_PROVIDER_TIMEOUT", "12.5")

    config = ProviderConfig.from_environment()

    assert config.endpoint == "https://provider.test/analyze"
    assert config.api_key == "test-key"
    assert config.timeout_seconds == 12.5


@pytest.mark.parametrize("name", ["RABU_PROVIDER_TIMEOUT", "RABU_PROVIDER_FALLBACK_TIMEOUT"])
@pytest.mark.parametrize("value", ["0", "NaN", "mistyped-private-value"])
def test_invalid_timeout_does_not_echo_value(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=f"^{name} must be positive$"):
        ProviderConfig.from_environment()


def test_provider_config_rejects_example_endpoint(monkeypatch) -> None:
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://your-provider.example/analyze")

    try:
        ProviderConfig.from_environment()
    except ValueError as exc:
        assert "example placeholder" in str(exc)
    else:
        raise AssertionError("example endpoint should be rejected")


@pytest.mark.parametrize("prefix", ["RABU_PROVIDER_", "RABU_PROVIDER_FALLBACK_"])
def test_credentials_stay_with_their_endpoint(tmp_path, monkeypatch, prefix):
    endpoint, key = prefix + "ENDPOINT", prefix + "API_KEY"
    config = tmp_path / ".env"
    config.write_text(f"{key}='file-key'\n{endpoint}=https://file.test\n", encoding="utf-8")
    monkeypatch.setenv(endpoint, "https://existing.test")
    monkeypatch.delenv(key, raising=False)
    load_environment(config)
    assert os.environ[endpoint] == "https://existing.test"
    assert key not in os.environ

    monkeypatch.setenv(key, "process-key")
    monkeypatch.delenv(endpoint)
    load_environment(config)
    assert endpoint not in os.environ
    assert os.environ[key] == "process-key"

    monkeypatch.setenv(endpoint, "https://file.test")
    monkeypatch.delenv(key)
    load_environment(config)
    assert os.environ[key] == "file-key"


def test_provider_keys_are_private_to_the_parent(monkeypatch):
    monkeypatch.setenv("RABU_PROVIDER_API_KEY", "primary-value")
    monkeypatch.setenv("RABU_PROVIDER_FALLBACK_API_KEY", "secondary-value")
    monkeypatch.setenv("OLLAMA_HOST", "localhost")
    env = helper_environment()
    assert env["OLLAMA_HOST"] == "localhost"
    assert not any(name.startswith("RABU_PROVIDER_") for name in env)
    config = ProviderConfig(
        "https://example.test", "primary-value", fallback_api_key="secondary-value"
    )
    assert "primary-value" not in repr(config) and "secondary-value" not in repr(config)


def test_provider_config_allows_localhost_without_api_key_and_reads_fallback(monkeypatch) -> None:
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "http://localhost:11434/v1/chat/completions")
    monkeypatch.delenv("RABU_PROVIDER_API_KEY", raising=False)
    monkeypatch.setenv("RABU_PROVIDER_MODEL", "qwen2.5vl:3b")
    monkeypatch.setenv(
        "RABU_PROVIDER_FALLBACK_ENDPOINT", "https://fallback.test/v1/chat/completions"
    )
    monkeypatch.setenv("RABU_PROVIDER_FALLBACK_MODEL", "fallback-vision")

    config = ProviderConfig.from_environment()

    assert config.api_key is None
    assert config.model == "qwen2.5vl:3b"
    assert config.fallback_endpoint == "https://fallback.test/v1/chat/completions"
    assert config.fallback_model == "fallback-vision"


def test_local_fallback_gets_longer_default_timeout(monkeypatch) -> None:
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://provider.test/analyze")
    monkeypatch.setenv("RABU_PROVIDER_API_KEY", "test-key")
    monkeypatch.setenv(
        "RABU_PROVIDER_FALLBACK_ENDPOINT", "http://localhost:11434/v1/chat/completions"
    )
    monkeypatch.delenv("RABU_PROVIDER_FALLBACK_TIMEOUT", raising=False)

    assert ProviderConfig.from_environment().fallback_timeout_seconds == 120


def test_local_primary_timeout_and_explicit_override(monkeypatch):
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "http://localhost:11434/api/chat")
    monkeypatch.setenv("RABU_PROVIDER_FALLBACK_ENDPOINT", "https://example.test/generateContent")
    monkeypatch.delenv("RABU_PROVIDER_TIMEOUT", raising=False)
    monkeypatch.delenv("RABU_PROVIDER_FALLBACK_TIMEOUT", raising=False)
    config = ProviderConfig.from_environment()
    assert config.timeout_seconds == 120
    assert config.fallback_timeout_seconds == 30
    monkeypatch.setenv("RABU_PROVIDER_TIMEOUT", "42")
    assert ProviderConfig.from_environment().timeout_seconds == 42


@pytest.mark.parametrize("field", ["RABU_PROVIDER_ENDPOINT", "RABU_PROVIDER_FALLBACK_ENDPOINT"])
@pytest.mark.parametrize(
    "url",
    [
        "http://cloud.test/api/chat",
        "https://user@cloud.test/api/chat",
        "https://cloud.test:99999",
        "https://cloud.test/api?x=y",
    ],
)
def test_reject_invalid_destinations(monkeypatch, field, url):
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "http://localhost:11434/api/chat")
    monkeypatch.setenv(field, url)
    with pytest.raises(ValueError):
        ProviderConfig.from_environment()


def test_frozen_config_is_independent_of_launch_folder(tmp_path, monkeypatch):
    launch = tmp_path / "launch"
    launch.mkdir()
    monkeypatch.chdir(launch)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Rabu.exe"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("RABU_PROVIDER_ENDPOINT", raising=False)
    (launch / ".env").write_text("RABU_PROVIDER_ENDPOINT=https://unrelated.test")
    (tmp_path / ".env").write_text("RABU_PROVIDER_ENDPOINT=https://portable.test")
    load_environment()

    assert os.environ["RABU_PROVIDER_ENDPOINT"] == "https://portable.test"
    monkeypatch.delenv("RABU_PROVIDER_ENDPOINT")
    (tmp_path / "Rabu").mkdir()
    (tmp_path / "Rabu" / ".env").write_text(
        "RABU_PROVIDER_ENDPOINT=https://profile.test", encoding="utf-8-sig"
    )
    load_environment()
    assert os.environ["RABU_PROVIDER_ENDPOINT"] == "https://profile.test"
