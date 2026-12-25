# Windows release evidence

Updated 2026-12-25

## Submission checks on 2026-12-25

The source passed all 301 tests with offscreen Qt, Ruff lint and formatting for 134 files and strict mypy for 71 application files. The keyboard, desktop acceptance and demo verification cases passed ten checks per configuration at effective 100%, 125%, 150% and 200% on one Windows display, then on the virtual mixed-scale pair. A narrow-window regression test exposed a 120-pixel cap on the status label. Removing that cap let the tutor scroll through the complete error. Opening Analyze by keyboard starts no service or capture. Escape preserves the task field and the second guidance item. Separate tests cover text entry, modal dialogs and focus in an unrelated Qt window.

Local Ollama `qwen2.5vl:3b` on the native loopback route received an 800 × 450 synthetic Python division error and a blank image paired with a Windows virtual environment goal. Two baseline runs returned four questions without a concrete fix in 14.3 and 24.6 seconds. Two workflow runs showed first steps at 41.5 and 3.9 seconds and completed in 77.1 and 37.2 seconds with repeated instructions. Trials overlapped other checks. A candidate prompt gave incorrect advice and was discarded. [Decision 043](DECISIONS.md#decision-043---check-keyboard-access-and-incomplete-guidance-before-submission) records the validation change. Use the fixed demo lessons for a predictable presentation. Live guidance still needs human review.

## Windows 0.1.2 verification on 2026-12-24

Tested commit `68fcc584fc34197bbb4e6036109f778f6ae61ce8` on Windows 11 Home
build 26300, Python 3.13.5, PySide6 6.12.1, PyInstaller 6.22.3 and WiX 3.14.1.
Local test packages are in `dist/qa-1224-68fcc58`. Both SHA-256 sidecars matched.

| Local artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Rabu-Windows.zip | 49,555,053 | `aa2edb81aac27f8ff0fa44a34a4002761a972d99853a5794a0bcbb7dd29f8c51` |
| Rabu-0.1.2.msi | 49,430,528 | `9b1d21969b48435dbc9e2903809f0fe83bb3f3d7cc402621cea4ea4259621253` |

- **Source.** Ruff lint and formatting passed for 134 files, strict mypy passed for 71 application files and all 294 offscreen tests passed. The first isolated pytest invocation could not import `scripts`. Adding the checkout root to the test process's `PYTHONPATH` fixed collection. Packaged checks cleared that variable.
- **Local packaging.** The PowerShell wrapper stopped on redirected PyInstaller diagnostics after collection. Resumed the verification block of `build_windows.ps1 -Verify` against the collected files. Archive integrity, required assets, private path exclusions and the pinned WiX check passed. Windows Installer administrative extraction returned 1619 from the workspace. A hash-verified copy extracted successfully under the Windows temp folder. All 196 runtime files matched the extracted ZIP by SHA-256. Bug and workflow self-checks exited 0 from both extractions. Each wrote only `.data/sessions.sqlite3` in its fresh working directory.
- **Fresh Windows runner.** [Windows checks](https://github.com/Harsh241104/Rabu2/actions/runs/51546162952) independently built this commit, checked the ZIP and built the MSI. A second runner verified the CI installer digest, installed per user, passed both installed demo checks and uninstalled successfully. CI built its own artifacts. The hosted image includes development tools and network access.
- **Display and tray.** Both desktop acceptance tests passed on one native 125% screen at effective 100%, 125%, 150% and 200% using Qt multipliers 0.8, 1, 1.2 and 1.6. An absolute Windows path in the offscreen platform option failed. The relative fixture path loaded two verified screens at 125% and 150%, with the left screen at (−1920, 120). Both tests passed there, including the transparent center and all four highlight edges. Separately, Windows UI Automation invoked the actual Rabu notification icon in the hidden icons panel. The source demo restored the same session and reopened at Hint 2.
- **Privacy.** Native Windows OCR masked seven synthetic sensitive rows across two images, preserved three ordinary rows and rejected a blank image. The suite verified that an OCR failure stops cloud fallback before transport. No desktop pixels were captured or sent.
- **Local provider fallback.** A bound, non-listening loopback port refused the primary connection. Live local Ollama `qwen2.5vl:3b` received a generated white 320 × 180 PNG and a request for ten steps to use a Python virtual environment on Windows. Each route used a 120-second fallback budget and returned ten validated steps with ignored features. Both previews matched their final first step. One trial per route in the order below, without controlling model warmth. Elapsed times include primary failure. These trials establish schema recovery only.

| Local route | First preview | Complete | Ignored features |
| --- | ---: | ---: | ---: |
| `/api/chat` | 68.50 s | 82.64 s | 3 |
| `/v1/chat/completions` | 33.26 s | 46.37 s | 2 |

The extracted offscreen demo loaded Qt6Core.dll in PID 30428. After six seconds
of warm-up, 16 samples over 75.3 seconds showed 65.9–69.9 MiB working set,
39.2–43.3 MiB private memory and 0.266 CPU seconds consumed. Memory settled
near 69.8 MiB working set. This idle sample excludes inference.

**Release decision.** Keep these unsigned artifacts for testing. Missing code
signing is a high distribution risk because Windows may block launch. No
current signing certificate was found. The long wait for a preview is a medium
usability concern. Physical mixed-scale capture, a clean offline PC without
development tools, a genuine primary outage and the originally reported
workflow with fresh Analyze approval remain open. No release was published.

## Fird hackathon preview

Local working tree on `feature/rabu2-3d-model`, based on `444eadf`. Windows 11 build 26300, Python 3.13.5, PySide6 6.12.1, PyInstaller 6.22.3. Nothing was published.

- Ruff lint and formatting passed for 92 files. Strict mypy passed for all 60 application files. All 287 tests passed in an isolated working directory with offscreen Qt. An earlier run checked a new page before Qt showed its children. The regression now waits for the focus button to appear.
- All 27 selected tests passed separately at 100%, 125%, 150% and 200% and on the virtual mixed-scale pair. These covered Home, the planner, demo sessions, the synthetic overlay and the desktop acceptance tests. The offscreen restore path is not a physical tray click.
- The build under `dist/fird-stage` passed archive validation and both extracted demo checks. Both checks also exited 0 in the extracted presentation kit with separate working directories. Each created only the local session database. The demos use public fixture data, with no provider calls or screen capture.
- The static site occupies 521,766 bytes across 24 local files. With Chrome offline, the extracted site passed both walkthroughs at 1440 and 390 px, including the explicit reveal, restart, switching lessons, restoring progress, animation pause and mobile navigation. Checked document width at 13 sizes between 320 and 1920 px. These checks cover layout and behavior. No claim of improved CPU or RAM usage is made.
- The local ZIP is unsigned. Windows may block it. Public distribution, clean-machine installation, physical mixed-scale monitors, native tray activation, live-provider quality and genuine outage recovery remain unverified for this build.

| Local artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Rabu-Windows.zip | 49,549,337 | `356e67393afb5501ddb4e9595bfca7bcbdc5d6747eb96116ab9c553521c0faa2` |
| Fird-Website.zip | 489,623 | `4231375732757c8a576d43a731737986474e702cae014b921404eb45a3fac701` |
| Fird-Hackathon.zip | 50,040,504 | `5f10a5ade5b65738ee674d4924faa72c0cb239d4f56cf8d8f2a8f0dc5f0cc3a8` |

## Companion Home cleanup verification

Source at `54e99b7` passed Ruff lint and formatting for 91 files, strict mypy
for 60 application files and 284 offscreen tests. The baseline at `51e50d5`
passed 268 tests. The [10-second walkthrough](screenshots/companion-home.gif)
uses offscreen Qt widgets and a built-in bug fixture with an illustrative pointer.

On Windows 11 build 26300 with Python 3.13.5 and PyInstaller 6.22.3,
the first packaging invocation stopped when Windows PowerShell treated
redirected build diagnostics as errors. A direct run in a fresh output
folder passed archive validation and both extracted ZIP demo checks.
The local ZIP was 49,547,966 bytes with SHA-256
`d7d8097fcdc5c228673f4dcf79152575065a8e73e8d4581eac92d218c6823047`.
This check did not publish a release, install an MSI, contact a live
provider or exercise physical displays.

## Local 0.1.2 Companion Home candidate

Built from the working tree on `feature/companion-home` based on
`9b7b88b05fc99c5eaec521209f62f04d28be0330`. Windows 11 build 26300,
Python 3.13.5, PySide6 6.12.1, PyInstaller 6.22.3 and WiX 3.14.1.
Use `dist/companion-0.1.2-rc` for the two local test artifacts. Nothing
was published. The first sandboxed MSI in `dist/companion-0.1.2` produced
WiX LGHT1032 when resetting file permissions. The fresh build from the
same verified ZIP completed without that warning.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Rabu-Windows.zip | 49,547,000 | `a2a86a52d96f88ab2f3c8e7b49c46bd428e55fa003dbb67e2bb41f7288772129` |
| Rabu-0.1.2.msi | 49,422,336 | `2c105e098b5beb4c54d3e4c93f241d90e689bcb9f0615aaca2c5cfa8f472a0bb` |

- Ruff check and format passed for 91 files. Strict mypy passed for 60 source files. Final offscreen suite passed 268 tests. An earlier test assumed a click still opened the tutor. Another looked up the exam menu by its ellipsis instead of its accessible name. Both tests were corrected and rerun.
- All 22 Home and desktop acceptance tests passed separately at 100%, 125%, 150% and 200% in offscreen Qt, and again with the virtual mixed-DPI pair. The native Windows display reported 1536 × 864 logical pixels at 125%. All 22 passed at native 125% and at effective 100%, 150% and 200% using process-only multipliers 0.8, 1.2 and 1.6. Qt reported ratios of 1.0, 1.5 and 2.0 respectively. Tray activation uses an automated signal.
- Reviewed the [Home render](screenshots/companion-home.png) from a synthetic Qt widget. The 340 px layout elides long names. Checked keyboard navigation from the pet through Home and Learn to a demo hint.
- Built with `build_windows.ps1 -Verify`. Archive integrity, private path exclusions and asset checks passed. Both demos in the extracted ZIP exited 0. The MSI was built with `build_installer.ps1` and the pinned WiX archive. Both SHA-256 sidecars matched. Administrative extraction of the MSI yielded 196 runtime files byte-identical to the ZIP. Both extracted MSI demos exited 0 in fresh working directories. Each produced only the local session database. These runs used no real screen capture or live provider.
- **High severity distribution blocker.** No trusted code-signing certificate was available. Both artifacts are unsigned and Smart App Control may block them. Keep Windows protections on. Separate clean-PC install, upgrade, removal, interactive tray and physical mixed-monitor checks remain pending. Administrative extraction does not exercise registration or Start menu shortcuts.

## Codex Evidence Pack

Start with the [live demo](https://meet-fird.vercel.app/#demo) or the
[Windows v0.1.2 beta](https://github.com/Harsh241104/Rabu2/releases/tag/v0.1.2).
The [public repository](https://github.com/Harsh241104/Rabu2) includes
[agent instructions](../AGENTS.md), [commit history](https://github.com/Harsh241104/Rabu2/commits/master/),
[tests](../tests/README.md) and [setup instructions](../README.md#run-on-windows).
The latest source includes checks added after the downloadable beta.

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
| 3 · Build | Encode approved captures in memory and recover reminders | `35814fb` and `0026559`, [capture](../src/rabu/desktop/capture.py), [reminders](../src/rabu/features/reminders/store.py) |
| 4 · Test | Exercise hints, recovery and offline scenarios | [Bug ladder](../tests/learning/test_bug_guidance.py), [recovery](../tests/learning/test_guidance_recovery.py), [demo tests](../tests/demo/test_demo_application.py), [rerun](#independent-local-checks) |
| 5 · Review | Check cancellation, consent boundaries and confirmed edits | `e72802c` and `5c82f52`, [security rules](SECURITY.md), [patch tests](../tests/copilot/test_patch_engine.py). No independent reviewer is claimed. |
| 6 · Document | Explain capture boundaries and record design choices in `719b81b` and `14e802d` | [Architecture](ARCHITECTURE.md), [decisions](DECISIONS.md), [tutor screenshot](screenshots/tutor.png). The image shows layout only. |
| 7 · Ship | Package and replay both Windows demos | [Build script](../scripts/build_windows.ps1), [demo script](DEMO_SCRIPT.md), [archive check](#independent-local-checks). [Published ZIP](#windows-release-v010). |
| 8 · Automate | Repeat quality checks and measure resource use | [Quality script](../scripts/check_quality.ps1), [resource script](../scripts/measure_resources.ps1), [test commands](TESTING.md). [Workflow](../.github/workflows/windows.yml) and [successful master run](https://github.com/Harsh241104/Rabu2/actions/runs/49270545206). |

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

On 2026-12-14 the local Rabu session recorded `gpt-6.3-astra` with `low`
effort for these tool calls. Times are UTC. These records cover specific
tasks only. The original selection rationale remains unrecorded.

| Stage | Time | Recorded action | Corroboration |
| --- | --- | --- | --- |
| Test | 06:53 | Invoke the local quality gate | [Gate](../scripts/check_quality.ps1). The hosted test count below is a separate result. |
| Automate | 11:04 | Inspect the master workflow and download its artifact | [Run #7](https://github.com/Harsh241104/Rabu2/actions/runs/49270545206) |
| Ship | 11:06 | Create the tagged Windows release | [Published assets](#windows-release-v010) |
| Document | 11:06 | Add release links and verification results | [README](../README.md) and this index |

### Windows release v0.1.0

[Release, checksum and synthetic demo tour](https://github.com/Harsh241104/Rabu2/releases/tag/v0.1.0) from
[merged source b2abe75](https://github.com/Harsh241104/Rabu2/commit/b2abe7557316c63617f0cef6607d0eb216796883).
[PR #3](https://github.com/Harsh241104/Rabu2/pull/3) passed [Windows checks #6](https://github.com/Harsh241104/Rabu2/actions/runs/49269195056).
[Master run #7](https://github.com/Harsh241104/Rabu2/actions/runs/49270545206) passed 223 tests and the Windows package verification step.

- Published ZIP size is 53,680,137 bytes.
- SHA-256 is `16b8c6bab152b2410c4f6a6c6c4aa20e5c6f840e9b312f7182dcb3ecfab4df6e`.
- The downloaded CI artifact matched the supplied checksum. The archive verifier passed against the tagged assets with Windows CRLF line endings for both JSON fixtures. The extracted bug and workflow self-checks each exited 0 on the development PC. Independent clean-PC testing is pending.

### Independent local checks

On 2026-12-14 the Windows virtual environment passed Ruff lint and formatting
and **223 tests** with offscreen Qt. This includes seven archive tests.
The [verification script](../scripts/verify_archive.py) checks CRCs, unsafe
names, duplicates, required runtime components and exact source bytes for both
demo fixtures, sound, Classic PNG and 17 Golden sheets.

| Local candidate | Result |
| --- | --- |
| Rabu-Windows.zip | 217 entries, 52,148,193 bytes |
| SHA-256 | `1ea0fbf68716512bc4a2db97f8ac2443b3c29d3413a0e0ffc7af296aacdfd21e` |
| Extracted self-checks | Bug and workflow exited 0 in separate directories |

This hash identifies the local ZIP only. A hosted build may produce different bytes.

### Review findings

- **High, fixed.** An earlier quality script could return success after failed tests if lint passed. [The gate](../scripts/check_quality.ps1) now stops on each nonzero exit. Packaging checks run before artifact upload.
- **Medium, fixed.** The Curious head turn distorted the torso. The revised action holds the spine and arms still, leads with gaze and limits head tilt to 3.5 degrees. The 24 frames were rebaked and the avatar tests exercise both sets of controls.
- **Privacy review.** [AnalysisService](../src/rabu/application/service.py) consumes consent before capture, checks expiry before submission, requires a mask for cloud input and validates provider output. [Boundary tests](../tests/unit/test_architecture.py) use synthetic data. Avatar changes read local frames and retain only the selected avatar key in normal mode. No live OCR, personal screenshots or provider credentials were used in this review.
- **CI failure resolved.** The [first Windows run](https://github.com/Harsh241104/Rabu2/actions/runs/49230841421) stopped after 221 passes and one intermittent region submission failure. A controlled display list now exercises both connected and removed-after-approval cases without touching production consent logic. Physical mixed-DPI displays, real OCR, independent users and clean-machine execution still need verification.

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
- **Independent testing.** Record Windows version, display scaling and both demo results on a clean PC.
- **User validation.** If claiming user outcomes, supply consented, anonymized
  observations, the scenario tested and any resulting change.

### Earlier build records

[December 13 measurements, hashes, limitations and historical builds](https://github.com/Harsh241104/Rabu2/blob/b408facebbb7863f53acefdd58e300bda260b699/docs/RELEASE_EVIDENCE.md#local-simulation-and-release-candidate-2026-12-13)
remain in the pinned history. They apply to those builds only.
