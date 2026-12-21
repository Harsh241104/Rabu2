# Reminders tests

[Source and behavior](../../src/rabu/features/reminders/README.md) · [Test index](../README.md)

Check local scheduling, midnight rollover, overdue delivery, popup acknowledgement and recovery after process interruption.

Check [exam tests](../learning/test_exam.py) too when changing alert ownership. Use temporary databases and controlled dates.

Run `python -m pytest -q tests/reminders` from the repository root.
