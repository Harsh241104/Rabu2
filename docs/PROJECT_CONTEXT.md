# Project Rabu — Compact Context

> Read this file first when joining the project. It is the short context summary; use the linked documents only when the task needs more detail.

## Product

Rabu is a Windows-only, lightweight desktop learning and software-workflow companion. The user opens **Analyze**, reviews the destination and explicitly approves a screen or image action. Rabu redacts likely secrets locally, sends the approved input to a configured provider when online, and gives step-by-step guidance through a small PySide6 desk pet with locally rendered poses. Since PR #10, Fird combines the tutor, reminders and study tools in one PySide6 application. Start with [the source feature inventory](../src/rabu/features/README.md), [the feature matrix](../README.md#choose-a-mode) and [file map](FILE_MAP.md).

## Local companion

In the 0.1.2 source preview, left-click Fird for Companion Home. Learn and Study open without a setup form. The tutor also links directly to Home. Enter goes straight to the tutor. Customize Learn, Code and Study or use All tools for hidden cards, reminders and the library. Settings includes one optional local exam with independent countdown and reminder controls. Demo skips exam storage and uses session-only Home preferences.

Normal runs support one-shot reminders, time-based text greetings, quiet mode, tray restoration and focus timers. The review planner tracks revision dates, completed focus time and practice results. Demo runs keep the planner in memory, skip reminder polling and use a fixed greeting. Demo history can still be written locally. Fetching one of six Python chapters, MDN JavaScript functions or SQLite SELECT needs a connection. History filters, custom practice, progress suggestions and paused focus recovery work locally. Approved region captures exclude control metadata. Saved practice plans replay offline.

## Hackathon demo

Visit [Fird on Vercel](https://meet-fird.vercel.app) or open `website/index.html` from disk to play the two examples. The website and Windows app share a Python boundary condition and a 12-step Blender lesson. The demo never places synthetic targets over unrelated windows. See [the rehearsal guide](DEMO_SCRIPT.md).

## Two guidance modes

- **Simple/Bug Mode:** four-level Socratic ladder — nudge, concept, structural clue, full resolution only when requested.
- **Complex Workflow Mode:** generate a basic 10–20 step roadmap, list intentionally ignored advanced features/settings, and reveal one step at a time with a possible screen highlight.

## Online-first workflow

The connected path is implemented.

```text
Analyze → local redaction → configured provider → validate response → save plan locally → guide user
```

AI is provider-neutral. It may use a free online service, a user-configured API, or an optional local model. Do not assume a chat subscription gives API access. Do not hard-code any provider.

## Offline continuation

After an online plan is cached, offline mode can replay the roadmap, preserve progress, run the desk pet, store session history, generate summaries, and run deterministic demo fixtures. Offline mode must not make network calls. It cannot research a new task without a local model or a previously cached plan.

## Privacy rules

- No continuous screen monitoring.
- No upload without an explicit Analyze action.
- Prefer in-memory screenshots.
- If a temporary screenshot file is required, enforce a short TTL and delete it after success or failure.
- Never store raw screenshots in SQLite or logs.
- Tutor Mode cannot edit project files. Rabu writes its own plans and session records under `.data`.
- Co-Pilot review accepts a pasted diff and requires explicit confirmation. It is disabled by default.

## Current repository state

- Planning and architecture documents exist in `docs/`.
- Python package implements the connected Analyze/provider flow, deterministic demos, desktop shell, guidance modes, plan caching, offline replay, and local session summaries.
- Demo fixtures exist in `demo/fixtures/`.
- `bootstrap.py` wires adapters to the shared services in `application/`. Dependency and privacy checks live in `tests/unit/test_architecture.py`.
- The desktop supports optional task context, session-only provider settings, progress, offline resume, history and local Python syntax checks.
- The CLI supports `--demo-mode`, `--analyze IMAGE`, and `--offline-plan PLAN_ID`.
- The earlier four-slice build in `dist/release-5c82f52/Rabu` passes both packaged demo checks. Decisions 024-027 cover memory-only live input, acknowledged reminders, local workflow previews and the separate opt-in patch dialog. Tutor remains read-only. Live Ollama produced ten validated steps via both local protocols after controlled primary failures. See `docs/RELEASE_EVIDENCE.md` for timing, desktop checks and remaining physical acceptance.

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
