# Testing Strategy

## Reproduce the checks

From the repository root with the project environment activated, run the following in PowerShell.

```powershell
python -m ruff check src tests
python -m ruff format --check src tests
python -m pytest -q
```

For the packaged self-checks, point `$exe` at the extracted executable or the current workspace build. Each run writes local test history in its working directory.

```powershell
$exe = (Resolve-Path .\dist\updated\Rabu\Rabu.exe).Path
foreach ($scenario in 'bug', 'workflow') {
    $run = Start-Process -FilePath $exe -ArgumentList '--verify-demo', '--scenario', $scenario -Wait -PassThru
    if ($run.ExitCode -ne 0) { throw "Failed $scenario with exit code $($run.ExitCode)" }
}
```

The packaged checks exercise Qt controls with local fixtures. They do not verify cloud availability or clean-machine layout. See [release evidence](RELEASE_EVIDENCE.md) for actual results and [the demo script](DEMO_SCRIPT.md) for interactive steps.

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
