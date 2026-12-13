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

## Companion branch study build — 2026-12-13

- Built `dist/study/Rabu/Rabu.exe` with PyInstaller and ran both packaged demo checks in an isolated folder. Both returned zero. The suite passed 112 tests and Ruff formatting and lint checks passed.
- The unpacked folder totals 125,314,695 bytes (119.51 MiB), compared with 125,092,319 bytes in the earlier recovery folder. The packed sprite sheet is 187,833 bytes. No runtime NumPy, Pillow, WebEngine or local model was added for the pet.
- On this Windows host, after five seconds of warm-up the hidden demo process measured 84.88 MiB working set and 43.18 MiB private memory at the end of ten idle seconds. Process CPU time did not measurably increase in that sample. An earlier build sample used 0.25 CPU seconds. These are short samples, excluding analysis and provider processes.
- Inspected synthetic workflow widgets at effective 100%, 125% and 150% scales. The keyboard checks exercised hint gating and workflow navigation. Each of the three official Python pages produced a 14-step outline in a live text-only fetch. The offline replay test used synthetic headings.
- The new explicit workflow path was tested with simulated provider responses. Live Gemini to Ollama fallback and the previous local timeout remain unverified. A separate clean machine, physical multiple monitors and Windows notification-area behavior still need acceptance testing.

## Emotion build

The updated package is in `dist/emotions/Rabu`. Both packaged offline demo checks exited 0, the gallery opened, and 114 tests passed. Snore timing and cancellation used mocked playback. Speaker output was not evaluated.

## Motion build

- The companion branch uses 68 pre-rendered frames in a 1,199,227-byte atlas. The unpacked dist/motion/Rabu build totals 126,418,764 bytes. Blender stays outside the package.
- Both packaged demo scenarios returned zero. All 116 tests passed. The gallery opened. The contact sheet and Blender checks covered the jump, hand grip and planted soles. The skill validator passed.
- A demo process launched with the hidden window option measured 95.31 MiB working set and 55.12 MiB private memory after a 12-second warm-up and ten-second sample. Process CPU time rose by 0.203125 seconds during sampling. This is a single-machine sample without inference.

## Fird branch review

- Ruff formatting and lint passed. All 121 tests passed. Reviewed the Qt contact sheet, Blender walk cycle and rendered tutor card.
- One authorized Gemini request with a generated practice image yielded ten validated workflow steps in 3 seconds. Simulating primary timeout with the same image exercised real localhost Ollama fallback in 62 seconds. These are single observations. All six allowlisted chapters produced 14 steps.
- Windows 11 packaged bug and workflow verification both returned 0 from a fresh working folder with Python environment paths cleared. Verified all 180 ZIP entries and checked for environment files, local data, databases and authoring models. No personal screenshot was used.
- Package size was 126,287,129 bytes expanded and 51,369,763 bytes compressed. Hidden demo working set was 95.98 MiB after warmup with 0.016 CPU seconds in a ten-second sample. This does not measure foreground rendering or inference.
- Physical multi-display capture, independent clean Windows installation and sustained real-world inference remain unverified.

## GATE review build

- 126 tests passed. Ruff formatting and lint passed. The desktop tests include GATE menu entry, timer completion and cancellation, memory across reopen, weak topics, revision spacing, demo isolation, cursor reactions and the 12-pose gallery.
- Qt decodes the indexed animation atlas to 2,252,800 bytes, down from 8,192,000 bytes before this change. The gallery and tutor share the image. Reviewed the contact sheet and both GATE tabs.
- Both Windows packaged demo scenarios exited with code 0. 180 files, 125,705,787 bytes extracted, ZIP integrity verified. SHA-256 6CB8F0850F5AC2BE288D3FFF31AF46E8DCBE849F64C2723699DC874334FF99E5.
- Side-by-side hidden demos measured 97.95 vs 90.52 MiB working set and 1.594 vs 0.266 CPU seconds over 82 seconds after four seconds of warmup. A shorter 20-second trial measured 93.33 vs 91.90 MiB and 0.125 vs 0.141 CPU seconds. CPU results vary with timing and window visibility. No general speedup is inferred. Focus completion was simulated without waiting for a real study session.
