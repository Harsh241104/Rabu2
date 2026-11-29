# Project Rabu — Idea Specification

## One-line idea

Project Rabu is a privacy-first Windows desktop coding and software-workflow companion that analyzes user-approved screenshots and provides verified, step-by-step guidance through a lightweight HTML5 Canvas desk pet.

## Problem

Developers often get stuck while debugging code or following complex software workflows. Generic chat tools can provide large, unexplained answers, but they do not guide the user through the problem in context or preserve a simple learning progression.

Rabu should help users understand and complete work without immediately spoiling the solution.

## Target users

- Students learning programming or technical software workflows.
- Developers debugging isolated errors.
- Creators following multi-step workflows in tools such as Blender.
- Hackathon judges evaluating an interactive AI-assisted desktop workflow.

## Proposed solution

Rabu runs as a lightweight, frameless Windows desktop companion. The user clicks an **Analyze** button to approve a screenshot for analysis. Rabu uses a configured online or local AI provider to understand the visible coding or software-workflow context, then selects one of two guidance modes:

1. **Simple/Bug Mode** — uses a strict four-level Socratic hint ladder for isolated bugs and errors.
2. **Complex Workflow Mode** — creates a basic 10–20 step roadmap, explicitly lists advanced features and settings being ignored, and guides the user through one step at a time with screen highlights.

The first implementation focus is the connected workflow: Rabu can research or generate a plan through an enabled provider, validate it, and cache the structured steps locally. After that path is stable, offline Rabu can replay cached plans, continue step-by-step guidance, run the desk pet, store session history, and complete demo scenarios without contacting any service.

## Core user experience

```text
User opens Rabu
  → Rabu displays a small Canvas desk pet
  → User clicks Analyze
  → Local privacy checks prepare the approved screenshot
  → Configured provider classifies the situation as Simple/Bug or Complex Workflow
  → Rabu verifies the proposed guidance where possible
  → Rabu shows a hint or roadmap step
  → Rabu highlights the relevant screen area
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
8. Allow the user to ask for clarification without losing roadmap progress.

## Privacy and AI policy

- Windows is the only supported platform for the MVP.
- Screenshots are analyzed only after the user clicks **Analyze**.
- Rabu must not continuously capture or upload the screen in the MVP.
- A local redaction layer should mask obvious secrets such as API keys, passwords, and tokens before cloud submission.
- AI providers are pluggable; no single vendor is required.
- A provider may be a free online service, a user-configured API, or an optional local model.
- `--demo-mode` uses local mock responses and pre-recorded screenshots.
- The application must clearly indicate when a screenshot is about to be sent to the cloud.
- Online research and generated roadmaps must be stored as validated local data for offline continuation.
- Offline mode must not attempt network access once the user switches to it.
- Tutor Mode must not modify local files.

## Avatar and interface

The avatar is a small HTML5 Canvas desk pet that transitions between liquid-like and solid ASCII-inspired forms. It should be lightweight, expressive, and require no external 3D or VRM assets.

The initial interface should support:

- Analyze button.
- Current mode indicator.
- Hint or roadmap display.
- Continue, repeat, and reveal-next controls.
- Screen highlight overlay where feasible.
- Tutor Mode and Co-Pilot Mode indicators.
- End-session summary action.

## Operating modes

### Tutor Mode

- Enabled by default.
- Provides hints, explanations, roadmaps, and summaries.
- Cannot modify local files.
- Uses the four-level hint ladder for simple bugs.

### Co-Pilot Mode

- Explicitly opt-in.
- May propose a limited diff or patch.
- Requires user confirmation before any file change.
- Is optional for the hackathon and should only be implemented if the core workflow is stable.

## Session summary

At the end of a session, Rabu should generate a concise summary containing:

- What the user worked on.
- Errors or workflow steps encountered.
- Concepts the user struggled with.
- Hints and roadmap steps used.
- Recommended next practice actions.
- A simple Mermaid diagram where useful.
- KaTeX support where mathematical notation is required.

For the MVP, session memory can use SQLite. Vector memory and long-term personalization are out of scope unless implementation time allows them.

## Final demonstration

The final demo must run in `--demo-mode` and, when configured, with an enabled online provider.

### Demo A — Coding bug

- Display a broken Python function and its error.
- User clicks Analyze.
- Rabu identifies Simple/Bug Mode.
- Rabu demonstrates the four Socratic hint levels.
- The user reaches the solution without receiving the full answer immediately.

### Demo B — Complex workflow

- Display a pre-recorded multi-step software workflow, such as a Blender animation setup.
- User clicks Analyze.
- Rabu identifies Complex Workflow Mode.
- Rabu creates a 10–20 step basic roadmap.
- Rabu lists advanced features and settings intentionally ignored.
- Rabu highlights and explains one step at a time.
- Rabu ends with a session summary.

## Main features for the MVP

1. Windows desktop shell.
2. Lightweight HTML5 Canvas liquid-to-solid ASCII desk pet.
3. User-triggered screenshot analysis.
4. Local secret redaction before cloud analysis.
5. Provider-neutral online/local AI adapter.
6. Online research-to-plan flow.
7. Structured plan cache for offline continuation.
8. Deterministic `--demo-mode` fallback.
9. Simple/Bug Mode with four-level Socratic hints.
8. Complex Workflow Mode with 10–20 step roadmaps.
9. Ignored-features/settings disclosure for complex workflows.
10. One-step-at-a-time guidance and screen highlighting.
11. Tutor Mode with no file editing.
12. Optional Co-Pilot Mode proposal/diff flow if time permits.
13. SQLite session history.
14. End-of-session summary.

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
- Tutor Mode does not modify files.
- The application remains lightweight enough for the target idle resource budget.
- A standalone runnable release and live demo path are available.

## Competition advantage

Rabu is not just a chatbot or a screen-reading assistant. Its differentiators are:

- Explicit user-controlled privacy boundary.
- Socratic guidance instead of answer dumping.
- Separate handling for small bugs and complex workflows.
- Honest disclosure of intentionally ignored complexity.
- A memorable lightweight Canvas desk pet.
- A deterministic offline demo that proves the complete product loop.

## Risks and assumptions

- Accurate screen-region highlighting may be difficult across different Windows display scales.
- Any enabled AI provider may misunderstand screenshots or classify the wrong guidance mode.
- A 10–20 step roadmap may be too detailed or too generic without enough context.
- Cloud latency may interrupt the desktop interaction.
- Redaction based only on regex may miss unusual secrets.
- The target memory and CPU budget may require limiting animations and background work.
- Online provider behavior may differ from deterministic demo behavior.

## Open questions

- Which Windows UI framework should host the Canvas interface: PySide6 WebEngine, native Qt drawing, a local browser window, or another shell?
- Which free or user-configured providers should be supported first?
- Which coding environments should be supported first: VS Code, terminal, browser IDEs, or all visible applications?
- How should Rabu identify and draw screen highlights reliably?
- Which local verification checks are required for Python code and which are optional for other languages?
- What exact SQLite schema is sufficient for the first release?
- How much Co-Pilot Mode can be implemented without threatening the core demo?

## Initial validation plan

Before implementation, validate:

1. The Windows desktop shell can display the Canvas pet with low idle resource usage.
2. A user-triggered screenshot can be captured and redacted locally.
3. Demo responses can deterministically demonstrate both guidance modes.
4. At least one enabled provider can return a structured mode, hint, roadmap, and highlight target.
5. The roadmap and hint interfaces are understandable without voice.
6. Online-generated plans can be replayed after network access is disabled.
7. The complete demo can run on a judge's machine with minimal setup.
