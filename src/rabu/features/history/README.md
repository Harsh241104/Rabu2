# History and summaries

[All features](../README.md) · [Tests](../../../../tests/history/README.md)

## What you can try

End a lesson and open **All tools → My Library → History and summaries** or press Ctrl+H in the tutor. Search by title, filter by mode and review recent sessions. A finished session can be deleted after confirmation in normal mode.

Use **Saved plans** to continue a lesson from its saved position. History shows what happened. A saved plan has the guidance required to resume offline. Deleting a session leaves the plan in place.

## Where to make changes

| File | Responsibility |
| --- | --- |
| [renderer.py](renderer.py) | Summarizes the source, mode, last position, recent topics and confirmed steps. Adds a practice suggestion and a fixed progress diagram. |
| [Session records](../../domain/sessions.py) and [repository](../../storage/repository.py) | Store session metadata and structured events in `.data/sessions.sqlite3`. |
| [Tools dialog](../../desktop/panels.py) | Lists, filters and deletes eligible sessions. Displays summary text and handles missing records. |
| [Plan cache](../../plans/cache.py) | Saves validated plans and progress under `.data/plans/`. |

Summaries run locally. Demo sessions can write history. Titles and guidance details can contain sensitive information even though raw pixels and provider keys are excluded. A user-confirmed step reflects self-report. The summary cannot measure mastery.

## Verify a change

Run `python -m pytest -q tests/history tests/learning/test_plan_recovery.py`. Cover a finished and an active session, cancelled deletion, special characters in titles and replay with the provider unavailable.
