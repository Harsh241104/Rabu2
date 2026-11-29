# Testing Strategy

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
- Demo bug scenario from screenshot to final hint.
- Demo workflow scenario from screenshot to session summary.
- Provider timeout and malformed-response handling.

## UI tests

- Analyze button state.
- Mode indicator.
- Hint controls.
- Roadmap controls.
- Highlight overlay.
- End-session summary.

## Manual acceptance tests

1. Launch demo mode on a clean Windows machine.
2. Complete the coding bug demo.
3. Complete the complex workflow demo.
4. Confirm no API key is required in demo mode.
5. Confirm Tutor Mode cannot modify files.
6. Confirm Analyze is required before screen analysis.
7. Confirm the final summary is readable.

## Performance checks

- Measure idle CPU.
- Measure idle memory.
- Measure screenshot-analysis latency.
- Check animation throttling while idle.
