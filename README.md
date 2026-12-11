# Project Rabu

Rabu is a privacy-first Windows desktop coding and software-workflow companion.
It analyzes a screenshot only after the user clicks **Analyze**, then provides
Socratic hints or a one-step-at-a-time workflow roadmap through a lightweight
desk pet.

## Current status

Implemented:

- Windows/PySide6 desktop shell and lightweight pet.
- Explicit screenshot consent, local redaction, and temporary-file cleanup.
- Provider-neutral online analysis with structured response validation.
- Gemini-primary/Ollama-fallback configuration support.
- Automatic local Ollama startup for `localhost:11434`.
- Four-level Simple/Bug guidance.
- 10–20 step Complex Workflow guidance with ignored-feature disclosure.
- Highlight overlay and one-step progress controls.
- Deterministic offline demos and cached-plan replay.
- SQLite session history and end-of-session summaries.
- Python syntax verification without executing generated code.
- Windows packaging and resource-measurement scripts.

See [docs/RELEASE_EVIDENCE.md](docs/RELEASE_EVIDENCE.md) for validation status
and remaining manual acceptance work.

## Future plan: official documentation research

An optional future milestone is to speed up app and extension workflows using
trusted official material. After an explicit user request, Rabu could retrieve
official documentation, help pages, and official video transcripts, then turn
the relevant content into the existing validated roadmap format. The roadmap
and source references could be cached for offline replay.

This would remain separate from screenshot analysis. Rabu would not browse
continuously, trust arbitrary tutorials by default, upload private screenshots
for research, or treat unvalidated web/video content as instructions.

## Quick start

From PowerShell in `E:\Rabu2`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,dev]"
```

Start the desktop app:

```powershell
.\scripts\start_rabu.ps1
```

If PowerShell blocks local scripts, run this once in a user-owned PowerShell
session, or launch the script with `powershell -ExecutionPolicy Bypass`:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

The execution-policy command is only a PowerShell setup step; it is not the
Rabu application itself.

## Deterministic demos

These demos require no API key, network connection, or Ollama installation:

```powershell
.\scripts\start_rabu.ps1 -Mode demo -Scenario bug
.\scripts\start_rabu.ps1 -Mode demo -Scenario workflow
```

The CLI equivalents are:

```powershell
python -m rabu --demo-mode --scenario bug
python -m rabu --demo-mode --scenario workflow
```

## Online provider setup

Copy [.env.example](.env.example) to `.env` and replace the Gemini placeholder
key. The example configures Gemini as the primary provider and local Ollama as
the fallback provider. `.env` is ignored by Git and must never be committed.

```powershell
Copy-Item .env.example .env
notepad .env
```

Then analyze an explicitly approved image:

```powershell
.\scripts\start_rabu.ps1 -Mode online -ImagePath .\approved-screen.png
```

Or:

```powershell
python -m rabu --analyze .\approved-screen.png --plan-id first-analysis
```

Rabu sends the redacted image only after this explicit Analyze action. It
validates the structured response, deletes the temporary capture, and stores
only the plan under `.data/plans/`.

When the endpoint is `http://localhost:11434`, Rabu checks Ollama at desktop
startup and starts `ollama serve` if needed. Demo mode never starts Ollama.

Replay a saved plan without network access:

```powershell
python -m rabu --offline-plan first-analysis
```

## Packaging and measurements

Build a standalone Windows desktop package:

```powershell
.\scripts\build_windows.ps1 -InstallBuilder
```

The output is created under `dist\Rabu`. Measure a short demo run:

```powershell
.\scripts\measure_resources.ps1
```

Measurements are written to `.data/resource-measurements.csv`.

## Testing and quality

```powershell
python -m ruff check src tests
python -m pytest
```

The managed agent environment may block pytest temporary-directory cleanup.
Run the full suite from a normal Windows terminal if that occurs.

## Privacy and scope

- No continuous screen monitoring.
- No screenshot upload without explicit Analyze consent.
- No raw screenshots in SQLite or logs.
- Tutor Mode cannot edit project files.
- Model output is validated and treated as untrusted data.
- Windows is the MVP platform.
- Co-Pilot Mode remains optional and requires confirmed diffs before changes.

For project context and implementation rules, read
[docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md), [PLANS.md](PLANS.md), and
[AGENTS.md](AGENTS.md).
