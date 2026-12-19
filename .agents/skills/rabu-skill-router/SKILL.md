---
name: rabu-skill-router
description: "Consult this first whenever a Project Rabu request is broad, ambiguous, multi-step or spans specialties and no specific skill is named. Automatically select and sequence the right skills for ideas, feasibility, pitches, AI quality, privacy, engineering, releases, editing or Fird motion."
---

# Rabu skill router

Read `docs/PROJECT_CONTEXT.md` first. Respect a named skill and the requested deliverable. For an unnamed request, infer intent from the outcome, choose the smallest useful route and announce it in one line before continuing immediately.

Example announcement: "I'll use rabu-prompt-eval to diagnose the missed steps, then rabu-release-qa to check for regressions."

Load the chosen instructions from `../<skill-name>/SKILL.md` relative to this file. Apply them yourself in order. Never ask the user to choose skills. Preserve explicit scope, branch and consent limits. A routing decision grants no new permissions.

## Intent-to-skill routing matrix

| Requested outcome | Primary skill |
| --- | --- |
| Answer a question about Rabu or Fird, fact-check a judge's claim, compare current capabilities or costs | `rabu-researcher` |
| Feature ideas, what to add or avoid, PRDs, UX flows, prioritization | `rabu-product-manager` |
| Positioning, pitch decks, demo narratives, pricing, unit economics, market angles | [optional pitch guide](../../reference/rabu-startup-strategist/SKILL.md) |
| System design, module boundaries, refactors, SQLite, storage or desktop performance | `rabu-architect` |
| System prompts, Ollama latency or timeouts, JSON schema drift, mode or highlight accuracy | `rabu-prompt-eval` |
| Consent, OCR or secret redaction, `.data/` privacy, HTTP and credential safety | `rabu-security-auditor` |
| Packaging an .exe, pytest, Ruff, DPI scaling, RAM or CPU benchmarks, `docs/RELEASE_EVIDENCE.md` | `rabu-release-qa` |
| Opt-in file diffs, patch previews, AST verification or rollback safety | `rabu-copilot-governor` |
| Fird sprite atlas, Blender poses, emotion gallery or animation frames | `rabu-animation` |
| Concrete PySide6 layouts, control styling and accessibility review | `rabu-design-lead` with [desktop design guidance](../../reference/frontend-design/GUIDE.md) |

## Multi-skill chaining rules

1. **Should we build X?** Start with `rabu-product-manager` for pain, evidence, smallest addition and bloat. Pass the proposed slice to `rabu-architect` for feasibility and boundaries. Add `rabu-security-auditor` if capture or storage is involved. Return one recommendation and constraints. A feasibility question does not request implementation.
2. **Prepare a demo or pitch for an audience.** Use [optional pitch guide](../../reference/rabu-startup-strategist/SKILL.md) for adaptation, then `rabu-release-qa` to check claims against `docs/RELEASE_EVIDENCE.md`. Verify build and conditions. Remove or qualify unsupported metrics. Do not rebuild for a narrative alone.
3. **Fix or upgrade AI guidance.** Use `rabu-prompt-eval` to reproduce with synthetic inputs and isolate the change, then `rabu-release-qa` for relevant regressions. Separate first-step timing from completed guidance.
4. **Implement safe code editing.** Use `rabu-copilot-governor` for opt-in, preview and rollback requirements, then `rabu-security-auditor` for data and path checks, then `rabu-architect` to implement within the reviewed boundaries. Preserve read-only Tutor behavior.

Carry forward the user goal, constraints, decisions, unresolved risks and evidence. Avoid duplicate tests or repeated introductions. Synthesize one answer with checks actually run.

## Gotchas / Anti-Patterns

- For pure brainstorming, use only the relevant product or strategy skill. Skip engineering and QA unless implementation or verified release claims are requested. Treat an explicit feasibility decision as a separate intent.
- Route performance design to architecture and measurement to release QA. Distinguish concept-level UX from concrete visual work.
- Never route back to this router or load every skill by default. If a resource is missing, identify the gap and complete independent work.
- Do not start an analysis, contact a provider, change files or publish anything merely because a skill mentions it. Keep explicit one-shot consent, local masking, offline demos and confirmed Co-Pilot diffs intact.
