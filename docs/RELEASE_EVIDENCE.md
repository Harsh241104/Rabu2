# Windows release evidence

Updated 2026-12-12

## Current build

The most recent executable is `dist/updated/Rabu/Rabu.exe`. The refreshed `dist/Rabu-Windows.zip` contains that executable, its dependencies, two demo launchers and a getting-started note. The older `dist/Rabu` build was left in place while it was running. The standard build script still targets `dist/Rabu`.

## Verified on this Windows machine

- Full suite with normal Windows temporary-directory permissions and Qt offscreen rendering passed all 93 tests. Ruff lint passed across src and tests. The repository-wide Ruff format check found eight files needing formatting. The latest recovery files passed their focused format check.
- A synthetic Python division error went through the CLI to live local Ollama qwen2.5vl:3b. The validated named plan replayed offline at hint 1.
- A simulated Gemini HTTP 503 followed by a live Ollama request produced four validated hints. No cloud credentials or real desktop screenshots were used.
- Native Windows OCR masked the row of a synthetic password image. Tests cover metadata removal and blocking transport when OCR fails.
- PyInstaller built the Windows package. Both Rabu.exe --verify-demo --scenario bug and the workflow equivalent exited 0 in an isolated working directory. Checks covered the rendered pet widget, fixture loading, hint gating, workflow highlights, ignored features and a native Qt summary diagram.
- An earlier packaged demo process used 72.6 MiB working set after three seconds of warm-up and five seconds of idle sampling. CPU time increased by 0.047 seconds over the five seconds. This single sample excludes model memory.

## Application boundary verification

- Both rebuilt offline desktop scenarios passed after the layering changes.
- Regression tests cover one-shot receipts before capture, expiration, temporary file cleanup, mandatory masking for undeclared providers, and connected analysis through a test adapter followed by offline replay.
- An earlier live Gemini 3.1 Flash Lite request with fallback disabled returned four validated hints for a synthetic image. The refactor checks used a test adapter for the connected path.

## Desktop UI integration

- Tests exercise goal redaction, provider routing, custom credential isolation, deferred Ollama startup, fallback status, multiple saved plans, offline progress, session history and local Python syntax checks.
- Both rebuilt executable self-checks exited 0 with checks for the progress bar, native summary flow, history and syntax panel.
- Qt widget renders of synthetic guidance, summary and history were inspected offscreen with Windows fonts. No user screen capture or external provider request was needed for these checks.

## Provider response recovery

- A synthetic workflow request to Gemini with fallback disabled produced a validated 10-step plan. A local Ollama run produced a valid four-hint response, although it selected bug mode for the sample error image. A second local workflow check timed out after the goal prompt was clarified. Both updated packaged demo checks passed.
- Tests cover invalid optional highlights, out-of-order hints, bounded text-only correction in all three supported protocols, and safe failure messages. The original failing screenshot and response were not used.

## Remaining acceptance

- Retest the originally reported workflow on the updated build. The exact rejected field was unavailable and the original screenshot was not resubmitted.
- Investigate the Ollama workflow timeout and mode selection. Local workflow reliability remains unconfirmed.
- Visual review on a clean Windows machine remains open. The Qt checks exercised the executable on the development machine. Desktop automation was unavailable for independent visual inspection.
- OCR can miss sensitive text. Use synthetic inputs for acceptance testing.
