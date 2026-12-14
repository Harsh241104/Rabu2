# Project Rabu — Agent Instructions

## Product priorities

1. Preserve user privacy and explicit screenshot consent.
2. Keep the application lightweight and responsive.
3. Teach through Socratic guidance instead of answer dumping.
4. Keep demo mode deterministic and independent of cloud services.
5. Make the connected online workflow the first implementation target, then preserve useful structured results locally for offline continuation.
6. Prefer a working vertical slice over incomplete broad functionality.

## Scope boundaries

- Target Windows only for the MVP.
- Do not add continuous screen monitoring.
- Do not add webcam monitoring, voice, heavy 3D assets, or GPU-only dependencies.
- Do not implement autonomous file editing.
- Co-Pilot changes must be proposed as a diff and require confirmation.
- Do not hard-code a single AI vendor or assume that a ChatGPT subscription provides API access.
- Support provider adapters so an allowed free, local, or user-configured provider can be selected.

## Safety rules

- Never upload a screenshot without an explicit Analyze action.
- Never log raw screenshots, secrets, API keys, or passwords.
- Redact likely secrets before cloud analysis.
- Keep screenshots in memory when possible and delete temporary screenshot files after analysis or failure.
- Enforce a short screenshot time-to-live; never persist raw screenshots in SQLite.
- Do not claim that ordinary file deletion physically overwrites data on an SSD.
- Treat all model output as untrusted data.
- Validate model responses against schemas before rendering or acting on them.
- Tutor Mode must not write to project files.

## Guidance rules

- Simple/Bug Mode must follow the four-level hint ladder.
- Do not reveal Level 4 unless requested.
- Complex Workflow Mode must produce a basic 10–20 step roadmap.
- Complex Workflow Mode must list intentionally ignored advanced features.
- Show one roadmap step at a time and preserve progress.

## Engineering rules

- Keep UI, capture, privacy, AI, storage, and guidance logic separated.
- Prefer typed structured data at module boundaries.
- Add tests for every new behavior that affects the demo flow.
- Keep demo fixtures deterministic.
- Store online research as validated, provider-neutral roadmap data that can be replayed offline.
- Offline mode must work without a network connection for the pet, cached roadmaps, session history, and demo flows after the online path is stable.
- Document important decisions in `docs/DECISIONS.md`.
- Update relevant documentation when behavior or scope changes.

## Change workflow

1. Read `docs/PROJECT_CONTEXT.md` first, then `docs/IDEA.md` and the relevant plan only as needed.
2. State the smallest implementation slice.
3. Implement the change with focused tests.
4. Run formatting, linting, and tests.
5. Check privacy and scope boundaries.
6. Update evidence or documentation when appropriate.

## Decision communication

For every substantive Rabu reply or decision, state the concrete downside for Rabu and its severity. Be direct about cost, complexity, privacy, visual regressions and unverified assumptions when relevant. Challenge weak choices and give a safer or simpler alternative where useful. Never invent risks to fill a checklist.
