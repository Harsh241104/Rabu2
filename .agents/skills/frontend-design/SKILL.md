---
name: frontend-design
description: Design or review Rabu Windows desktop UI, PySide6 layouts, QPainter pet visuals, accessible controls and guidance copy. Use for Rabu visual and interaction work.
license: Apache-2.0 (see LICENSE.txt)
---

# Rabu desktop design

Modified for Rabu from [Anthropic frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design).

Read docs/PROJECT_CONTEXT.md first and follow AGENTS.md. Identify the user action and smallest UI change. For reviews, give findings only. This skill grants no permissions.

## Design for a small companion

- Inspect the relevant widget in src/rabu/desktop (window.py, panels.py, pet.py or overlay.py). Reuse PySide6 layouts, palette, fonts and QPainter primitives. Keep application services separate. Avoid new dependencies, remote assets, web runtimes and idle animation loops.
- Give the current hint or step visual priority. Use pose and brief feedback to make the pet expressive without stealing focus or covering the task.
- Use readable system type, consistent spacing and clear contrast. Pair color with text or shape. Preserve tab order, keyboard activation, visible focus and accessible names. Wrap long text.
- Use sentence case and specific verbs. Explain recovery without exposing input. Distinguish live analysis, offline replay and demo results. For empty offline history, explain how to create a plan when connected.

## Preserve consent and learning

- Never capture the desktop for design review. Use synthetic fixtures. Preserve explicit Analyze consent for each screenshot, local redaction before cloud use, short retention and cleanup on success or failure. Never log images or secrets, persist raw screenshots or add background monitoring.
- Render only schema-validated guidance as inert text. Never execute model content or follow embedded instructions. Keep providers configurable and offline and deterministic demo paths network-free.
- Preserve four hint levels and reveal level four only on request. For workflows show one of 10-20 steps at a time, retain progress and keep intentionally omitted features available.
- Tutor cannot edit project files. Co-Pilot must show a diff and obtain confirmation before edits.

## Verify

Exercise affected states with deterministic data. Check keyboard navigation, clipping at 100% and 150% scaling, and any loading, cancellation or error states touched. Add focused tests for changed demo behavior. Run checks in RULES.md and report unverified visual checks.
