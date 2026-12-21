# Rabu feature-to-file map

Start with [what Rabu can do](../src/rabu/features/README.md). Use this map to follow a feature across shared services.

| Feature | Source guide | Regression tests |
| --- | --- | --- |
| Fird and Companion Home | [Appearance, navigation and controls](../src/rabu/features/fird/README.md) | [Fird](../tests/fird/) |
| Learning | [Tutor, workflows, study, focus and exams](../src/rabu/features/learning/README.md) | [Learning](../tests/learning/) |
| Reminders | [Scheduling and delivery](../src/rabu/features/reminders/README.md) | [Reminders](../tests/reminders/) |
| History | [Summaries and saved work](../src/rabu/features/history/README.md) | [History](../tests/history/) |
| Co-Pilot | [Review and restore](../src/rabu/features/copilot/README.md) | [Co-Pilot](../tests/copilot/) |
| Settings | [Preferences and provider configuration](../src/rabu/features/settings/README.md) | [Settings](../tests/settings/) |

## Application entry and configuration

- CLI entry point: `src/rabu/__main__.py`
- Application composition and service wiring: `src/rabu/bootstrap.py`
- Application interfaces: `src/rabu/application/ports.py`
- Environment and CLI configuration: `src/rabu/features/settings/config.py`

## Frontend and desktop shell

- Companion Home, setup, settings and exam editor in `src/rabu/features/fird/home.py`. Exam dates in `src/rabu/features/learning/exam.py` and reminder transactions in `src/rabu/features/reminders/store.py`.

- Desktop launcher and tutor navigation in `src/rabu/desktop_entry.py` and `src/rabu/features/learning/tutor.py`
- Active Fird widget, gestures, focus timer, reminder dialogs, tray and gallery in `src/rabu/features/fird/floating.py`
- Avatar selection and sheet decoding in `src/rabu/features/fird/avatars.py`. Golden frames in `src/rabu/desktop/golden/`. Classic frames and sound in `src/rabu/desktop/companion.png` and `src/rabu/desktop/snore.wav`. Model and motion sources live under `assets/rabu3d/`.
- Earlier standalone pet widget in `src/rabu/features/fird/pet.py`
- Greeting selection and reminder scheduling in `src/rabu/features/reminders/store.py`, checked by `tests/reminders/test_reminders.py`
- Planner controls in `src/rabu/features/learning/planner.py` and timer credit in `src/rabu/features/learning/focus.py`.
- Review notebook and chapter plans in `src/rabu/features/learning/notebook.py` and `src/rabu/features/learning/study.py`, checked by `tests/learning/test_planner.py` and `tests/learning/test_companion_study.py`
- Demo UI images in [screenshots](screenshots/)
- Desktop settings, saved plans, history and syntax panels: `src/rabu/desktop/panels.py`
- Windows application window: `src/rabu/features/learning/tutor.py`
- User-approved screen capture: `src/rabu/desktop/capture.py`
- Screen highlight overlay: `src/rabu/desktop/overlay.py`
- One-shot optional Windows UI Automation snapshot: `src/rabu/desktop/uia.py`

## Shared domain contracts

- Enums such as guidance mode: `src/rabu/domain/enums.py`
- Dataclass request/response models: `src/rabu/domain/models.py`
- Session records and events: `src/rabu/domain/sessions.py`
- Domain errors: `src/rabu/domain/errors.py`

## Analyze and privacy boundary

- Explicit Analyze consent: `src/rabu/privacy/consent.py`
- Local secret redaction: `src/rabu/privacy/redaction.py`
- End-to-end Analyze orchestration: `src/rabu/application/service.py`
- Windows image masking: `src/rabu/privacy/windows_ocr.py`

## AI providers

- Provider protocol: `src/rabu/application/ports.py`
- Guidance validation and optional highlight handling: `src/rabu/providers/guidance.py`
- Deterministic offline demo provider: `src/rabu/providers/demo.py`
- User-configured online provider: `src/rabu/providers/online.py`
- Content generation, chat completions and local chat request formats, retries and text-only correction: `src/rabu/providers/online.py`
- Local Ollama lifecycle: `src/rabu/providers/ollama.py`

## Guidance modes

- Mode selection and session startup: `src/rabu/features/learning/guidance/engine.py`
- Four-level bug hint ladder: `src/rabu/features/learning/guidance/bug_mode.py`
- One-step workflow roadmap: `src/rabu/features/learning/guidance/workflow_mode.py`

## Plans and offline continuation

- Provider response validation: `src/rabu/plans/validator.py`
- Local plan cache: `src/rabu/plans/cache.py`

## Verification, storage, and summaries

- Safe local verification contracts: `src/rabu/verification/base.py`
- Python verification checks: `src/rabu/verification/python_checks.py`
- SQLite setup: `src/rabu/storage/database.py`
- Session repository: `src/rabu/storage/repository.py`
- End-of-session summary rendering: `src/rabu/features/history/renderer.py`

## Demo data and tests

- Bug demo fixture: `demo/fixtures/bug_case.json`
- Workflow demo fixture: `demo/fixtures/workflow_case.json`
- Phase 1 tests: `tests/unit/test_phase1_foundation.py`
- Bug guidance tests: `tests/learning/test_bug_guidance.py`
- Dependency checks: `tests/unit/test_architecture.py`
- Desktop tools: `tests/tools/test_desktop_tools.py`
- Provider recovery: `tests/learning/test_guidance_recovery.py`
- End-to-end demo checks: `tests/release/test_release_flow.py` and `src/rabu/desktop/verify_demo.py`
- Smoke test: `tests/unit/test_smoke.py`

## Product examples

- VS Code pull-request workflow and highlighting example: `docs/reference/EXAMPLE_VSCODE_PR_WORKFLOW.md`

## Practical rule

Start from the feature entry point, then follow its dependencies inward:

```text
UI → application services → domain and guidance
bootstrap → concrete implementations of application ports
```

The UI must not call providers directly, and providers must not know about UI files.

## Capture, delivery and Co-Pilot changes

| Flow | Code | Regression checks |
| --- | --- | --- |
| In-memory live input | `src/rabu/desktop/capture.py`, `src/rabu/application/ports.py`, `src/rabu/application/service.py` | `tests/unit/test_architecture.py` |
| Reminder migration and acknowledgement | `src/rabu/features/reminders/store.py`, `src/rabu/features/fird/floating.py` | `tests/reminders/test_reminders.py` |
| Local stream and preview | `src/rabu/providers/online.py`, `src/rabu/providers/guidance.py`, `src/rabu/features/learning/guidance/workflow_mode.py`, `src/rabu/application/service.py`, `src/rabu/features/learning/tutor.py` | `tests/learning/test_guidance_recovery.py` |
| Patch preview and rollback | `src/rabu/domain/models.py`, `src/rabu/features/copilot/patch_engine.py`, `src/rabu/verification/python_checks.py`, `src/rabu/features/copilot/dialog.py` | `tests/copilot/test_patch_engine.py` |

## Local reliability checks

- `src/rabu/desktop/selection.py` selects geometry before the capture adapter runs.
- `tests/analyze/test_local_reliability.py` exercises region approval, metadata isolation, targeting and privacy.
- `tests/desktop/test_keyboard.py` checks both lessons. `tests/learning/test_plan_recovery.py` checks cache recovery.
- `tests/learning/test_practice.py` covers study tools. `tests/history/test_library.py` checks history filtering and deletion.
- `tests/analyze/test_capture_memory.py` benchmarks generated pixels in isolated processes.
- `scripts/evaluate_guidance.py` compares synthetic stream layouts offline.
