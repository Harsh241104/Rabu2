# Rabu project rules

Use this guide when building or reviewing a change. Start with
[Project context](docs/PROJECT_CONTEXT.md) and check the relevant milestone in
[the implementation plan](PLANS.md). [Agent instructions](AGENTS.md) and
[security requirements](docs/SECURITY.md) contain the detailed rules.

## Protect the user's screen and files

- Require an explicit **Analyze** action for each capture or upload. Never
  monitor the screen continuously.
- Redact likely secrets locally before sending an image to any cloud provider,
  including a fallback. Stop cloud submission if the local check fails.
  OCR can miss sensitive text.
- Keep screenshots in memory when possible. Give temporary captures a short
  lifetime and delete them on success or failure. Ordinary deletion does
  not guarantee physical erasure on an SSD.
- Keep raw screenshots out of SQLite and logs. Never log credentials or
  commit a populated `.env`. Use synthetic inputs for release checks.
- Treat model output as untrusted. Validate its schema before display,
  storage, or use. Never execute generated code automatically.
- Tutor Mode must leave project files untouched. Any future Co-Pilot edit
  requires a proposed diff and explicit user confirmation.

## Teach one step at a time

| Mode | Required behavior |
| --- | --- |
| Simple/Bug | Start with a nudge, then explain the concept, then give a structural clue. Only an explicit request may reveal the full resolution at level 4. |
| Complex Workflow | Create 10–20 basic steps, name the advanced features intentionally omitted, show one step at a time, and save progress. |

## Keep the Windows MVP lightweight

- Prioritize a responsive Windows desktop app. Keep webcam monitoring,
  voice, heavy 3D assets, and GPU-only dependencies out of the MVP.
- Build the connected path first. Use configurable provider adapters and
  keep vendor-specific formats inside them. A chat subscription does not
  establish API access.
- Cache validated, provider-neutral plans and progress for offline replay.
  The pet, cached roadmaps, history, summaries, and deterministic demos
  must work offline without network requests.
- Keep UI, capture, privacy, provider, storage, and guidance logic separate.
  Prefer typed data at module boundaries.

## Before submitting a change

1. Describe the smallest working change and its expected behavior.
2. Add focused tests for changed behavior. Cover every change to the demo
   flow with deterministic fixtures.
3. Run formatting checks, lint, and tests from the project environment.

   ```powershell
   python -m ruff format --check src tests
   python -m ruff check src tests
   python -m pytest
   ```

4. Review consent, cleanup, offline behavior, and scope. For demo changes,
   follow the [demo script](docs/DEMO_SCRIPT.md) from launch through summary.
5. Update affected documentation. Record important decisions in
   [Decisions](docs/DECISIONS.md) and verified release results in
   [Release evidence](docs/RELEASE_EVIDENCE.md).
