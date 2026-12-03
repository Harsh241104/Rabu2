from __future__ import annotations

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
