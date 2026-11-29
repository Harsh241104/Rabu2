# Product Requirements Document

## Product goal

Help users solve coding problems and complete complex software workflows without immediately giving them the answer.

## MVP users

- A learner debugging a visible coding error.
- A creator following a visible multi-step workflow.
- A judge evaluating the product through demo mode.

## Functional requirements

### Screenshot analysis

- The user can click Analyze.
- The app captures the approved screen content.
- The app redacts obvious secrets locally.
- The app indicates whether demo, cached, local, or online analysis is being used.

### Simple/Bug Mode

- The system identifies isolated bugs and errors.
- The system provides four progressive hint levels.
- The user can request the next hint.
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

### Session summary

- The system stores session events locally.
- The user can end a session.
- The system generates a concise summary.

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

- A judge can launch demo mode and complete both demo scenarios.
- Tutor Mode never modifies files.
- A cached plan remains usable after network access is disabled.
- The app clearly distinguishes hints from full resolutions.
- Complex workflows disclose their simplified scope.
