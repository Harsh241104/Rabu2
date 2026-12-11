# Project Rabu

Project Rabu is a privacy-first Windows desktop coding and software-workflow companion. It analyzes screenshots only after the user clicks **Analyze**, then provides Socratic hints or a simple step-by-step workflow roadmap through a lightweight Canvas desk pet.

Rabu is provider-neutral: an enabled free, local, or user-configured AI provider may create a plan. When online, Rabu validates and caches the plan locally. When offline, it continues from cached steps, runs the desk pet, stores local session progress, and uses demo fixtures without contacting a service.

## Current status

The repository contains the product specification and a working connected guidance flow. Deterministic bug/workflow demos, cached offline playback, the Windows companion shell, and local session summaries are implemented. Remaining release work is packaging and performance evidence.

## Planned modes

- **Tutor Mode:** hints, explanations, roadmaps, and summaries; no file writes.
- **Co-Pilot Mode:** optional, confirmed diff proposals only.

## Development

The project targets Windows and Python 3.11+. Create a virtual environment, install the package in editable mode, and run the deterministic scaffold:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m rabu --demo-mode
```

For the connected path, copy `.env.example` to `.env`, set the provider endpoint
and API key, then explicitly approve one image for analysis:

The values in `.env.example` are placeholders; they must be replaced with a
real JSON endpoint that accepts Rabu's provider-neutral request and returns the
structured `AnalysisResponse` contract.

```powershell
python -m rabu --analyze .\approved-screen.png --plan-id first-analysis
```

The command copies the selected image to a short-lived temporary file, performs
local redaction before upload, validates the provider response, deletes the
temporary file, and stores only the structured result under `.data/plans/`.

To launch the Windows shell, install the optional desktop dependency and run:

```powershell
python -m pip install -e ".[desktop,dev]"
python -m rabu --desktop
```

The shell asks the user to choose a screenshot before analysis. Continuous screen
monitoring is not enabled.

For a compact handoff to a new model, start with [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md). Follow the implementation process in [docs/WORKFLOW.md](docs/WORKFLOW.md). Read [docs/IDEA.md](docs/IDEA.md), [PLANS.md](PLANS.md), and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) when more detail is needed.

## Privacy behavior

- Screenshots are captured only after **Analyze** is clicked.
- Screenshots are redacted locally before optional online analysis.
- Temporary screenshot data is deleted after analysis or failure.
- Raw screenshots are not stored in SQLite or logs.
- `--demo-mode` and cached-plan playback work offline.
- Session history and end-session summaries are stored locally in `.data/sessions.sqlite3` when using the desktop shell.
