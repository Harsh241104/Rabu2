# Test index

See [the feature inventory](../src/rabu/features/README.md) for what has been built. The first six folders correspond to the source feature folders. Shared services have separate test suites.

| Area | What the tests cover |
| --- | --- |
| [Fird and Companion Home](fird/README.md) | Exercise all card combinations and restart recovery, exam navigation, avatar frames, gallery playback, drag reactions and interrupted idle gestures. |
| [Learning](learning/README.md) | Exercise the four hints, workflow roadmap, plan recovery, chapter parsing, revision schedule, practice cards, timer recovery and exam rescheduling. |
| [History and summaries](history/README.md) | Check structured session storage, summary generation, title and mode filters and deletion of finished sessions after confirmation. |
| [Provider settings](settings/README.md) | Check endpoint validation, file and process override pairing, timeout parsing and filtered helper environments. |
| [Reminders](reminders/README.md) | Check local scheduling, midnight rollover, overdue delivery, popup acknowledgement and recovery after process interruption. |
| [Co-Pilot](copilot/README.md) | Exercise diff validation, opt-in, file boundaries, preview invalidation, approval, backups and rollback. |
| [Analyze and privacy](analyze/README.md) | Exercise capture, region approval, display selection, local control matching, synthetic highlights, text redaction and Windows OCR. |
| [Desktop controls](desktop/README.md) | Exercise keyboard-only lessons, focus order, hint gating, tray handlers and the overlay. |
| [Provider adapters](providers/README.md) | Exercise response validation, retries, mode selection, workflow fallback and local Ollama lifecycle. |
| [Offline demos](demo/README.md) | Compare the Python and Blender fixtures with desktop flows and the website lessons. |
| [Windows packaging](release/README.md) | Check archive verification, installer structure, packaged demo commands and release safety checks. |
| [Shared desktop tools](tools/README.md) | Check the settings, library and local Python syntax checker. Exercise cancelled analysis and provider selection without real requests. |
| [Shared contracts](unit/README.md) | Enforce dependency boundaries, one-use consent, handoff expiry, fixture validation and package version consistency. |

Run `python -m pytest -q` from the repository root with the project environment active. See [testing instructions](../docs/TESTING.md) for packaging, scaling and native checks.
