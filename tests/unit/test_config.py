from __future__ import annotations

import sys

import pytest

from rabu.config import ProviderConfig, load_environment


def test_provider_config_reads_documented_environment_variables(monkeypatch) -> None:
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://provider.test/analyze")
    monkeypatch.setenv("RABU_PROVIDER_API_KEY", "test-key")
    monkeypatch.setenv("RABU_PROVIDER_TIMEOUT", "12.5")

    config = ProviderConfig.from_environment()

    assert config.endpoint == "https://provider.test/analyze"
    assert config.api_key == "test-key"
    assert config.timeout_seconds == 12.5


def test_provider_config_rejects_non_positive_timeout(monkeypatch) -> None:
    monkeypatch.setenv("RABU_PROVIDER_TIMEOUT", "0")

    try:
        ProviderConfig.from_environment()
    except ValueError as exc:
        assert str(exc) == "RABU_PROVIDER_TIMEOUT must be positive"
    else:
        raise AssertionError("non-positive timeout should be rejected")


def test_provider_config_rejects_example_endpoint(monkeypatch) -> None:
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://your-provider.example/analyze")

    try:
        ProviderConfig.from_environment()
    except ValueError as exc:
        assert "example placeholder" in str(exc)
    else:
        raise AssertionError("example endpoint should be rejected")


def test_load_environment_does_not_override_existing_values(tmp_path, monkeypatch) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "RABU_PROVIDER_ENDPOINT=https://file.test\nRABU_PROVIDER_API_KEY='file-key'\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("RABU_PROVIDER_ENDPOINT", "https://existing.test")

    load_environment(env_file)

    assert ProviderConfig.from_environment().endpoint == "https://existing.test"
    assert ProviderConfig.from_environment().api_key == "file-key"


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
    import os

    assert os.environ["RABU_PROVIDER_ENDPOINT"] == "https://portable.test"
    monkeypatch.delenv("RABU_PROVIDER_ENDPOINT")
    (tmp_path / "Rabu").mkdir()
    (tmp_path / "Rabu" / ".env").write_text(
        "RABU_PROVIDER_ENDPOINT=https://profile.test", encoding="utf-8-sig"
    )
    load_environment()
    assert os.environ["RABU_PROVIDER_ENDPOINT"] == "https://profile.test"
