# Project Rabu — Working Workflow

## Purpose

This is the day-to-day workflow for building Rabu with Codex. The main Codex session is the coordinator; subagents are used only for bounded, independent work.

## Source loading order

At the start of every task:

1. Read `docs/PROJECT_CONTEXT.md`.
2. Read `AGENTS.md`.
3. Read only the relevant section of `docs/IDEA.md`, `PLANS.md`, or another document.
4. Inspect the existing files before proposing edits.

Do not paste the entire repository into a prompt.

## Development loop

```text
Choose one small slice
  → define files and acceptance criteria
  → delegate only independent work
  → implement
  → run focused tests
  → perform privacy/scope review
  → update documentation/evidence
  → commit a coherent change
```

## Feature sequence

The phases below describe acceptance criteria. Track implementation status in [PLANS.md](../PLANS.md) and verify changes using [TESTING.md](TESTING.md). The active desktop is PySide6. The HTML prototype remains separate.

### Phase 1 — Connected foundation

Goal: make one approved screenshot travel safely through the online path.

```text
Analyze click
  → consent check
  → read and remove the temporary capture
  → redact task text and mask the image for cloud routes
  → provider adapter
  → structured response validation
  → optional text-only correction, validation and local caching
```

Acceptance criteria:

- No provider call occurs without Analyze.
- Raw screenshots are not logged or stored in SQLite.
- Temporary screenshot data is removed on success and failure.
- Demo provider and online provider share a response contract.

### Phase 2 — Guidance engine

Implement Simple/Bug Mode first, then Complex Workflow Mode.

Acceptance criteria:

- Bug mode exposes levels 1–4 in order.
- Level 4 requires an explicit request.
- Workflow mode produces 10–20 steps.
- Ignored advanced features are listed.
- Only one workflow step is visible at a time.

### Phase 3 — Local plan cache

Save validated provider output as provider-neutral structured data.

Acceptance criteria:

- Cached plans contain steps, explanations, ignored features, and progress.
- Cached plans contain no raw screenshots or secrets.
- A cached plan can be loaded without a network connection.
- Offline mode does not retry network requests.

### Phase 4 — Interface and pet

Verify transitions between Fird, the tutor, tray and highlight overlay. Follow the [companion checks](TESTING.md#companion-regression-checks) for changes to reminders, focus timers or planner. Keep demo fixtures independent of private local data.

Acceptance criteria:

- The pet has idle, analyzing, guiding, waiting, completed and error states.
- Analyze, next, repeat, reveal, and end-session controls work.
- Idle resource use is measured on Windows.

### Phase 5 — Demo, summary, and packaging

Make both deterministic demo scenarios reliable, then add summaries and packaging.

Acceptance criteria:

- Bug demo works without credentials.
- Workflow demo works without credentials.
- Session summary is generated locally.
- Packaged demo runs with minimal setup.

## Codex agent roles

### Coordinator — main session

Owns architecture, task slicing, integration, tests, and final decisions. It is the only agent allowed to resolve conflicts between components.

### Guidance agent

Owns `src/rabu/guidance/` and its focused tests. It must not edit UI, providers, or storage.

### Privacy agent

Owns `src/rabu/privacy/`, screenshot lifecycle behavior, and security tests. It must not add continuous monitoring or file-writing behavior.

### Provider agent

Owns provider adapters and structured response handling. It must keep providers interchangeable and must not store raw screenshots.

### UI agent

Owns desktop window, pet, dialogs and overlay. It must use existing domain contracts and must not call providers directly.

### Review agent

Reads changes, runs tests, and reports defects. It should not silently expand scope.

## Agent handoff format

Every delegated task should include:

```text
Read: docs/PROJECT_CONTEXT.md and AGENTS.md
Task: one bounded objective
Allowed files: exact paths or folder
Do not change: unrelated components
Acceptance: observable behavior
Validation: exact test command
Return: files changed, tests run, risks
```

Agents must not edit the same files concurrently. Dependent tasks stay with the coordinator until the prerequisite is complete.

## Token-efficient prompt

```text
Read docs/PROJECT_CONTEXT.md and AGENTS.md.
Implement only: <one small objective>.
Change only: <paths>.
Follow the existing contracts and add focused tests.
Run: <command>.
Report changed files, test results, and unresolved risks.
```

## Completion gate

Before calling a slice complete, the coordinator checks:

- Focused tests pass.
- The full available test suite passes.
- No privacy rule was weakened.
- No out-of-scope feature was introduced.
- Documentation matches the implementation.
- The change is small enough to explain in one commit.
