# Rabu feature-to-file map

Use this map to locate the implementation for each product feature.

## Application entry and configuration

- CLI entry point: `src/rabu/__main__.py`
- Application composition and service wiring: `src/rabu/app.py`
- Environment and CLI configuration: `src/rabu/config.py`

## Frontend and desktop shell

- HTML interface: `src/rabu/ui/web/index.html`
- Visual styling: `src/rabu/ui/web/styles.css`
- Canvas desk pet behavior: `src/rabu/ui/web/pet.js`
- Windows application window: `src/rabu/desktop/window.py`
- User-approved screen capture: `src/rabu/desktop/capture.py`
- Screen highlight overlay: `src/rabu/desktop/overlay.py`
- One-shot optional Windows UI Automation snapshot: `src/rabu/desktop/uia.py`

## Shared domain contracts

- Enums such as guidance mode: `src/rabu/domain/enums.py`
- Dataclass request/response models: `src/rabu/domain/models.py`
- Domain errors: `src/rabu/domain/errors.py`

## Analyze and privacy boundary

- Explicit Analyze consent: `src/rabu/privacy/consent.py`
- Local secret redaction: `src/rabu/privacy/redaction.py`
- End-to-end Analyze orchestration: `src/rabu/app.py`

## AI providers

- Provider protocol: `src/rabu/providers/base.py`
- Deterministic offline demo provider: `src/rabu/providers/demo.py`
- User-configured online provider: `src/rabu/providers/online.py`
- Optional local provider: `src/rabu/providers/local.py`
- Gemini-specific adapter, if enabled: `src/rabu/providers/gemini.py`

## Guidance modes

- Mode selection and session startup: `src/rabu/guidance/engine.py`
- Four-level bug hint ladder: `src/rabu/guidance/bug_mode.py`
- One-step workflow roadmap: `src/rabu/guidance/workflow_mode.py`

## Plans and offline continuation

- Provider response validation: `src/rabu/plans/validator.py`
- Local plan cache: `src/rabu/plans/cache.py`

## Verification, storage, and summaries

- Safe local verification contracts: `src/rabu/verification/base.py`
- Python verification checks: `src/rabu/verification/python_checks.py`
- SQLite setup: `src/rabu/storage/database.py`
- Session repository: `src/rabu/storage/repository.py`
- End-of-session summary rendering: `src/rabu/summary/renderer.py`

## Demo data and tests

- Bug demo fixture: `demo/fixtures/bug_case.json`
- Workflow demo fixture: `demo/fixtures/workflow_case.json`
- Phase 1 tests: `tests/unit/test_phase1_foundation.py`
- Bug guidance tests: `tests/unit/test_bug_guidance.py`
- Smoke test: `tests/unit/test_smoke.py`

## Product examples

- VS Code pull-request workflow and highlighting example: `docs/EXAMPLE_VSCODE_PR_WORKFLOW.md`

## Practical rule

Start from the feature entry point, then follow its dependencies inward:

```text
UI → app service → domain contract → privacy/provider/guidance → storage
```

The UI must not call providers directly, and providers must not know about UI files.
