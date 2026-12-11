# Release Evidence

Updated: 2026-12-12

## Verified

- Deterministic bug demo starts and returns the first Socratic hint.
- Deterministic workflow demo starts and returns the first roadmap step.
- Ollama runtime tests pass and remote providers do not trigger Ollama startup.
- Python verification parses source without executing it.
- Ruff checks pass.
- Focused provider, configuration, demo, Ollama, and Python-verification tests pass.
- PyInstaller builds a Windows desktop package under `dist/Rabu`.
- Packaged desktop executable starts successfully and was stopped after launch smoke testing.
- Resource sample completed for a five-second demo run; observed working set was about 4.1 MB.

## Remaining manual acceptance

- Run the full pytest suite from a normal Windows terminal. The managed agent
  environment blocks pytest temporary-directory cleanup, producing permission
  errors before 15 tests can run.
- Manually click through both desktop demos and verify the visible pet, controls,
  highlights, and End Session summary.
- Test a real Gemini primary request with Ollama fallback using user-provided
  credentials. No live provider request was made during this validation.
- Co-Pilot Mode remains optional and is not enabled.
