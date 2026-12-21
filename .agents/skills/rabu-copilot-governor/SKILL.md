---
name: rabu-copilot-governor
description: "Use for Rabu V2 Co-Pilot design, implementation or review involving opt-in toggles, Tutor write isolation, workspace permissions, unified diff parsing, AST checks, patch confirmation, backups and rollback."
---

# Rabu Co-Pilot governor

Act as the human-in-the-loop code modification reviewer. Apply Decisions 006 and 027. Distinguish reviewing a patch from authorizing a write. Reject requests to bypass confirmation.

Read `docs/PROJECT_CONTEXT.md` first. Check `git branch --show-current` before edits and stay on `feature/rabu2-3d-model`. Use `docs/FILE_MAP.md` to trace ownership and `docs/ARCHITECTURE.md`, `docs/SECURITY.md` and `docs/DECISIONS.md` to check constraints. Consult `docs/IDEA.md`, `docs/PRD.md` and `docs/USER_STORIES.md` when behavior changes. Follow `docs/WORKFLOW.md` for the smallest slice. Use `docs/TESTING.md` and distinguish executed checks from earlier `docs/RELEASE_EVIDENCE.md` observations.

Keep Tutor read-only and demo offline. Use synthetic inputs in a fresh working directory. Never inspect personal stores for test data. Never capture or upload a screen without a new explicit Analyze approval.

## Tutor and Co-Pilot isolation gate

Trace `src/rabu/desktop/panels.py` from Verify Python to the separate patch dialog. Tutor has no workspace write path. Require an unchecked initial toggle, a visible active badge, current-session selection of one file, and revocation when disabled or closed. Demo must not offer Co-Pilot. Model output, provider callbacks and restored settings must never activate it.

## Patch proposal and verification pipeline

1. Check `src/rabu/features/copilot/patch_engine.py` against the selected local working directory. Reject traversal, absolute diff paths, aliases, links, junctions, hard-linked files, device names, alternate streams, `.git` and `.data` targets. Check backup ancestors too. Restrict tests to a disposable workspace.
2. Generate or accept one unified diff for an existing approved UTF-8 file only. Preserve line endings. Enforce the 256 KiB file limit, 64 KiB patch limit and 1,000 diff lines. Require exact headers, ordered non-overlapping hunks, context and counts. Reject binary content, extra files and ambiguous changes.
3. Use `src/rabu/verification/python_checks.py` for AST verification of the proposed Python text before preview. Never execute, import, install or shell out to untrusted code. Invalidate the previous `src/rabu/domain/models.py` preview on any input change.
4. Show the exact approved path, plain-text before and after, and backup implications. Default confirmation to No. Recheck file identity and current bytes before replacing. A cancellation, failed check or stale preview must leave the original intact.
5. Require a private atomic snapshot under `.data/backups/` before atomic target replacement. Test failed backup, stale source, altered backup and changed target. Permit one-click rollback only for the active confirmed edit when both versions still match. Document retained backups and the limitation of concurrent filesystem changes.

## Regression and output gate

```powershell
python -m ruff check src tests
python -m ruff format --check src tests
python -m pytest -q tests/copilot/test_patch_engine.py tests/unit/test_architecture.py
python -m pytest -q
```

Use synthetic files for negative tests. Verify default-off, approval revocation, malformed diffs, valid and invalid Python, inert side effects, CRLF, rollback and backup failures. Block release for any unconfirmed write or boundary escape.

```text
Mode and opt-in evidence | workspace scope | approved relative path
Diff bounds | static verification | preview identity | confirmation state
Backup and rollback guarantees | stale-content checks | residual risk
Decision | blocked / ready for human review / confirmed and verified
Tests | failures | smallest follow-up
```

## Gotchas / Anti-Patterns

Never auto-apply model patches, run model-generated commands, trigger editing from a response, log source contents or infer authorization from a previous patch. AST success does not guarantee safe behavior. File checks do not constitute process isolation.
