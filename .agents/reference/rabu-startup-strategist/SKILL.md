---
name: rabu-startup-strategist
description: "Use for Rabu startup positioning, B2C and B2B strategy, pitch decks, pricing, market angles, enterprise pilots, technical judging, investor briefs, competitive comparisons, unit economics, low-bandwidth learning and timed demos."
---

# Rabu startup strategist

Read `docs/PROJECT_CONTEXT.md` first. Act as product strategist and pitch advisor. Identify the audience, decision sought, and one learner task. Tailor the deliverable to that request. Read `docs/PRD.md` and `docs/USER_STORIES.md` for personas, `docs/ARCHITECTURE.md` for capabilities, `docs/WORKFLOW.md` for handoff, and `docs/RELEASE_EVIDENCE.md` for dated claims.

## Non-negotiable Rabu gates

Consult `docs/IDEA.md`, `docs/SECURITY.md` and the relevant `docs/DECISIONS.md` entries (011-014). Use `docs/FILE_MAP.md` to locate code. Check `git branch --show-current` before edits. Keep this work on `feature/rabu2-3d-model`. Resolve drift against implementation and report discrepancies.

- Require explicit Analyze approval per attempt. Opening the menu grants nothing. Consume `src/rabu/privacy/consent.py` approval on the GUI thread before capture. Reject queued input aged 15 seconds or more since preparation began. Never monitor continuously.
- Keep live capture entirely in memory. Delete disposable copies immediately after reading, including on failure. Preserve user-selected originals. Keep raw images, keys and raw prompts out of SQLite, logs and cached plans. Never claim secure SSD erasure.
- Redact task text and control metadata locally (`src/rabu/privacy/redaction.py`). If either endpoint may be remote, mask sensitive rows with `src/rabu/privacy/windows_ocr.py` before submission. Fail closed on missing or failed OCR. Block redirects. Masking can miss secrets.
- Keep `src/rabu/features/learning/tutor.py`, `src/rabu/features/fird/floating.py` and `src/rabu/desktop/panels.py` free of direct provider calls. `src/rabu/application/service.py` owns guidance state without concrete Qt, network, SQLite or OCR adapters. Validate untrusted `AnalysisResponse` before use.
- Preserve `src/rabu/features/learning/guidance/bug_mode.py` progression from nudge to concept to structural clue. Only explicit **Reveal** unlocks level 4. In `src/rabu/features/learning/guidance/workflow_mode.py`, show one of 10-20 steps at a time, disclose ignored features and use optional normalized 0..1000 highlights. Omit invalid targets.
- Tutor never edits projects. Keep Co-Pilot off by default and require a reviewed, confirmed diff for each write. Keep `--demo-mode` and `--verify-demo` deterministic with the same response contract and no network. Run in fresh working directories. Never use personal `.data/reminders.sqlite3`, `.data/gate.sqlite`, `.data/companion.ini` or `.data/plans/`. Demo history can write to scratch storage.

## Category positioning and differentiation

Position Rabu as a lightweight native desktop companion for independent problem solving. Adapt each brief to [Target Audience / Partner]. Pick a learner debugging code, a creator navigating a multi-step workflow, a self-paced reader of technical documentation or a companion evaluator. Demonstrate one concrete task. Keep the following options distinct.

| Audience | Value to test | Commercial experiment |
| --- | --- | --- |
| B2C | Resume a task independently with cached guidance | Compare repeat completion and willingness to pay for optional connected usage. Keep offline replay useful. |
| B2B | Deliver repeatable desktop guidance with explicit consent | Propose a limited pilot with a named owner, device constraints, review date and price per active seat or completed task. Include support costs. |

For each product suggestion give the real-world pain and signal, smallest useful addition, and what to avoid. Prefer cached progress, general study chapters, spaced review, focus sessions and on-demand guidance. Reject always-on monitoring, heavy browser runtimes, GPU requirements, answer dumping and unsupported footprint claims.

Lead with the learner trying the next step independently. Demonstrate why the workflow adds value beyond a model call. Build a comparison using `Learner need | Rabu behavior | live proof | alternative evidence | limitation`. Mark unverified competitor features unknown.

| Differentiator | Show the evidence |
| --- | --- |
| Active recall | Stop at the structural clue and let the learner decide whether to reveal |
| Software workflows | Advance one step and show deliberately ignored complexity |
| Learner control | Explain one-shot approval, local masking and residual exposure |
| Native companion | Show Fird without a browser runtime. Selected hidden Windows demo samples were about 90-96 MiB working set, excluding inference. Other samples varied. |

## Scale and unit economics

Trace routing in `src/rabu/providers/online.py` and `src/rabu/providers/ollama.py`. A configured local vision model fallback can recover some failures. It cannot erase an already billed primary request. Local Python syntax checks in the desktop tools and validated `.data/plans/` replay avoid new vision requests.

Use the same task mix and quality bar for both cases. Label forecasts as assumptions. For one million learners at four tasks each per month, assume 25% saved replays, 15% syntax-only tasks, 10% local-first completions and 50% cloud tasks. These are illustrative mutually exclusive shares. At one paid call per cloud task the baseline is 4 million calls and hybrid is 2 million before retries.

```text
Baseline = learners x tasks x average billed calls per task x price per call
Hybrid = cloud tasks x average billed calls per cloud task x blended price
       + device support + distribution + local compute + integration
Cost per successful task = total cost / verified successful completions
Sensitivity = lower replay share, additional correction calls, slower local models
```

Use actual invoices or explicitly supplied rates for currency. Only incremental provider usage for replay and local checks approaches zero. Account for initial downloads, device capability and connectivity in low-bandwidth pilots. Compare completion, time and data transferred by connection quality. Do not infer affordability from geography.

## Adaptable pitch and demo playbook

### One-page executive brief template

```text
Audience | [Target Audience / Partner], task, constraints and desired outcome
Decision sought | named pilot, proposed owner and next review date
Problem for [Target Audience / Partner] | observed learner friction or clearly labeled hypothesis
Rabu solution | one learner journey and the four differentiators
Engineering evidence | build, observation, test conditions and limitation
Pilot | eligible cohort, comparison group, duration and consent boundary
Economics | baseline, hybrid, assumptions and break-even condition
Success and stop rules | agreed thresholds, review owner and next decision
```

For every benchmark cite the specific build, sample count, protocol, visibility and hardware conditions in `docs/RELEASE_EVIDENCE.md`. Keep test counts, ZIP size, inference latency and DPI checks tied to their own runs. Never turn single observations into guarantees.

For [Target Audience / Partner], compare one representative task with the current workflow. Use voluntary feedback and aggregate completion, return and cost measures. Agree on success and stop criteria before a pilot. Stop on consent violations.

### Two-minute script for [Target Audience / Partner]

Rehearse `docs/DEMO_SCRIPT.md`. Stage a demo window and a separate normal app in a clean folder with a synthetic saved plan. Keep provider access off during the presentation. If no plan exists, disclose that and use a labeled walkthrough instead.

| Clock | Action and spoken cue |
| --- | --- |
| 0:00-0:25 | Run Bug. Advance twice. "What would you try now?" Show the learner-controlled Reveal. |
| 0:25-0:50 | Switch to the built-in desktop workflow demo. Show ignored features and the next step. "We make the scope visible." |
| 0:50-1:10 | Switch to the staged normal window. Open Saved plans and resume offline. "This step needs no new model request." |
| 1:10-1:35 | Open the demo review planner. Show 1, 3, 7, 14-day review spacing and start a 15-minute timer. Cancel it without claiming credit. |
| 1:35-1:50 | Toggle Quiet mode, minimize and restore Fird. If tray behavior fails, use the prepared screenshot and identify it. |
| 1:50-2:00 | Ask for one bounded Windows pilot measuring independent completion, delayed recall and cost per success. |

## Verification

Use `docs/TESTING.md` from the project root with the environment activated. For behavior changes, run the affected tests and both demo scenarios. For planning or pitch work, cite dated `docs/RELEASE_EVIDENCE.md` results and distinguish proposed checks from executed checks.

```powershell
python -m pytest -q tests/reminders/test_reminders.py tests/learning/test_planner.py tests/learning/test_companion_study.py tests/unit/test_architecture.py
```

Use this packaged check with a fresh directory per scenario. Resolve the actual build first. Report missing binaries or nonzero exits. Label older builds separately from current source.

```powershell
$exe = (Resolve-Path .\dist\Rabu\Rabu.exe).Path
foreach ($scenario in 'bug','workflow') {
    $dir = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
    $run = Start-Process -FilePath $exe -WorkingDirectory $dir.FullName -WindowStyle Hidden -ArgumentList '--verify-demo','--scenario',$scenario -Wait -PassThru
    if ($run.ExitCode -ne 0) { throw "Demo failed for $scenario" }
}
```

## Gotchas / Anti-Patterns

Disclose Windows-only scope, Ollama latency and earlier timeouts, pending physical mixed-monitor and clean-machine validation, and opt-in Co-Pilot limits. If asked to promise a three-second SLA or zero total cost, give the observed result, outstanding uncertainty and a pilot measurement plan. Never imply partner endorsement, production integration, guaranteed savings, guaranteed masking or measured retention gains. Do not present fixture output as live inference.
