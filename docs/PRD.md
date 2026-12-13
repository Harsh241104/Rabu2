# Product Requirements Document

## Product goal

Help users solve coding problems and complete complex software workflows without immediately giving them the answer.

## MVP users

- A learner debugging a visible coding error.
- A builder or creator following a multi-step desktop workflow.
- A self-paced student working through technical documentation.
- An evaluator evaluating the product through demo mode.

## Functional requirements

### Screenshot analysis

- Analyze opens an optional task field and separate screen capture and file approval actions.
- The app captures the approved screen content.
- Local text redaction and Windows OCR reduce exposure of likely secrets. Cloud submission stops if the OCR check fails.
- The app indicates whether demo, cached, local, or online analysis is being used.

### Simple/Bug Mode

- The system identifies isolated bugs and errors.
- The system provides four progressive hint levels.
- Next advances through hints 1–3. Reveal explicitly requests the full resolution.
- The system can identify a relevant screen region.

### Complex Workflow Mode

- The system identifies a multi-step task.
- The system generates 10–20 basic steps.
- The system lists intentionally ignored advanced features.
- The user advances through one step at a time.

### Online-to-offline continuation

- When online, the system can obtain a roadmap from an enabled provider.
- The system validates and stores the roadmap locally.
- When offline, the system continues from the cached roadmap without network access.
- The desk pet and local session features remain available offline.

### Provider controls and verification

- Show the planned provider route before approval and report which provider succeeded, including fallback use.
- Allow selection of configured providers or a trusted custom endpoint for this run.
- Verify Python parses a pasted snippet locally without executing it.
- Drop invalid optional highlight rectangles. Reject incomplete guidance if a bounded text-only correction and configured fallback cannot produce a valid response.

### Session summary

- The system stores session events locally.
- The user can end a session.
- The desktop displays a concise local summary and native progress flow. History lists up to 100 recent sessions.

### Companion and study tools

- Keep the tutor session when switching to Fird or minimizing to the tray. Support keyboard access and a taskbar fallback.
- Accept a nonempty message and a local 24-hour time. Schedule past times for tomorrow. Show overdue alerts after restart and retain the popup in quiet mode.
- Offer a 25-minute standalone focus timer and planner sessions of 15, 25, 45 or 60 minutes. Credit completed sessions only.
- Support custom revision topics, spaced reviews and twelve built-in practice questions. Custom topics do not generate questions.
- Fetch one of six Python chapter outlines on request and resume saved exercises offline. Keep demo mode independent of network access, saved reminders and persistent planner records.

## Non-functional requirements

- Windows-only MVP.
- No screenshot upload without explicit Analyze action.
- Demo mode works without an API key or GPU.
- No single AI vendor is required.
- Temporary screenshot data is deleted after analysis or failure.
- Offline mode works with cached plans and local fixtures.
- Idle resource use should remain close to the target budget.
- Cloud and model failures must produce understandable recovery states.

## Acceptance criteria

- An evaluator can launch demo mode and complete both demo scenarios.
- Tutor Mode never modifies user project files.
- A cached plan remains usable after network access is disabled.
- The app clearly distinguishes hints from full resolutions.
- Complex workflows disclose their simplified scope.
