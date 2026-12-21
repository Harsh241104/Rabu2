# Analyze and privacy tests

[Source and behavior](../../src/rabu/application/service.py) · [Test index](../README.md)

Exercise [capture](../../src/rabu/desktop/capture.py), region approval, display selection, local control matching, synthetic highlights, text redaction and [Windows OCR](../../src/rabu/privacy/windows_ocr.py).

Run `python -m scripts.check_windows_ocr` on Windows for the native engine with generated rows. No screen capture or live upload is needed. Include [consent checks](../unit/test_architecture.py) when changing the handoff.

Run `python -m pytest -q tests/analyze` from the repository root.
