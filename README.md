# Project Rabu

Project Rabu is a privacy-first Windows desktop coding and software-workflow companion. It analyzes screenshots only after the user clicks **Analyze**, then provides Socratic hints or a simple step-by-step workflow roadmap through a lightweight Canvas desk pet.

Rabu is provider-neutral: an enabled free, local, or user-configured AI provider may create a plan. When online, Rabu validates and caches the plan locally. When offline, it continues from cached steps, runs the desk pet, stores local session progress, and uses demo fixtures without contacting a service.

## Current status

The repository currently contains the product specification, architecture, and implementation scaffold. The first implementation milestone is the connected online guidance flow; cached offline playback and deterministic demo mode follow immediately after it is stable.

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

For a compact handoff to a new model, start with [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md). Follow the implementation process in [docs/WORKFLOW.md](docs/WORKFLOW.md). Read [docs/IDEA.md](docs/IDEA.md), [PLANS.md](PLANS.md), and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) when more detail is needed.

## Privacy behavior

- Screenshots are captured only after **Analyze** is clicked.
- Screenshots are redacted locally before optional online analysis.
- Temporary screenshot data is deleted after analysis or failure.
- Raw screenshots are not stored in SQLite or logs.
- `--demo-mode` and cached-plan playback work offline.
