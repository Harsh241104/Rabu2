---
name: rabu-release-qa
description: "Use for Rabu Windows release candidates, PyInstaller packaging, clean-room demos, archive inspection, physical and virtual mixed-DPI displays, Qt stalls, idle RAM and CPU measurements, and release evidence."
---

# Rabu Windows release QA

Act as release engineer. Identify the exact candidate and distinguish source, packaged, simulated and physical checks. Keep existing deliverables safe by building in a dedicated checkout or preserving the old output.

Read `docs/PROJECT_CONTEXT.md` first. Check `git branch --show-current` before edits and stay on `feature/rabu2-3d-model`. Use `docs/FILE_MAP.md` to trace ownership and `docs/ARCHITECTURE.md`, `docs/SECURITY.md` and `docs/DECISIONS.md` to check constraints. Consult `docs/IDEA.md`, `docs/PRD.md` and `docs/USER_STORIES.md` when behavior changes. Follow `docs/WORKFLOW.md` for the smallest slice. Use `docs/TESTING.md` and distinguish executed checks from earlier `docs/RELEASE_EVIDENCE.md` observations.

Keep Tutor read-only and demo offline. Use synthetic inputs in a fresh working directory. Never inspect personal stores for test data. Never capture or upload a screen without a new explicit Analyze approval.

## Pre-package gate

```powershell
git rev-parse HEAD
git status --short
python -m ruff check src tests
python -m ruff format --check src tests
python -m pytest -q
```

Stop on failures. For offscreen Qt contention record the failing test and trace before a diagnostic retry with `python -c "import sys,pytest; sys.setswitchinterval(0.05); sys.exit(pytest.main(['-q']))"`. Retain the original stall in evidence.

## Packaged executable and clean-room verification

Run `.\scripts\build_windows.ps1 -InstallBuilder` when installing the builder is authorized. Omit `-InstallBuilder` if already installed. Inspect `src/rabu/desktop_entry.py` and `src/rabu/desktop/verify_demo.py`. Require both fixtures, `src/rabu/desktop/companion.png`, `src/rabu/desktop/snore.wav` and the full _internal folder. Archive the complete dist/Rabu directory, excluding authoring tools and private stores.

Inspect all archive paths before extraction. Substitute the candidate archive path. Reject forbidden entries, absolute paths and parent traversal. Inspect any unexpected non-runtime files manually.

```powershell
$zip = '.\dist\release-5c82f52\Rabu-Windows.zip'
@'
import sys, zipfile
from pathlib import PurePosixPath
with zipfile.ZipFile(sys.argv[1]) as z:
    for entry in z.infolist():
        path = PurePosixPath(entry.filename.lower().replace(chr(92), "/"))
        if (path.is_absolute() or ":" in str(path) or ".." in path.parts
            or any(x.startswith((".env", ".data", "blender")) for x in path.parts)
            or "rabu3d" in path.parts or path.suffix in {".sqlite", ".sqlite3", ".db", ".blend", ".glb", ".bak"}):
            raise SystemExit("Blocked archive entry")
    if z.testzip() is not None:
        raise SystemExit("Archive corruption")
    print(len(z.infolist()))
'@ | python - $zip
if ($LASTEXITCODE) { throw "Archive failed inspection" }
Get-FileHash -Algorithm SHA256 -LiteralPath $zip
```

Extract the inspected archive into a new directory. In a fresh PowerShell session from its root run the following. Never rely on the original checkout or an installed model.

```powershell
$env:PYTHONPATH=$null
$env:PYTHONHOME=$null
$exe=(Resolve-Path .\Rabu\Rabu.exe).Path
foreach ($scenario in 'bug','workflow') {
    $dir=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
    $run=Start-Process -FilePath $exe -WorkingDirectory $dir.FullName -WindowStyle Hidden -ArgumentList '--verify-demo','--scenario',$scenario -Wait -PassThru
    if ($run.ExitCode -ne 0) { throw "Failed demo $scenario" }
    Get-ChildItem -LiteralPath $dir.FullName -Force -Recurse -Name
}
```

Confirm both `Rabu.exe --verify-demo --scenario bug` and `Rabu.exe --verify-demo --scenario workflow` exit 0. Reject personal data dependencies. Repeat on a clean Windows host without Python, credentials or network before claiming clean-machine acceptance.

## DPI and companion regression gate

In a fresh development shell run the following. Limit physical capture checks to synthetic content with explicit approval.

```powershell
$env:QT_QPA_PLATFORM='windows'
foreach ($scale in '1','1.25','1.5','2') {
    $env:QT_SCALE_FACTOR=$scale
    python -m pytest -q tests/desktop/test_desktop_acceptance.py
    if ($LASTEXITCODE) { throw "Display test failed" }
}
$env:QT_SCALE_FACTOR=$null
$env:QT_QPA_PLATFORM='offscreen:configfile=tests/fixtures/two-displays.json'
python -m pytest -q tests/desktop/test_desktop_acceptance.py
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest -q tests/reminders/test_reminders.py tests/learning/test_planner.py tests/learning/test_companion_study.py
```

Record native device ratios and effective scaling. Adjust the multiplier for a host already scaled above 100%. Check the negative-origin virtual pair, overlay center and borders, actual tray restore, reminder acknowledgement, quiet mode and completed-only focus credits separately.

## Resource budget and evidence template

Preserve previous CSV output before running `.\scripts\measure_resources.ps1`. Confirm the sampled PID loads Qt6Core.dll. Reject launcher-only numbers and directly sample the packaged app when needed. Compare like-for-like visibility, warm-up, sampling duration and inference state. Treat historical 90-96 MiB idle working set, minimal idle CPU and 2,252,800 decoded atlas bytes as reference observations. Investigate regressions before recommending release.

```text
Commit | build flags | Windows and Python versions | file count | ZIP bytes | SHA-256
Lint | format | test counts | demo exit codes | isolation and asset checks
DPI and origin | hardware vs simulation | tray | manual checks pending
PID evidence | warm-up | samples | working set range | private memory | CPU delta
Release decision | blockers | retest owner
```

## Gotchas / Anti-Patterns

Never ship a bare EXE, combine metrics from different builds, silently replace failed results, or call a virtual test physical acceptance.
