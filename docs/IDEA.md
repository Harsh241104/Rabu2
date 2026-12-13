# Project Rabu — Idea Specification

## One-line idea

Project Rabu is a privacy-first Windows desktop learning and software-workflow companion that analyzes user-approved screenshots and provides step-by-step guidance through a lightweight PySide6 desk pet.

## Problem

Learners and builders often get stuck while debugging code or following complex software workflows. Generic chat tools can provide large, unexplained answers, but they do not guide the user through the problem in context or preserve a simple learning progression.

Rabu should help users understand and complete work without immediately spoiling the solution.

## Target users

- Self-paced students studying technical documentation.
- Developers debugging isolated errors.
- Builders and creators following multi-step desktop workflows.
- Evaluators evaluating an interactive AI-assisted desktop workflow.

## Proposed solution

Rabu runs as a lightweight, frameless Windows desktop companion. The user opens **Analyze** and explicitly approves a screen capture or selected image. Rabu uses a configured online or local AI provider to understand the visible coding or software-workflow context, then selects one of two guidance modes:

1. **Simple/Bug Mode** — uses a strict four-level Socratic hint ladder for isolated bugs and errors.
2. **Complex Workflow Mode** — creates a basic 10–20 step roadmap, explicitly lists advanced features and settings being ignored, and guides the user through one step at a time with screen highlights.

The desktop generates structured plans through a configured provider. Saved plans, progress, history, summaries and demos work offline. Research from official documentation and tutorials is an optional future milestone. See [the implementation plan](../PLANS.md) for delivery status.

## Core user experience

```text
User opens Rabu
  → Rabu displays Fird, a small animated desktop companion
  → User opens Analyze, optionally describes a goal and approves screen capture or an image file
  → Local privacy checks prepare the approved screenshot
  → Configured provider classifies the situation as Simple/Bug or Complex Workflow
  → Rabu validates the response structure
  → Rabu shows a hint or roadmap step
  → Rabu highlights the relevant area when a valid target is available
  → User requests the next hint or completes the next step
  → Rabu generates a session summary
```

## Guidance modes

### Simple/Bug Mode

For isolated coding errors, compiler messages, or small technical problems, Rabu follows this ladder:

1. **Level 1 — Subtle nudge:** Ask a targeted question or point toward the relevant concept.
2. **Level 2 — Core concept:** Explain the underlying idea without giving the exact fix.
3. **Level 3 — Structural clue:** Identify the relevant code structure, line, or correction pattern.
4. **Level 4 — Full resolution:** Show the complete explanation and solution only when requested.

Rabu must not jump to Level 4 by default.

### Complex Workflow Mode

For multi-step tasks such as Blender animation or software configuration, Rabu must:

1. Identify the user's likely goal and current step.
2. Generate a basic roadmap containing approximately 10–20 steps.
3. Explain the expected outcome of each step.
4. Explicitly list advanced features, settings, and optimizations intentionally ignored.
5. Present only the current step initially.
6. Highlight the relevant screen area when possible.
7. Wait for the user to continue before revealing the next step.
8. Allow the user to repeat the current instruction without losing progress.

## Privacy and AI policy

- Windows is the only supported platform for the MVP.
- Screenshots are analyzed only after the user clicks **Analyze**.
- Rabu must not continuously capture or upload the screen in the MVP.
- A local redaction layer should mask obvious secrets such as API keys, passwords, and tokens before cloud submission.
- AI providers are pluggable; no single vendor is required.
- A provider may be a free online service, a user-configured API, or an optional local model.
- `--demo-mode` uses deterministic JSON fixtures without screen capture.
- The application must clearly indicate when a screenshot is about to be sent to the cloud.
- Online research and generated roadmaps must be stored as validated local data for offline continuation.
- Offline mode must not attempt network access once the user switches to it.
- Tutor Mode must not edit project files.

## Avatar and interface

Fird uses locally rendered character frames in a frameless PySide6 window. The pet menu provides reminders, focus sessions, spaced review and practice, a motion gallery, quiet mode and tray controls. Time-based greetings use text. The optional sleep sound is local. The web UI is an archived prototype. The desktop includes optional task input, approval actions, provider settings and status, hint and roadmap controls, progress, highlights, saved plans, local history and a Python syntax checker. Verification parses snippets without executing them or confirming that a workflow step succeeded.

## Operating modes

### Tutor Mode

- Enabled by default.
- Provides hints, explanations, roadmaps, and summaries.
- Cannot modify project files.
- Uses the four-level hint ladder for simple bugs.

### Co-Pilot Mode

- Explicitly opt-in.
- May propose a limited diff or patch.
- Requires user confirmation before any file change.
- Is optional for the initial release and should only be implemented if the core workflow is stable.

## Session summary

End Session uses SQLite events to show the task, mode, recorded guidance positions, recent topics and a practice suggestion. The desktop draws a fixed four-stage flow using Qt. General Mermaid and KaTeX rendering and inference about learner difficulties are deferred.

## Final demonstration

The final demo must run in `--demo-mode` and, when configured, with an enabled online provider.

### Demo A — Coding bug

- Select the deterministic broken Python function fixture.
- User opens Analyze, optionally describes a goal and approves screen capture or an image file.
- Rabu identifies Simple/Bug Mode.
- Rabu demonstrates the four Socratic hint levels.
- The user reaches the solution without receiving the full answer immediately.

### Demo B — Complex workflow

- Select the deterministic Blender workflow fixture.
- User opens Analyze, optionally describes a goal and approves screen capture or an image file.
- Rabu identifies Complex Workflow Mode.
- Rabu creates a 10–20 step basic roadmap.
- Rabu lists advanced features and settings intentionally ignored.
- Rabu highlights and explains one step at a time.
- Rabu ends with a session summary.

## Main features for the MVP

1. Windows desktop shell.
2. Lightweight PySide6 desk pet with local animation frames.
3. User-triggered screenshot analysis.
4. Local secret redaction before cloud analysis.
5. Provider-neutral online/local AI adapter.
6. Provider-generated plan from an approved image and optional task.
7. Structured plan cache for offline continuation.
8. Deterministic `--demo-mode` fallback.
9. Simple/Bug Mode with four-level Socratic hints.
10. Complex Workflow Mode with 10–20 step roadmaps.
11. Ignored-features/settings disclosure for complex workflows.
12. One-step-at-a-time guidance and screen highlighting.
13. Tutor Mode with no file editing.
14. Optional Co-Pilot Mode proposal/diff flow if time permits.
15. SQLite session history.
16. End-of-session summary.

## Out of scope for the first version

- macOS and Linux support.
- Continuous automatic screen monitoring.
- Automatic webcam monitoring.
- Voice input and voice output.
- Heavy 3D or VRM avatars.
- Fully autonomous file editing.
- Always-on background cloud analysis.
- Dependence on a specific AI vendor.
- GPU-dependent local models.
- Complex vector memory and large-scale personalization.
- Supporting every desktop application.

## Success criteria

- A new user can launch the app and understand what Rabu does immediately.
- Both demo scenarios work without API keys using `--demo-mode`.
- A configured provider works when online.
- The core pet, cached plans, and demo flows work when offline.
- Screenshots are never submitted without explicit user action.
- Temporary screenshots are deleted after analysis or failure.
- Simple/Bug Mode follows the four-level hint ladder.
- Complex Workflow Mode produces a usable 10–20 step roadmap and discloses ignored complexity.
- The user can advance through guidance one step at a time.
- Tutor Mode does not modify project files.
- The application remains lightweight enough for the target idle resource budget.
- A standalone runnable release and live demo path are available.

## Product strengths

Rabu is not just a chatbot or a screen-reading assistant. Its differentiators are:

- Explicit user-controlled privacy boundary.
- Socratic guidance instead of answer dumping.
- Separate handling for small bugs and complex workflows.
- Honest disclosure of intentionally ignored complexity.
- A memorable lightweight native desk pet.
- A deterministic offline demo that proves the complete product loop.

## Risks and assumptions

- Accurate screen-region highlighting may be difficult across different Windows display scales.
- Any enabled AI provider may misunderstand screenshots or classify the wrong guidance mode.
- A 10–20 step roadmap may be too detailed or too generic without enough context.
- Cloud latency may interrupt the desktop interaction.
- Text patterns and Windows OCR may miss unusual or obscured secrets.
- The target memory and CPU budget may require limiting animations and background work.
- Online provider behavior may differ from deterministic demo behavior.

## Open questions

- How reliably do highlights align across Windows display scales and applications?
- How can local providers follow the requested mode within the configured timeout?
- Which official sources should the optional research feature support first?

See [testing](TESTING.md) for the acceptance checklist and [release evidence](RELEASE_EVIDENCE.md) for recorded results.
