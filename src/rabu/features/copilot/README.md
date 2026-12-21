# Co-Pilot patch review

[All features](../README.md) · [Tests](../../../../tests/copilot/README.md)

## What you can try

In a normal session open **Code → Verify Python syntax → Review a local diff**. Use a disposable workspace when testing.

1. Enable Co-Pilot for this dialog and approve one local file under the working folder.
2. Paste a unified diff. **Validate and preview** shows the proposed change. Recheck the file and confirm only the intended diff.
3. **Confirm and apply** requires separate approval. You can roll back the last patch or preview a restore from a matching backup.

Tutor stays read-only. Demo omits this dialog. There is no background editing, network request or automatic use of model output.

## Where to make changes

[dialog.py](dialog.py) owns the opt-in, selected file and confirmation controls. [patch_engine.py](patch_engine.py) checks paths, file identity, supported hunks and the approved preview before a write. [Python verification](../../verification/python_checks.py) parses supported Python files without executing them. A syntactically valid edit can still change behavior incorrectly.

Applying a patch creates a local backup in the workspace's `.data/backups/`. Backups contain original file contents and may be sensitive. Restore previews are bound to the file. Removing a backup requires confirmation.

## Verify a change

Run `python -m pytest -q tests/copilot tests/unit/test_architecture.py`. Cover cancelled approval, a changed file after preview, protected paths, invalid syntax, rollback and a backup belonging to another file. Keep file writes behind the explicit dialog.
