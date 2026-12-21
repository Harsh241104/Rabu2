# Learning

[All features](../README.md) · [Tests](../../../../tests/learning/README.md)

Learn, Code and Study are different ways into the same set of learning tools. Use **All tools** if a card is hidden.

## Tutor and workflow guidance

| Entry | What happens | Code |
| --- | --- | --- |
| Code → Debug with hints | Next gives a nudge, a concept and a structural clue. Only Reveal gives the resolution. | [Bug guidance](guidance/bug_mode.py) |
| Learn → Step-by-step roadmap | Workflow mode leads you through a task one step at a time. It lists advanced features left out of the 10–20 steps. Try the 12-step Blender example in demo mode. | [Workflow guidance](guidance/workflow_mode.py) |
| Learn → Screen, region or image | Review the destination and approve the input. Remote routes require local masking and a second desktop review. Cancel if anything private remains visible. | [Tutor](tutor.py), [Analyze service](../../application/service.py) |
| Code → Verify Python syntax | Parse a pasted snippet locally without running it. A successful parse says nothing about the result of the code. | [Python checks](../../verification/python_checks.py) |

The [guidance engine](guidance/engine.py) selects the session from the validated response. Repeat keeps your place. A local preview may appear early. Only a complete validated plan is saved. Screen targets are optional. A local control match cannot establish task completion. Tutor never writes to a project file.

## Study, practice, focus and exams

| Entry under Study | What is implemented | Where to edit |
| --- | --- | --- |
| Browse study chapters | Fetch one approved outline from six Python chapters, MDN JavaScript functions or SQLite SELECT. Save exercises for offline use. | [Source list and chapter parsing](study.py) |
| Practice and review | Schedule revision at 1, 3, 7 and then 14 days. Answer built-in questions, write a three-choice card and see missed topics. A custom topic alone creates no questions. | [Planner UI](planner.py), [notebook](notebook.py) |
| Focus | Start a 25-minute timer or choose 15, 25, 45 or 60 minutes in the planner. Pause, resume or cancel. A completed topic session receives credit once. | [Checkpoints and credit](focus.py), [timer controls](../fird/floating.py) |
| Exam Companion | Set one exact or estimated exam date. Show the countdown and enable reminders independently. Optional alerts are scheduled for future 9 AM slots seven days before, one day before and on the date. | [Exam rules](exam.py), [Home editor](../fird/home.py), [scheduled alerts](../reminders/store.py) |

## Data and limits

- `.data/plans/` holds validated guidance and progress. Reopen it from [My Library](../history/README.md) without another upload. A new chapter needs internet. A new analysis needs a configured provider.
- `.data/gate.sqlite` keeps topics, results, focus checkpoints and cards. After an interruption the timer resumes manually. Demo uses an in-memory notebook.
- `.data/reminders.sqlite3` holds the exam and alerts. Reminders default off. Disabling them clears pending exam alerts. Confirmed removal clears the exam. Demo skips this store.
- Demo lessons use fixtures without credentials. Local session history may still be written. No live screenshot is needed for either example.

## Change and verify

Run `python -m pytest -q tests/learning tests/fird/test_companion_home.py tests/demo` from the repository root. For a new chapter, add the official source in [study.py](study.py) and test with synthetic HTML. For tutor changes, run both examples and verify that Next stops at hint three, Reveal is explicit and a workflow retains its step after reopening a saved plan.
