# Project Rabu — Repository Architecture

## Repository tree

```text
Rabu2/
├── AGENTS.md
├── PLANS.md
├── README.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── src/
│   └── rabu/
│       ├── __init__.py
│       ├── __main__.py
│       ├── app.py                  # Application composition and lifecycle
│       ├── config.py               # Environment and CLI configuration
│       ├── domain/                 # Pure business models and contracts
│       │   ├── models.py
│       │   ├── enums.py
│       │   └── errors.py
│       ├── desktop/                # Windows/PySide6 integration
│       │   ├── window.py
│       │   ├── capture.py
│       │   ├── overlay.py
│       │   └── uia.py
│       ├── guidance/               # Hint and roadmap state machines
│       │   ├── engine.py
│       │   ├── bug_mode.py
│       │   └── workflow_mode.py
│       ├── privacy/                # Local redaction and consent boundary
│       │   ├── consent.py
│       │   └── redaction.py
│       ├── providers/              # Replaceable online/local implementations
│       │   ├── base.py
│       │   ├── demo.py
│       │   ├── online.py
│       │   └── local.py
│       ├── plans/                  # Validated online plans replayable offline
│       │   ├── cache.py
│       │   └── validator.py
│       ├── verification/           # Safe local checks, never auto-executed
│       │   ├── base.py
│       │   └── python_checks.py
│       ├── storage/                # SQLite session persistence
│       │   ├── database.py
│       │   └── repository.py
│       ├── summary/                # Session summary generation/rendering
│       │   └── renderer.py
│       └── ui/web/                 # Local HTML5 Canvas interface
│           ├── index.html
│           ├── styles.css
│           └── pet.js
├── demo/
│   ├── fixtures/
│   │   ├── bug_case.json
│   │   └── workflow_case.json
│   └── screenshots/                # Pre-recorded, non-sensitive demo images
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── scripts/
│   ├── run_demo.ps1
│   └── check_quality.ps1
└── docs/
    ├── IDEA.md
    ├── PRD.md
    ├── ARCHITECTURE.md
    ├── USER_STORIES.md
    ├── TESTING.md
    ├── SECURITY.md
    ├── DEMO_SCRIPT.md
    └── DECISIONS.md
```

## Frontend/backend view and component model

Rabu does not currently have a separate frontend server and backend server. It
is a local Windows desktop process:

- **Frontend:** the HTML/CSS/Canvas files under `src/rabu/ui/web/`, hosted by
  the desktop shell under `src/rabu/desktop/`.
- **Application backend:** the Python modules under `src/rabu/`, including the
  domain models, privacy boundary, guidance engine, provider adapters, plan
  cache, storage, and summaries.
- **External services:** optional online AI providers accessed only through
  `src/rabu/providers/`. They are integrations, not Rabu's own backend.

`src/rabu/app.py` is the composition root that connects the frontend-facing
actions to the Python application services. A separate HTTP backend would add
deployment and privacy complexity without helping the Windows MVP, so it is
intentionally not part of the current architecture.

```text
Desktop Shell
├── Canvas Pet UI
├── Guidance Panel
├── Analyze Controller
├── Screen Capture Adapter
├── Privacy Redaction Layer
├── Guidance Engine
│   ├── Simple/Bug Mode
│   └── Complex Workflow Mode
├── AI Provider Adapter
│   ├── Demo Provider
│   ├── Online Provider
│   └── Local Provider
├── Highlight Overlay
├── Session Store (SQLite)
└── Summary Renderer
```

## Data flow

```text
Analyze click
  → Capture approved screen
  → Redact likely secrets
  → Demo fixture, online provider, or local provider
  → Validate structured response
  → Save validated roadmap/steps to local plan cache
  → Select guidance mode
  → Render hint/roadmap
  → Render highlight
  → Store session event
```

## Detailed user-guidance flow

For a workflow such as creating a pull request from VS Code, the user remains
the actor. Rabu supplies one instruction and one screen highlight at a time:

```mermaid
flowchart TD
    A[User clicks Analyze in Rabu]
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
`docs/EXAMPLE_VSCODE_PR_WORKFLOW.md` for the complete example roadmap.

## Boundary rules

- The UI must not call any AI provider directly.
- The AI provider must return validated structured data.
- The privacy layer must run before the cloud provider.
- The session store and plan cache must not persist raw screenshots.
- Temporary screenshot data must be deleted after analysis or failure.
- The guidance engine controls hint progression and roadmap progression.
- Every provider must use the same response schema.
- Offline mode reads only local demo fixtures and cached plans.

## Suggested response types

```text
AnalysisResult
├── mode: bug | workflow
├── confidence
├── title
├── explanation
├── hint_ladder or roadmap
├── ignored_features
├── highlight_target
├── verification_status
└── source: demo | online | local | cached
```

## Online-to-offline plan lifecycle

```text
Online research/provider
  → structured plan validation
  → local plan cache
  → network unavailable
  → cached roadmap playback + local pet + session storage
```

The cache stores steps, explanations, prerequisites, ignored features, and progress metadata. It does not store raw screenshots unless a future feature explicitly adds encrypted, user-controlled archival.

Highlight rectangles are normalized integers from 0 to 1000. Workflow steps
carry their own optional rectangle and fall back to the response-level target.
The Qt overlay maps that space to the selected screen geometry once per render.

## Deferred architecture

Webcam analysis, voice services, vector memory, mandatory local GPU models, and autonomous file editing are intentionally not part of the initial architecture. Provider selection remains configurable so the product is not tied to Gemini, ChatGPT, or any other single service.
