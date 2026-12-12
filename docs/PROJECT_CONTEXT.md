# Project Rabu — Compact Context

> Read this file first when joining the project. It is the short context summary; use the linked documents only when the task needs more detail.

## Product

Rabu is a Windows-only, lightweight desktop coding and software-workflow companion. The user clicks **Analyze** to approve a screenshot. Rabu redacts likely secrets locally, sends the approved input to a configured provider when online, and gives step-by-step guidance through a small PySide6 desk pet with locally rendered poses. The companion branch adds an optional study timer, quiet mode, and explicitly requested Python chapter outlines that replay as offline practice plans.

## Two guidance modes

- **Simple/Bug Mode:** four-level Socratic ladder — nudge, concept, structural clue, full resolution only when requested.
- **Complex Workflow Mode:** generate a basic 10–20 step roadmap, list intentionally ignored advanced features/settings, and reveal one step at a time with a possible screen highlight.

## Online-first workflow

The connected path is implemented.

```text
Analyze → local redaction → configured provider → validate response → save plan locally → guide user
```

AI is provider-neutral. It may use a free online service, a user-configured API, or an optional local model. Do not assume a ChatGPT subscription gives API access. Do not hard-code Gemini or another vendor.

## Offline continuation

After an online plan is cached, offline mode can replay the roadmap, preserve progress, run the desk pet, store session history, generate summaries, and run deterministic demo fixtures. Offline mode must not make network calls. It cannot research a new task without a local model or a previously cached plan.

## Privacy rules

- No continuous screen monitoring.
- No upload without an explicit Analyze action.
- Prefer in-memory screenshots.
- If a temporary screenshot file is required, enforce a short TTL and delete it after success or failure.
- Never store raw screenshots in SQLite or logs.
- Tutor Mode cannot edit project files. Rabu writes its own plans and session records under `.data`.
- Co-Pilot Mode, if implemented, proposes a diff and requires confirmation.

## Current repository state

- Planning and architecture documents exist in `docs/`.
- Python package implements the connected Analyze/provider flow, deterministic demos, desktop shell, guidance modes, plan caching, offline replay, and local session summaries.
- Demo fixtures exist in `demo/fixtures/`.
- `bootstrap.py` wires adapters to the shared services in `application/`. Dependency and privacy checks live in `tests/unit/test_architecture.py`.
- The desktop supports optional task context, session-only provider settings, progress, offline resume, history and local Python syntax checks.
- The CLI supports `--demo-mode`, `--analyze IMAGE`, and `--offline-plan PLAN_ID`.
- The updated Windows build in `dist/updated/Rabu` passes both packaged demo checks. Gemini returned a validated 10-step plan. The latest local Ollama workflow attempt timed out. See `docs/RELEASE_EVIDENCE.md` for the provider evidence and remaining clean-machine visual check.

## Current limitations

Invalid optional highlights are omitted. A recognized but incomplete response can trigger one text-only correction per provider. The original reported failure could not be attributed to a specific field. Recheck the user workflow before declaring it resolved. See [the plan](../PLANS.md) for deferred features.

## Scope exclusions

No macOS/Linux support, continuous monitoring, webcam, voice, heavy 3D/VRM assets, mandatory local GPU models, autonomous editing, vector memory, or broad application-specific automation in the MVP.

## Source of truth

- Product details: `docs/IDEA.md`
- Milestones: `PLANS.md`
- Contributor guide: `RULES.md`
- Agent rules: `AGENTS.md`
- Technical boundaries: `docs/ARCHITECTURE.md`
- Security requirements: `docs/SECURITY.md`
- Demo behavior: `docs/DEMO_SCRIPT.md`
- Working workflow: `docs/WORKFLOW.md`
