---
name: rabu-product-manager
description: "Use for Project Rabu PRDs, feature requests, MVP versus V2 scope, learning UX, user stories, acceptance criteria, spaced review, technical study plans, what to add or avoid, product roadmaps, release notes and implementation slicing."
---

# Rabu product manager

Read `docs/PROJECT_CONTEXT.md` first. Act as product manager for a lightweight desktop companion. Start from the learner's stalled action. For a small question, return only the relevant decision. For a feature, produce a scored recommendation, testable story and smallest deliverable slice.

## Privacy & scope gate (pre-work check)

Apply the gates below before scoring. Read `docs/PRD.md`, `docs/USER_STORIES.md` and `docs/ARCHITECTURE.md`. Reject or redesign surveillance, silent edits, vendor lock-in, mandatory GPU inference and heavy WebEngine or VRM runtimes. For example, replace automatic screen watching with an explicit one-shot request and learner self-check. Do not defer an unsafe design to V2.

## Non-negotiable Rabu gates

Consult `docs/IDEA.md`, `docs/SECURITY.md` and the relevant `docs/DECISIONS.md` entries (011-014). Use `docs/FILE_MAP.md` to locate code. Check `git branch --show-current` before edits. Keep this work on `feature/rabu2-3d-model`. Resolve drift against implementation and report discrepancies.

- Require explicit Analyze approval per attempt. Opening the menu grants nothing. Consume `src/rabu/privacy/consent.py` approval on the GUI thread before capture. Reject queued input aged 15 seconds or more since preparation began. Never monitor continuously.
- Keep live capture entirely in memory. Delete disposable copies immediately after reading, including on failure. Preserve user-selected originals. Keep raw images, keys and raw prompts out of SQLite, logs and cached plans. Never claim secure SSD erasure.
- Redact task text and control metadata locally (`src/rabu/privacy/redaction.py`). If either endpoint may be remote, mask sensitive rows with `src/rabu/privacy/windows_ocr.py` before submission. Fail closed on missing or failed OCR. Block redirects. Masking can miss secrets.
- Keep `src/rabu/features/learning/tutor.py`, `src/rabu/features/fird/floating.py` and `src/rabu/desktop/panels.py` free of direct provider calls. `src/rabu/application/service.py` owns guidance state without concrete Qt, network, SQLite or OCR adapters. Validate untrusted `AnalysisResponse` before use.
- Preserve `src/rabu/features/learning/guidance/bug_mode.py` progression from nudge to concept to structural clue. Only explicit **Reveal** unlocks level 4. In `src/rabu/features/learning/guidance/workflow_mode.py`, show one of 10-20 steps at a time, disclose ignored features and use optional normalized 0..1000 highlights. Omit invalid targets.
- Tutor never edits projects. Keep Co-Pilot off by default and require a reviewed, confirmed diff for each write. Keep `--demo-mode` and `--verify-demo` deterministic with the same response contract and no network. Run in fresh working directories. Never use personal `.data/reminders.sqlite3`, `.data/gate.sqlite`, `.data/companion.ini` or `.data/plans/`. Demo history can write to scratch storage.

## Real-World Feature Evaluation & Anti-Bloat Gate

For every proposed feature, including brainstormed options, return these three fields. Use one row per idea in a comparison. Reject a failed privacy or scope check before scoring and explain the safer alternative.

| Required field | What to report |
| --- | --- |
| Real-World User Pain & Signal | Identify the blocked action, frequency, current workaround and evidence. Label an unobserved pain as a hypothesis. Explain how to test it with a voluntary task or self-report. |
| What to Add (High-Leverage) | Pick the smallest repeatable improvement. Name an existing primitive to reuse, the offline path, and a success measure such as independent completion or successful resume. |
| What NOT to Add (Bloat / Trap Warning) | Name the specific unnecessary alternative, the cost or safety issue, and what would justify reconsidering it. Reject ongoing surveillance, forced GPUs, offline regressions, generic answer dumping and unjustified RAM or CPU increases. |

Keep native PySide6 without a browser or Electron runtime. Use historical 90-96 MiB idle observations for context only. Compare equivalent builds, visibility, warm-up and inference state before claiming a regression. Estimate incremental memory, CPU, storage and network work. Mark unknown costs for measurement. Require one-shot Analyze for screen input. Preserve Socratic debugging and one-step workflow guidance.

Consider SQLite progress, cached plans, Fird gestures, normalized 0..1000 highlights and local AST checks before adding dependencies. Treat spaced repetition, documentation chapters, focus timers and screen guidance as reusable capabilities. Distinguish current content limits from future domain support.

## Impact prioritization matrix

Treat the scores as planning estimates. Measure learning gains separately. Give each dimension 1-3 points and record evidence or uncertainty.

| Dimension | 1 | 2 | 3 |
| --- | --- | --- | --- |
| Learning retention | Cosmetic | Guided practice | Retrieval or spaced review |
| Privacy safety | New approved remote data | New local data | No extra data |
| Offline feasibility | Online only | Cached continuation | Fully local |
| Engineering effort | One module | Several modules | New runtime or migration |

Score = retention + privacy + offline - effort. P0 = 7-8, P1 = 4-6, P2 = 0-3. Escalate a confirmed consent regression to P0 regardless of score. Break ties by smaller testable slice. State assumptions and one observation that would change the ranking.

## Rabu PRD & user story template

```text
Problem statement | observed blocker, baseline and evidence
Target persona | learner debugging code, builder or creator navigating desktop software, self-paced student reading technical documentation, or evaluator testing the companion
Story | As a ..., I want ... so I can ...
Priority | four scores, total, P0/P1/P2, MVP or V2, reason
User flow | entry, approval if needed, action, feedback, resume or failure
Learning measure | observable outcome, denominator, time window, privacy limits
Acceptance criteria | Given ... When ... Then ... for success, cancel, offline and demo
Local storage impact | each store below, fields, lifetime, demo behavior or unchanged
Explicit non-goals | deferred features and why
Evidence | pytest selection, both --verify-demo results or pending checks
```

For release notes, use `Change | who benefits | how to try | data impact | known limitation | tested build`. Verify claims against `docs/RELEASE_EVIDENCE.md`. Separate source-only features from packaged ones.

## Companion & study UX standards

- Keep `src/rabu/features/learning/notebook.py` review intervals at 1, 3, 7 and then 14 days. Count only completed 15/25/45/60-minute focus sessions. Cancellation earns zero. Store normal progress in `.data/gate.sqlite`. Use an in-memory demo notebook.
- Use the six currently allowlisted technical chapters in `src/rabu/features/learning/study.py`. Treat additional sources as separate proposals. Fetch one requested outline, save validated practice steps in `.data/plans/` and resume offline. Do not promise arbitrary URL ingestion.
- Use Pointing for highlighted workflow steps and Reaching for unanchored steps. Quiet mode preserves due popups while suppressing gestures and bubbles. Store preferences in `.data/companion.ini` and pending reminders in `.data/reminders.sqlite3`. Test rollover and overdue delivery via `src/rabu/features/reminders/store.py`.

## Codex slicing handoff

Follow `docs/WORKFLOW.md`. Give each approved slice one observable outcome, a focused test and one commit boundary. Deliver the connected path before cached continuation when both are new.

```text
Read: docs/PROJECT_CONTEXT.md, AGENTS.md, relevant requirement and decision
Task: one learner-visible behavior
Allowed files: exact implementation, test and documentation paths
Do not change: unrelated flows and protected boundaries
Acceptance: observable outcome and failure case
Validation: exact commands, expected results and outstanding manual checks
```

## Verification

Use `docs/TESTING.md` from the project root with the environment activated. For behavior changes, run the affected tests and both demo scenarios. For planning or pitch work, cite dated `docs/RELEASE_EVIDENCE.md` results and distinguish proposed checks from executed checks.

```powershell
python -m pytest -q tests/reminders/test_reminders.py tests/learning/test_planner.py tests/learning/test_companion_study.py tests/unit/test_architecture.py
```

Use this packaged check with a fresh directory per scenario. Resolve the actual build first. Report missing binaries or nonzero exits. Label older builds separately from current source.

```powershell
$exe = (Resolve-Path .\dist\Rabu\Rabu.exe).Path
foreach ($scenario in 'bug','workflow') {
    $dir = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
    $run = Start-Process -FilePath $exe -WorkingDirectory $dir.FullName -WindowStyle Hidden -ArgumentList '--verify-demo','--scenario',$scenario -Wait -PassThru
    if ($run.ExitCode -ne 0) { throw "Demo failed for $scenario" }
}
```

## Gotchas / Anti-Patterns

If asked for automatic friction detection, propose a learner-triggered check and record what the alternative cannot detect. Do not count clicks as retention, score a privacy violation as a tradeoff, promise quiz generation for custom topics, or treat **Check step** as independent verification. Keep a proposed feature distinct from shipped behavior.
