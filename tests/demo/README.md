# Offline demos tests

[Source and behavior](../../src/rabu/desktop/verify_demo.py) · [Test index](../README.md)

Compare the Python and Blender [fixtures](../../demo/fixtures/) with desktop flows and the [website lessons](../../website/lessons.js).

After changing fixtures run `python scripts/export_web_lessons.py`. Use [release checks](../release/README.md) to check both packaged scenarios.

Run `python -m pytest -q tests/demo` from the repository root.
