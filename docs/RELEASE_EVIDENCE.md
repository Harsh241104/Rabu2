# Windows release evidence

Updated 2026-12-14

## Codex Evidence Pack

**Submission status — partial.** The [public repository](https://github.com/Harsh241104/Rabu2)
includes [agent instructions](../AGENTS.md) and [commit history](https://github.com/Harsh241104/Rabu2/commits/feature/rabu2-3d-model/).
This review covers [b95a8f4](https://github.com/Harsh241104/Rabu2/commit/b95a8f4c7264dd64dad93b04cb8c1956901e56a1).
The [comparison with master](https://github.com/Harsh241104/Rabu2/compare/ccae5fd59df5cf5077fb957302115da14114b98c...b95a8f4c7264dd64dad93b04cb8c1956901e56a1)
spans 34 changed files. Local plan and instruction edits and untracked Fird studies
are excluded from claims about published work.

### Lifecycle evidence index

The [challenge brief](https://www.geeksforgeeks.org/build-with-codex-access-code)
and its [official submission form](https://docs.google.com/forms/d/e/1FAIpQLScmhNGybHj5MBDIqfYy_u_bZWBR7xec9_VbiInaSVbRYESVjg/viewform)
define the submission requirements. The stage names and order below follow the form.
Repository artifacts demonstrate work products. Attribution to a particular Codex session
requires the session record described below.

| Challenge stage | Work to inspect | Evidence and limit |
| --- | --- | --- |
| 1 · Understand | Define the learner's problem and acceptance criteria | [Idea](IDEA.md), [user stories](USER_STORIES.md), [PRD](PRD.md). User interviews remain unverified. |
| 2 · Plan | Prioritize consent and offline demos | [Plan](../PLANS.md), [agent rules](../AGENTS.md), [workflow](WORKFLOW.md) |
| 3 · Build | Encode approved captures in memory and recover reminders | `35814fb` and `0026559`, [capture](../src/rabu/desktop/capture.py), [reminders](../src/rabu/reminders.py) |
| 4 · Test | Exercise hints, recovery and offline scenarios | [Bug ladder](../tests/unit/test_bug_guidance.py), [recovery](../tests/unit/test_guidance_recovery.py), [demo tests](../tests/unit/test_demo_application.py), [rerun](#independent-local-checks) |
| 5 · Review | Check cancellation, consent boundaries and confirmed edits | `e72802c` and `5c82f52`, [security rules](SECURITY.md), [patch tests](../tests/unit/test_patch_engine.py). No independent reviewer is claimed. |
| 6 · Document | Explain capture boundaries and record design choices in `719b81b` and `14e802d` | [Architecture](ARCHITECTURE.md), [decisions](DECISIONS.md), [tutor screenshot](screenshots/tutor.png). The image shows layout only. |
| 7 · Ship | Package and replay both Windows demos | [Build script](../scripts/build_windows.ps1), [demo script](DEMO_SCRIPT.md), [archive check](#independent-local-checks). Local candidate only. |
| 8 · Automate | Repeat quality checks and measure resource use | [Quality script](../scripts/check_quality.ps1), [resource script](../scripts/measure_resources.ps1), [test commands](TESTING.md). No hosted CI run verified. |

### Codex use and model records

The [role definitions](WORKFLOW.md#codex-agent-roles) and [release QA skill](../.agents/skills/rabu-release-qa/SKILL.md)
describe available capabilities. During this review Codex compared branch tips,
inspected evidence, diagnosed a Windows temporary-directory access failure,
reran tests, checked packaged demos and edited this index and the README.
These activities establish the scope of this review only.

Local Codex session metadata in the December 12–13, 2026 folders was filtered
by the Rabu2 working directory. Recorded `turn_context` model and effort pairs
were `gpt-6.3-astra` / `low` and `gpt-5.6-luna` / `medium`.
Automatic approval review records were excluded. These are local configuration
observations. The repository alone cannot verify which model produced a commit
or why an effort level was selected.

### Independent local checks

On 2026-12-14 the following checks ran on Windows against the feature workspace.

- Ruff lint and format checks on `src tests` passed, with 83 files already formatted.
- Pytest initially hit Windows error 5 in its temporary directory. An offscreen
  rerun with a fresh temporary directory outside the sandbox passed 207 tests
  in 25.81 seconds. See [reproduction commands](TESTING.md).
- The existing December 13 ZIP below matched its recorded SHA-256. All 180
  archive entries passed CRC checks. After fresh extraction, packaged
  `--verify-demo --scenario bug` and `--verify-demo --scenario workflow` each
  exited 0 in separate working folders with Qt offscreen. This checks the
  existing artifact. Its exact source revision and clean-PC behavior remain unverified.
- Public GitHub API checks returned zero [releases](https://github.com/Harsh241104/Rabu2/releases),
  zero workflows and zero [Actions runs](https://github.com/Harsh241104/Rabu2/actions).
  No live app URL was identified in the reviewed documentation.

### Workshop window

The owner reports attending on 2026-11-27. The first commit on this branch,
`f5dd49e` (2026-11-30), follows three days later. The one-month rule gives
an expected deadline of 2026-12-27. Git history alone cannot establish attendance
or when work began.

### Owner evidence still needed

Each item below is **Not recorded / needs owner evidence**.

- **Eligibility.** Retain workshop attendance confirmation, project start and
  solo-work evidence, and confirm the organizer's cutoff time.
- **Stage attribution.** For each stage supply a dated, redacted Codex task excerpt,
  the displayed model and effort, a brief reason for that choice, the resulting
  commit or artifact and the check used to accept or revise it. Omit credentials,
  private screenshots and raw session logs.
- **Delivery.** Supply a public runnable release URL or live demo URL. For a
  Windows ZIP include the source commit, checksum and clean-machine result.
- **Automation.** Supply the workflow path and a successful run permalink tied
  to the submission revision if claiming hosted CI.
- **User validation.** If claiming user outcomes, supply consented, anonymized
  observations, the scenario tested and any resulting change.

The dated sections below preserve earlier reports. Only the checks explicitly
listed above were independently repeated in this review.

## Local simulation and release candidate, 2026-12-13

Windows 11, Python 3.13.5, PyInstaller 6.22.3. Two consecutive offscreen runs passed all 207 tests. All 16 local reliability tests passed at 100%, 125%, 150%, 200% and on the virtual mixed-display pair. Ruff checked source, tests and the offline parser benchmark. Offscreen Qt intermittently invalidated the virtual display during region submission. The submission test isolates modal setup from the separate real Qt rectangle test. A disconnected-screen regression covers lost target geometry. Physical display behavior remains unverified.

The isolated build uses the two bundled demo fixtures from release-5c82f52. Both packaged self-checks (bug and workflow) exited 0 in separate working folders with Python path overrides cleared. The packaged offscreen bug demo loaded Qt6Core.dll. After five seconds of warm-up, ten one-second working-set samples averaged 69.09 MiB and peaked at 69.58 MiB. CPU time increased 0.03125 seconds. Direct process sampling avoided measuring a Python launcher.

| Generated pixels | Baseline MiB | Encode peak MiB | Process peak MiB | Total ms |
| --- | ---: | ---: | ---: | ---: |
| 1920 x 1080 | 41.84 | 52.18 | 69.77 | 335.6 |
| 2560 x 1440 | 41.70 | 58.26 | 88.20 | 435.0 |
| 3840 x 2160 | 41.60 | 75.83 | 140.90 | 1039.8 |

These isolated processes used synthetic stripes, in-memory PNG encoding, simulated OCR bands and serialized transport. They exclude the full desktop, live OCR and model inference. For a synthetic 1,240-byte reply in eight-byte chunks over 100 trials, ordering steps early reduced the first preview threshold from 240 to 128 bytes. Live response time remains unmeasured in this pass.

Archive `dist/rabu-verified-1213/Rabu-Windows.zip` passed CRC validation for 180 files, 50,890,512 bytes. SHA-256 `9895B2F14F7F5A31A6D0ECAEBF91E11F8B30AA9F2A8D0204FC1452397569E4F8`.

This pass used no real desktop capture, camera, provider or external API. Clean-machine installation, physical mixed-DPI capture, native control accuracy, tray behavior, real OCR and live provider reliability remain separate acceptance checks.

## Four-slice Windows build, 2026-12-13

Source commit `5c82f52aaed96f7239225267db1a88b4951370c6` on `feature/rabu2-3d-model`. The gates passed in order.

| Commit | Gate | Result |
| --- | --- | --- |
| `35814fb` | Capture foundation and architecture | 24 passed |
| `0026559` | Reminder delivery | 4 passed |
| `e72802c` | Guidance recovery and bug ladder | 27 passed |
| `5c82f52` | Full offscreen suite | 166 passed in 16.34 s |

Ruff lint and format checks passed across 79 Python files. Loopback tests split synthetic steps across frames, blocked the tail, exercised correction, and verified Esc and close cancellation. These tests do not establish a live Ollama latency improvement.

Built with Python 3.13.5 and PyInstaller 6.22.3 using the Windows build flags and isolated output paths. Both packaged `--verify-demo` scenarios (bug and workflow) exited 0 in fresh folders with Python paths cleared and Qt offscreen. Only `sessions.sqlite3` appeared in their data directories. ZIP integrity and file-name exclusions passed for `dist/release-5c82f52/Rabu-Windows.zip` (180 files, 50,818,594 bytes). SHA-256 is `bf5e3091ce95f828ad121b5c51c97f195cd9e2f5c6dcd5801efba2f9c41d09b8`.

The resource script reported 4.1 MiB for its Python process. Discard this value for app budgeting because it may reflect the launcher. Independent measurements verified Qt6Core.dll in the packaged Rabu process. After a five-second warm-up, ten one-second hidden offscreen idle samples averaged 67.78 MiB working set (66.28 to 68.30 MiB), with 42.55 MiB final private memory and 0.03125 CPU seconds over the sample. No model inference or foreground rendering was measured.

Outstanding checks include a clean machine, physical mixed-DPI displays, notification area interactions, real provider timings and forced process interruption during writes. Earlier measurements below belong to separate builds.

## Source verification on the 3D branch

On 2026-12-13 the source tree at `21d1269` included the companion changes from `f8bf1b6`. Ruff lint passed and all 77 files under `src` and `tests` passed the format check. The offscreen suite passed all 136 tests in 17.76 seconds using a fresh pytest temporary directory and a 50 ms Python thread switch interval for that test process.

Two earlier runs stalled during desktop tests. A diagnostic trace placed one stall in Qt style refresh inside `_session_controls`. The cause remains open. The successful retry used `sys.setswitchinterval(0.05)` without changing application code.

The [reminder checks](TESTING.md#companion-regression-checks) cover scheduling, persistence and demo isolation. The [README screenshots](../README.md) show demo widgets rendered offscreen. This round did not rebuild the Windows package, test time-based notification delivery on a physical desktop or repeat live provider checks.

## Earlier acceptance build

The executable is `dist/acceptance/Rabu/Rabu.exe`. The ZIP at `dist/acceptance/Rabu-Windows.zip` contains 180 files and is 50,795,853 bytes. SHA-256 is `9775f83afc54318a2f622714d5657e30d9a4577421d3a389c3e8265f489f554c`. ZIP integrity passed. Both extracted demo checks exited 0 in separate fresh folders with Python environment paths removed on the development PC.

### Provider and desktop checks

All inputs were generated in memory. No personal screenshot, cloud request or API key was used. A loopback primary used the Gemini request format. Fallback used the installed qwen2.5vl:3b model. Each result passed workflow validation with ten steps.

| Primary condition | Goal selection | Ollama native | Ollama compatible |
| --- | --- | --- | --- |
| Connection refused | Explicit roadmap, blank 320 × 180 image | 55.8 s | 42.2 s |
| Three HTTP 503 responses | “Walk me through…” without checkbox, blank 800 × 450 image | 41.1 s | 49.5 s |
| Connection refused | “Please walk me through…” without checkbox, synthetic 1280 × 720 Python syntax error | Untested | 29.3 s |

These are single end-to-end measurements. No genuine Gemini incident was observed. The original private workflow and sustained load remain unverified.

- All 134 tests passed. Ruff formatting and lint passed.
- The offscreen demo study session ran for 900.14 seconds on the real Qt timer. The in-memory notebook credited exactly 15 minutes and the timer stopped. No timeout signal was injected or clock accelerated. This run did not test live notification delivery.
- Windows reported one screen at 125%. Native Qt tests checked the four painted edges and transparent center at effective 100%, 125%, 150% and 200% with process-local scaling. A virtual 125% and 150% pair reproduced a screen-switch positioning failure and passed after explicit display binding.
- Native keyboard checks covered Shift+F10, menu arrows, Enter, Space, Tab, Backtab and workflow progression. Windows returned a valid tray icon rectangle. Minimize, a Qt trigger signal and the restore menu action passed. A physical shell click, physical second monitor and independent clean Windows machine remain open.

## Historical build evidence

The earlier executable was `dist/updated/Rabu/Rabu.exe`. The earlier `dist/Rabu-Windows.zip` contains that executable, its dependencies, two demo launchers and a getting-started note. The standard build script still targets `dist/Rabu`.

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

## Review planner build

- 126 tests passed. Ruff formatting and lint passed. The desktop tests include Review planner menu entry, timer completion and cancellation, memory across reopen, weak topics, revision spacing, demo isolation, cursor reactions and the 12-pose gallery.
- Qt decodes the indexed animation atlas to 2,252,800 bytes, down from 8,192,000 bytes before this change. The gallery and tutor share the image. Reviewed the contact sheet and both planner tabs.
- Both Windows packaged demo scenarios exited with code 0. 180 files, 125,705,787 bytes extracted, ZIP integrity verified. SHA-256 6CB8F0850F5AC2BE288D3FFF31AF46E8DCBE849F64C2723699DC874334FF99E5.
- Side-by-side hidden demos measured 97.95 vs 90.52 MiB working set and 1.594 vs 0.266 CPU seconds over 82 seconds after four seconds of warmup. A shorter 20-second trial measured 93.33 vs 91.90 MiB and 0.125 vs 0.141 CPU seconds. CPU results vary with timing and window visibility. No general speedup is inferred. Focus completion was simulated without waiting for a real study session.
