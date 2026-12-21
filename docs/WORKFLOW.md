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

## Find the right guide

| Task | Read first |
| --- | --- |
| Select a milestone | [Plan](../PLANS.md) and [acceptance criteria](PRD.md) |
| Locate a component | [File map](FILE_MAP.md) |
| Change capture or provider behavior | [Security](SECURITY.md) and [architecture](ARCHITECTURE.md) |
| Check a build | [Testing](TESTING.md) and [release evidence](RELEASE_EVIDENCE.md) |
| Edit Fird | [Motion sources](../assets/rabu3d/personality/) and [optional Blender setup](reference/FIRD_TOOLCHAIN.md) |

Use the [skill router](../.agents/skills/rabu-skill-router/SKILL.md) when a request spans specialties. Older visual studies live in [archive](archive/). Only the desktop package supplies runtime frames.

## Codex agent roles

### Coordinator — main session

Owns architecture, task slicing, integration, tests, and final decisions. It is the only agent allowed to resolve conflicts between components.

### Guidance agent

Owns `src/rabu/features/learning/guidance/` and its focused tests. It must not edit UI, providers, or storage.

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

## Completion gate

Before calling a slice complete, the coordinator checks:

- Focused tests pass.
- The full available test suite passes.
- No privacy rule was weakened.
- No out-of-scope feature was introduced.
- Documentation matches the implementation.
- The change is small enough to explain in one commit.
