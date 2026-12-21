# What Rabu can do

Start with the action you want to change. Each guide links to the code, local data, limits and tests for that feature. These entries describe the working source. See [release evidence](../../../docs/RELEASE_EVIDENCE.md) for specific Windows builds.

| Feature | What you can do today | Where to try it |
| --- | --- | --- |
| [Fird and Home](fird/README.md) | Choose Classic or Golden, preview gestures, customize cards, hide and restore the pet | Click Fird or press Home with Fird focused |
| [Learning](learning/README.md) | Get progressive hints, follow a workflow, check Python, study chapters, practice, focus and track one exam | Learn, Code and Study |
| [Reminders](reminders/README.md) | Schedule a local alert and recover overdue messages | All tools → Reminders |
| [History](history/README.md) | Review a session summary, search past sessions and reopen saved plans | All tools → My Library |
| [Co-Pilot](copilot/README.md) | Review a single-file diff and explicitly confirm a change or restoration | Code → Verify Python syntax → Review a local diff |
| [Settings](settings/README.md) | Choose a provider for the next analysis, change local preferences or inspect shortcuts | Home → Settings or Ctrl+, in the tutor |

## What works without internet

Run `python -m rabu.desktop_entry --demo-mode` from the project environment. Try the Python bug and the 12-step Blender workflow without a provider. The [browser demo](../../../website/index.html) uses the same examples. In normal use saved plans, practice, timers, reminders and local history work offline. A fresh chapter fetch needs internet. New image guidance needs a configured provider, which can be local.

## What stays shared

- [Analyze and consent](../application/service.py) handles one approved action. [Capture](../desktop/capture.py), [local masking](../privacy/windows_ocr.py) and [review](../desktop/selection.py) protect the image before a remote submission.
- [Provider adapters](../providers/) supply responses. [Domain models](../domain/models.py) validate them. [Plan storage](../plans/cache.py) saves progress independently of [session history](../storage/repository.py).
- [Bootstrap](../bootstrap.py) connects these components. [Desktop panels](../desktop/panels.py) host tools used from several cards.

When adding a feature, update its row and guide with the action, source file, offline behavior and test. Keep proposed work in the [roadmap](../../../PLANS.md). See the [test index](../../../tests/README.md) for commands.
