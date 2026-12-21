# Local reminders

[All features](../README.md) · [Tests](../../../../tests/reminders/README.md)

## What you can try

In a normal session open **All tools → Reminders → Add reminder**. Enter a message and local time in 24-hour HH:MM format. A time that has already passed rolls to tomorrow. Reopen Reminders to check pending and overdue entries.

Fird checks every five seconds while running. The next 15 minutes can trigger a visual cue. Due messages appear in a popup even in quiet mode. Closing Rabu stops delivery until the next launch. The deterministic demo skips polling.

## How delivery works

- [store.py](store.py) validates the message, calculates the next occurrence and stores it in `.data/reminders.sqlite3`. It also chooses the greeting from the local hour.
- [FloatingPet](../fird/floating.py) coordinates one presenter across running instances. It marks an alert delivered only after the popup appears. Dismissal acknowledges it and removes the delivered row. An interrupted popup can be shown again after restart.
- [Exam](../learning/exam.py) supplies optional future dates. The store updates exam settings and linked alerts together. Changing an exam must preserve unrelated reminders.

Messages are plain text on disk and visible in popups. Avoid sensitive content. This feature needs no provider or screenshot. Reminders are one-shot and cannot wake an exited app.

## Verify a change

Run `python -m pytest -q tests/reminders tests/learning/test_exam.py`. For delivery changes cover an overdue alert, quiet mode, a failed popup and a second instance. For exam changes test rescheduling and disabling while a personal reminder is pending.
