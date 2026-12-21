# Windows packaging tests

[Source and behavior](../../scripts/build_windows.ps1) · [Test index](../README.md)

Check [archive verification](../../scripts/verify_archive.py), installer structure, packaged demo commands and release safety checks.

Build with `-Verify` in a fresh output directory. A local install test and a clean Windows machine are separate checks. See [release evidence](../../docs/RELEASE_EVIDENCE.md).

Run `python -m pytest -q tests/release` from the repository root.
