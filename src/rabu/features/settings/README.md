# Settings and provider selection

[All features](../README.md) · [Tests](../../../../tests/settings/README.md)

## What you can try

Home → Settings opens appearance, card preferences, the optional exam, emotion preview and keyboard help. Use Ctrl+, in the tutor for analysis settings. Choose a configured route or enter a custom endpoint and model for this run. Check the destination before approving an analysis.

| Setting | Code and lifetime |
| --- | --- |
| Nickname, cards, avatar, quiet mode and sound | [Home](../fird/home.py) and [Fird](../fird/floating.py) use local preferences in `.data/companion.ini`. Demo changes are temporary. |
| Exam countdown and alerts | [Exam rules](../learning/exam.py) and [local store](../reminders/store.py) persist separately from Home preferences. |
| Custom route and key entered in the UI | [Tools dialog](../../desktop/panels.py) and [application factory](../../bootstrap.py) keep the selection in memory. |
| Startup provider configuration | [config.py](config.py) reads environment variables and optional user-managed files. See [provider setup](../../../../README.md#online-provider-setup). |

## Privacy and limits

Source runs look for a working-directory `.env`. The packaged app checks the local Rabu profile and then the executable directory. Keep credentials out of Git. The loader keeps endpoint and key overrides paired and filters helper processes. Default timeouts are 30 seconds for remote endpoints and 120 seconds for local ones.

A configured endpoint may be unreachable. An automatic route can use a fallback. If either destination may be remote, approved images require local masking. Demo uses fixed examples and skips provider configuration.

## Verify a change

Run `python -m pytest -q tests/settings tests/providers tests/tools`. Test missing configuration, conflicting overrides, invalid URLs, timeouts and cancellation with synthetic settings. Keep credentials out of errors, screenshots and history.
