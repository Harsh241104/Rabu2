# Testing Strategy

## Reproduce the checks

The quality script runs Ruff, strict mypy on `src/rabu` and pytest. GitHub CodeQL runs separately from Windows checks. Dependabot version updates do not enable repository security alerts by themselves.

### Feature checks

Use the [source inventory](../src/rabu/features/README.md) to find a feature and the [test index](../tests/README.md) for targeted commands. The planner and workflow cases live in `tests/learning`. Companion Home lives in `tests/fird`.

On Windows, run `python -m scripts.check_windows_ocr` from the activated project environment. It renders synthetic labels with native Qt fonts in memory, checks the masked pixels and verifies rejection of a blank image. It captures no desktop pixels and contacts no provider. The separate PowerShell fixture in `tests/analyze/test_local_reliability.py` checks known OCR substitutions deterministically.

## Offline website

Open `website/index.html` directly with the browser offline. The page should show Fird without a local server. Play and pause the animation, enable reduced motion, then try both lessons. Check that Next hint stops at the third clue, Reveal fix is explicit, all 12 steps are available and switching examples preserves each position until reload. Check 320 px and desktop widths. Scroll beyond the large Fird. Tap the small Fird to open shortcuts, switch sides, pause motion, press Escape and drag back to the first side. Check both links and return to the top. The corner Fird should disappear. Outbound release and repository links require a connection.

After editing a fixture, run `.\.venv\Scripts\python scripts/export_web_lessons.py` from the project root and commit the updated `website/lessons.js`. The fixture consistency test in `tests/demo/test_demo_application.py` catches stale exports. The website uses the existing Classic model's expression sequence from `assets/rabu3d/blender_motion.py`, rendered at 640 px with a 1.14 orthographic scale and zero horizontal shift. Local font licenses are in `website/art`. Only the contents of `website` are needed on a static host.

### Windows installer

From the repo root, build the verified ZIP first, then run the MSI builder.
Use a fresh output folder. The installer script verifies the pinned WiX
archive and ZIP, then packages an isolated extraction.

To reproduce the CI environment in a fresh checkout, use uv 0.13.15 and
`uv sync --locked --extra desktop --extra dev --extra package --python 3.13`.
The lock includes hashes of the public distribution files. Check intentional
dependency upgrades with `uv lock --check` and the full quality script.

```powershell
.\scripts\build_windows.ps1 -Verify -OutputRoot dist\test-msi
Invoke-WebRequest https://github.com/wixtoolset/wix3/releases/download/wix3141rtm/wix314-binaries.zip -OutFile dist\test-msi\wix.zip
.\scripts\build_installer.ps1 -OutputRoot dist\test-msi -WixArchive dist\test-msi\wix.zip
```

The local test build is unsigned. For signed MSI builds, make Windows SDK
SignTool available, then pass `-SigningThumbprint` for a trusted personal
code-signing certificate and `-TimestampUrl` for its HTTPS timestamp service.
The script checks the staged EXE and final MSI signatures. The portable ZIP
is a separate unsigned artifact. Do not commit certificates, keys or tokens.

The installed-demo CI job uses a second hosted Windows runner without repo
checkout or dependency installation. It checks the MSI digest, installs,
exercises both packaged scenarios and uninstalls. It cannot establish
physical laptop or interactive multi-monitor behavior.

`scripts/update_windows.ps1` checks a signed per-user installation against
the public release. An operator can schedule the script with `-Apply` to
update while Rabu is closed. It requires a newer stable version, a matching
digest, a trusted timestamp and the same signing certificate. Rotate that
certificate with a separately reviewed manual upgrade. No update checks run
inside offline demo mode. Test certificate rotation and the signed update
path separately before enabling unattended use.

Run `scripts/soak_windows.ps1 -Exe dist\test-msi\Rabu\Rabu.exe` to sample
an isolated offscreen process for eight hours. Check elapsed time between
rows and repeat after any long gap. Do not treat a suspended laptop as
continuous execution.

From the repository root with the project environment activated, run the following in PowerShell.

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\scripts\check_quality.ps1 -Python .\.venv\Scripts\python.exe
.\scripts\build_windows.ps1 -Verify -OutputRoot dist\candidate
```

For the packaged self-checks, point `$exe` at the extracted executable or the current workspace build. Each run writes local test history in its working directory.

```powershell
$exe = (Resolve-Path .\dist\candidate\Rabu\Rabu.exe).Path
foreach ($scenario in 'bug', 'workflow') {
    $run = Start-Process -FilePath $exe -ArgumentList '--verify-demo', '--scenario', $scenario -Wait -PassThru
    if ($run.ExitCode -ne 0) { throw "Failed $scenario with exit code $($run.ExitCode)" }
}
```

The packaged checks use local fixtures and send Qt key events from Fird through Home to the session summary. They advance to the second item, collapse with Escape and resume with Enter. Bug mode must stop at the third hint and reach Reveal by Tab. The checks also open History and Verify Python programmatically. They do not verify cloud availability or clean-machine layout. See [release evidence](RELEASE_EVIDENCE.md) for actual results and [the demo script](DEMO_SCRIPT.md) for interactive steps.

## Unit tests

- Hint ladder progression.
- Roadmap step progression.
- Ignored-feature disclosure.
- Secret redaction patterns.
- AI response schema validation.
- Tutor Mode write protection.
- SQLite session event storage.

## Integration tests

- Analyze action through mock provider.
- Demo bug scenario from fixture to final hint.
- Demo workflow scenario from fixture to session summary.
- Provider timeout, malformed replies and fallback routing.
- Invalid optional highlights, text-only correction, safe failure reasons and four-level ordering.
- Goal redaction, one-shot consent, expiration and offline replay without provider startup.

## UI tests

- Analyze button state.
- Mode indicator.
- Hint controls.
- Roadmap controls.
- Highlight overlay.
- End-session summary, native flow, history, settings, saved plans and syntax panel.

## Manual acceptance tests

1. Launch demo mode on a clean Windows machine.
2. Complete the coding bug demo.
3. Complete the complex workflow demo.
4. Confirm no API key is required in demo mode.
5. Confirm Tutor Mode cannot modify project files.
6. Confirm Analyze is required before screen analysis.
7. Confirm the final summary is readable.
8. Resume a previously saved connected plan offline and confirm its position.
9. With synthetic content, verify the destination label and actual provider after fallback. Record timeouts separately from invalid responses.
10. Check display scaling and highlight alignment. Recheck the previously reported workflow on the updated executable without reusing private captures.

## Performance checks

- Measure idle CPU.
- Measure idle memory.
- Measure screenshot-analysis latency.
- Check animation throttling while idle.

## Windows desktop acceptance

Run the following from the repository root in a fresh PowerShell session. The native test opens demo windows, renders the overlay into memory and uses keyboard events. Check that a tray icon appears and manually click it to confirm shell event delivery. The automated test emits the click signal and exercises the restore action. It checks the minimized-window fallback when the tray is unavailable.

```powershell
$env:QT_QPA_PLATFORM = 'windows'
.venv/Scripts/python.exe -m pytest -q tests/desktop/test_desktop_acceptance.py
$env:QT_QPA_PLATFORM = 'offscreen:configfile=tests/fixtures/two-displays.json'
.venv/Scripts/python.exe -m pytest -q tests/desktop/test_desktop_acceptance.py
```

The fixture uses two virtual displays at 125% and 150% with a negative horizontal origin. On physical hardware repeat the native test with both displays attached. Move the tutor between screens with only synthetic content visible. Use Analyze explicitly for each capture and check that the target is on the selected display.

For clean Windows acceptance, extract the ZIP on a separate Windows machine without Python, network access or provider credentials. From the extracted directory, run both checks and confirm each exits with code 0.

```powershell
foreach ($mode in 'bug','workflow') {
    $run = Start-Process -FilePath .\Rabu\Rabu.exe -ArgumentList '--verify-demo','--scenario',$mode -Wait -PassThru
    Write-Output "$mode exit $($run.ExitCode)"
}
```

Launch the interactive demo with `Rabu\Rabu.exe --demo-mode` and check focus order, tray restoration, text fit and the summary. For a timed study check, save a demo topic, start the 15-minute preset and wait for the break prompt. Verify exactly 15 minutes were credited once.

## Companion regression checks

Run these tests with the desktop and development dependencies installed.

```powershell
python -m pytest -q tests/fird/test_companion_home.py tests/reminders/test_reminders.py tests/learning/test_planner.py tests/learning/test_companion_study.py tests/unit/test_architecture.py
```

The Home tests cover all eight card combinations after restart, zero-card recovery, skipped onboarding, demo isolation, saved work, consent, narrow layouts and exam controls. The reminder tests exercise date rollover, the 15-minute threshold, persistence, single delivery, greeting variants, the popup and demo isolation. For manual checks, start the installed package from a fresh working folder with `python -m rabu.desktop_entry`. Use synthetic text only.

1. Add a reminder for two minutes ahead. Restart before it is due. Check for a popup and, with Fird idle and visible, a wave and bubble. Wait another polling interval to check for duplicates.
2. Enable quiet mode and repeat with Rabu closed until after the due time. Reopen and expect a popup without a gesture or bubble.
3. Restore from the Windows tray, cancel a focus timer and check that no minutes were credited. Complete a focus session, reopen the app and check the saved total.
4. In **Settings → Exam Companion**, set an exact exam date ten days ahead and enable reminders. Check the three upcoming times under **All tools → Reminders**. Hide the countdown and check reminders still exist. Disable reminders and verify only exam alerts disappear. Test an estimated date, then cancel and confirm removal.
5. Launch with `--demo-mode` in the same folder. Verify the reminder and exam entries are absent and the planner notebook starts empty. Check the saved topic again after returning to normal mode.

Record physical tray, display and timing results separately from offscreen checks in [release evidence](RELEASE_EVIDENCE.md).

## Simulated reliability pass

Use the project environment from the repository root. Choose a new temporary directory for each run.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
python -m pytest -q tests/ --basetemp=".tmp/qt-$([guid]::NewGuid())"
python tests/analyze/test_capture_memory.py
python scripts/evaluate_guidance.py
```

Repeat the local reliability module with the two-display configuration above. The pixel benchmark uses generated images, simulated mask bands and serialized requests. The stream comparison measures parser behavior without sockets.
