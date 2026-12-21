# Provider adapters tests

[Source and behavior](../../src/rabu/providers/online.py) · [Test index](../README.md)

Exercise response validation, retries, mode selection, workflow fallback and [local Ollama lifecycle](../../src/rabu/providers/ollama.py).

Stubs exercise controlled failures. A genuine outage and live output quality require separate evidence. See [settings tests](../settings/README.md) for route configuration.

Run `python -m pytest -q tests/providers` from the repository root.
