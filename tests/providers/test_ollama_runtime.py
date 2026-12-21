from __future__ import annotations

from rabu.features.settings.config import ProviderConfig
from rabu.providers.ollama import OllamaRuntime, OllamaStartupError


def test_remote_provider_does_not_start_ollama(monkeypatch) -> None:
    monkeypatch.setattr(
        "rabu.providers.ollama.shutil.which", lambda _: (_ for _ in ()).throw(AssertionError())
    )

    OllamaRuntime().ensure(ProviderConfig("https://provider.test/analyze", api_key="key"))


def test_local_server_does_not_inherit_provider_credentials(monkeypatch):
    ready = iter([False, True])
    monkeypatch.setattr("rabu.providers.ollama._is_ready", lambda _: next(ready))
    monkeypatch.setattr("rabu.providers.ollama.shutil.which", lambda _: "ollama")
    monkeypatch.setenv("RABU_PROVIDER_FALLBACK_API_KEY", "test-only")
    launches = []
    monkeypatch.setattr(
        "rabu.providers.ollama.subprocess.Popen", lambda *a, **kw: launches.append(kw["env"])
    )
    OllamaRuntime().ensure(ProviderConfig("http://localhost:11434/api/chat"))
    assert len(launches) == 1 and "RABU_PROVIDER_FALLBACK_API_KEY" not in launches[0]


def test_local_provider_reports_missing_ollama(monkeypatch) -> None:
    monkeypatch.setattr("rabu.providers.ollama._is_ready", lambda _: False)
    monkeypatch.setattr("rabu.providers.ollama.shutil.which", lambda _: None)

    try:
        OllamaRuntime().ensure(ProviderConfig("http://localhost:11434/v1/chat/completions"))
    except OllamaStartupError as exc:
        assert "not found on PATH" in str(exc)
    else:
        raise AssertionError("missing Ollama should be reported")


def test_fallback_local_endpoint_is_eligible_for_startup(monkeypatch) -> None:
    monkeypatch.setattr("rabu.providers.ollama._is_ready", lambda _: True)
    runtime = OllamaRuntime()

    runtime.ensure(
        ProviderConfig(
            "https://provider.test/analyze",
            api_key="key",
            fallback_endpoint="http://localhost:11434/v1/chat/completions",
        )
    )
