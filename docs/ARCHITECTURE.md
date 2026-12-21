# Project Rabu — Repository Architecture

## Layers and ownership

The Windows desktop runs Fird and the tutor in one PySide6 process. A local model server such as Ollama runs separately. The CLI and desktop share the same application services. See the
[component diagram](architecture.svg) and [feature map](FILE_MAP.md).

| Responsibility | Location | Boundary |
| --- | --- | --- |
| Presentation | `features/learning/tutor.py`, `features/fird/home.py`, `features/fird/floating.py`, `desktop/panels.py`, `__main__.py` | Request operations and render the current hint or step. |
| Composition | `bootstrap.py` | Build the capture, OCR, provider, cache and history adapters. Own Ollama startup and shutdown. |
| Application | `application/service.py` | Coordinate consent, analysis, validation, progress, highlights and summaries. |
| Contracts | `application/ports.py` | Define the capture, provider, overlay, plan and session interfaces. Inject image masking as a callable. |
| Domain | `domain/`, `features/learning/guidance/` | Define validated responses, session records and guidance state machines. |
| Privacy | `privacy/consent.py`, `privacy/redaction.py` | Enforce one-shot approval and text redaction. |
| Adapters | `desktop/capture.py`, `desktop/uia.py`, `privacy/windows_ocr.py`, `providers/`, `plans/`, `storage/` | Implement platform, network and disk access. |
| Summary | `features/history/renderer.py` | Render domain records independently of SQLite. |

The application imports no concrete desktop, network, database or OCR adapter.
`app.py` preserves previous import paths, including `DemoApplication` as an
alias for `RabuApplication`. Dependency checks live in
`tests/unit/test_architecture.py`.

## Fird and local study tools

`desktop_entry.py` launches the desktop. `features/learning/tutor.py` switches between the tutor and `FloatingPet` without ending the session. The pet, tutor and emotion gallery share the decoded `companion.png` atlas. Blender generates assets during authoring. Runtime animation uses Qt timers and local frames.

| Owner | Local state | Lifetime |
| --- | --- | --- |
| `CompanionHome` | Optional nickname, profile and pinned cards in `.data/companion.ini` | In memory for demo, persistent otherwise |
| `features.learning.exam.Exam` via `Reminders` | One optional exam, countdown visibility and linked alerts in `.data/reminders.sqlite3` | Normal runs only, until confirmed removal |
| `FloatingPet` | Size, position, quiet mode and sleep sound in `.data/companion.ini` | Normal runs only |
| `features.reminders.store.Reminders` | Due time and plain text in `.data/reminders.sqlite3` | Pending until visible, deleted on dismissal |
| `features.learning.notebook.Notebook` via `bootstrap.py` | Topics, review intervals, results and completed minutes in `.data/gate.sqlite` | In memory for demo, persistent otherwise |
| Qt focus timer | Countdown checkpoint in gate.sqlite | Resume manually after exit, credit once on completion |

The floating UI imports `rabu.features.reminders.store` directly for local scheduling. Every five seconds it checks for due messages, including missed times after restart. A visible popup moves pending rows to delivered. Dismissal acknowledges them. Reopening the store recovers any unacknowledged rows. Quiet mode preserves the popup. This path uses neither capture nor a provider.

**Study** fetches an explicitly selected Python, JavaScript or SQL outline. Its practice plan uses the existing validated plan cache. The review planner uses built-in questions independently of that fetch.

## Desktop handoff

1. The user selects a route, optionally enters a task and explicitly approves a screen capture or image. The application consumes one
   approval before the capture adapter runs on the GUI thread.
2. Live capture and selected images use in-memory PNG encoding with Qt. Demo fixtures pass directly as bytes. Selected originals stay intact. Legacy adapters that return disposable paths still have their copies removed after reading, including on failure. Only a full primary-display capture can request optional control labels. Desktop matching keeps labels local. The region picker selects geometry before acquisition and maps normalized results back into the display.
3. The worker takes the prepared bytes once. It rejects inputs that have
   waited 15 seconds or longer since preparation began. If a primary or
   fallback endpoint can be remote, local masking is mandatory. Missing
   provider declarations default to masking. A missing or failing masking
   adapter stops submission.
4. The provider adapter omits malformed optional highlights. For eligible incomplete drafts it can request one redacted, text-only correction at the same endpoint before trying the configured fallback. The service validates the response before caching or rendering.
   Next, Repeat and Reveal go through the service. The window reads an
   immutable guidance view while the service owns progress and session events.

## Data flow

```text
Approved screen capture or selected file
  → Consume one approval
  → Prepare approved image bytes in memory
  → Redact likely secrets
  → Configured online or local provider
  → Validate structured response
  → Save validated roadmap/steps to local plan cache
  → Select guidance mode
  → Render hint/roadmap
  → Render highlight
  → Store session event
```

## Detailed user-guidance flow

For a workflow such as creating a pull request from VS Code, the user remains
the actor. Rabu supplies one instruction at a time and a highlight when a valid target is available.

```mermaid
flowchart TD
    A[User opens Analyze and approves capture]
    B[Capture approved VS Code screen]
    C[Redact likely secrets locally]
    D[Provider returns validated PR roadmap]
    E[Cache roadmap without raw screenshot]
    F[Select current roadmap step]
    G[Draw highlight rectangle and instruction]
    H[User performs the action in VS Code]
    I[User clicks Next in Rabu]
    J{More steps?}
    K[Show next highlight]
    L[User creates the pull request]

    A --> B --> C --> D
    D --> E
    D --> F --> G --> H --> I --> J
    J -- Yes --> K --> G
    J -- No --> L
```

Rabu highlights a target area; it does not click VS Code, submit a pull
request, modify files, or continuously monitor the screen. See
`docs/reference/EXAMPLE_VSCODE_PR_WORKFLOW.md` for the complete example roadmap.

## Boundary rules

- The UI must not call any AI provider directly.
- The AI provider must return validated structured data.
- The privacy layer must run before the cloud provider.
- The session store and plan cache must not persist raw screenshots.
- Live capture must never create a screenshot file. Dispose of temporary file inputs immediately after reading, including failures.
- The guidance engine controls hint progression and roadmap progression.
- Every provider must use the same response schema.
- Demo fixtures and cached plans bypass live capture and remote providers. Local tools can read their own stores.

## Response and presentation types

The domain validates `AnalysisResponse` values with a mode, title, summary,
hints or steps, ignored features and optional highlight targets. The application
exposes the current item, progress, highlight and available actions through
`AnalysisRun.current`. Only the application advances the session.

## Online-to-offline plan lifecycle

```text
Online research/provider
  → structured plan validation
  → local plan cache
  → network unavailable
  → cached roadmap playback + local pet + session storage
```

The cache stores the validated response and progress. It never stores raw screenshots.

Highlight rectangles are normalized integers from 0 to 1000. Workflow steps
carry their own optional rectangle and fall back to the response-level target.
The Qt overlay maps that space to the selected screen geometry once per render.

## Desktop tools and resume

The desktop uses `desktop/panels.py` for provider selection, saved plans, history and Python syntax checks. A new connected desktop plan preserves the previous latest plan. Resume uses the cached position and opens a local history session without a provider or capture adapter. Demo mode reads JSON fixtures. The active UI draws a native summary flow.

## Deferred architecture

Webcam analysis, voice services, vector memory, mandatory local GPU models, and autonomous file editing are intentionally not part of the initial architecture. Provider selection remains configurable so the product is not tied to a single service.

## Local workflow streaming

The worker subscribes through the application service. The local HTTP provider reads NDJSON or SSE with a bounded response size and checks cancellation during socket reads. The parser reads the first object in the top-level steps array. Workflow guidance bounds its text and validates any normalized target. The UI presents plain text only. No partial plan reaches storage or enables navigation. Esc and close interrupt the active stream. Full schema validation, correction and fallback remain provider responsibilities.

## Optional Co-Pilot boundary

The normal Verify Python tool can open a modal patch review. Only that dialog calls the local verification engine, with one explicitly selected path. The domain preview contains before and after text and the unified diff. No provider or Tutor service has an apply operation. Backups persist under the working folder's `.data/backups/`. One-click rollback is available for the last edit only while that dialog remains active. Reopening a file permits a separate validated restore preview for file-bound backups.

Focus and reminder owners use separate local locks. Checkpoints limit lost focus time after a crash. Cached roadmaps use atomic replacement with a previous validated generation for recovery.
