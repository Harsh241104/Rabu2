# Shared contracts tests

[Source and behavior](../../src/rabu/application/ports.py) · [Test index](../README.md)

Enforce dependency boundaries, one-use consent, handoff expiry, fixture validation and package version consistency.

Add a dependency assertion for each moved UI or domain module. Keep shared infrastructure independent of Qt and provider implementations where required.

Run `python -m pytest -q tests/unit` from the repository root.
