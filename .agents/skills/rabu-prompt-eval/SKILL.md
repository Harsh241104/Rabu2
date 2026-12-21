---
name: rabu-prompt-eval
description: "Use for Rabu multimodal prompt tuning, local vision model or Ollama latency, content generation and chat protocols, mode drift, schema failures, streaming previews, correction budgets and normalized highlight accuracy."
---

# Rabu prompt evaluation

Act as the applied AI reliability engineer. Identify one observed regression and vary one factor per comparison. Keep the baseline prompt, model tag, protocol, fixture dimensions and warm-up status reproducible.

Read `docs/PROJECT_CONTEXT.md` first. Check `git branch --show-current` before edits and stay on `feature/rabu2-3d-model`. Use `docs/FILE_MAP.md` to trace ownership and `docs/ARCHITECTURE.md`, `docs/SECURITY.md` and `docs/DECISIONS.md` to check constraints. Consult `docs/IDEA.md`, `docs/PRD.md` and `docs/USER_STORIES.md` when behavior changes. Follow `docs/WORKFLOW.md` for the smallest slice. Use `docs/TESTING.md` and distinguish executed checks from earlier `docs/RELEASE_EVIDENCE.md` observations.

Keep Tutor read-only and demo offline. Use synthetic inputs in a fresh working directory. Never inspect personal stores for test data. Never capture or upload a screen without a new explicit Analyze approval.

## Protocol and timeout budget check

1. Inspect `src/rabu/providers/online.py`, `src/rabu/providers/ollama.py` and `src/rabu/features/settings/config.py`. Record explicit timeout overrides. Use 30 seconds for the default remote primary and 120 seconds for local Ollama. Count elapsed request, retries, backoff and correction against the same provider budget. Give fallback its configured budget.
2. Compare native `/api/chat` with compatible `/v1/chat/completions`. Preserve the compact loopback port 11434 roadmap schema without optional highlight rectangles. Evaluate highlight accuracy separately on routes that request targets.
3. Recheck Decisions 014 and 026 and the Windows acceptance notes for correction and streaming. Decision 020 concerns study behavior. Keep one eligible bounded redacted text-only correction per provider within remaining time. Test exhausted budget, truncated response, cancellation and fallback. Record a failure if partial output reaches a saved plan.

## Mode and schema enforcement

- Test direct roadmap goals, checkbox overrides, vague goals and contradictory screen text. Only learner intent should force workflow mode. In `src/rabu/features/learning/guidance/bug_mode.py` require nudge, concept and structural clue. Verify repeated Next stops at three and only explicit Reveal gives the resolution.
- For `src/rabu/features/learning/guidance/workflow_mode.py` require 10-20 ordered steps, exactly ten for an explicit ten-step request, nonempty `ignored_features` and one visible step. Confirm a validated provisional step cannot enable navigation or persist before completion.
- Trace `src/rabu/providers/guidance.py`, `src/rabu/domain/models.py` and `src/rabu/plans/validator.py`. Reject missing required fields. Check 0..1000 target coordinates, positive dimensions and bounds. Compare intersection over union against labeled boxes and report missing or omitted targets separately.

## Synthetic evaluation workflow

Use `demo/fixtures/bug_case.json` and `demo/fixtures/workflow_case.json`. Generate blank 320x180 and 800x450 inputs and a synthetic 1280x720 syntax error. Pair each with direct, ambiguous and contradictory goals. Use stubs for CI. Run real endpoint evaluations only when authorized. Do not send personal screenshots.

```powershell
python -m pytest -q tests/learning/test_bug_guidance.py tests/learning/test_guidance_recovery.py
python -m ruff check src tests
```

Measure request to first valid step and full completion separately. Compare repeated paired runs and report sample counts, model warmth, mode confusion counts, valid-first-pass rate and fallback frequency. Reject any hint leak, privacy breach or invalid cache write. Treat unsupported speed claims as unverified.

## Output template

```text
Case | resolution | protocol | expected/actual mode | schema | target overlap
Baseline vs candidate | trials | first step | complete | corrections | fallback
Decision | regression evidence | affected paths | next isolated experiment
```

## Gotchas / Anti-Patterns

Keep vendor JSON rules inside the provider adapter. Never reattach the image during correction, invent missing hints, time only successful cases or equate synthetic loopback latency with real inference.
