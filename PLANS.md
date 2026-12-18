# Project Rabu — Implementation Plan

## Objective

Build a Windows-only, privacy-first desktop companion that analyzes user-approved screenshots and provides Socratic coding help or step-by-step software workflow guidance through a lightweight PySide6 desk pet.

## Delivery strategy

The project will be built vertically: each milestone must produce a working, demonstrable slice of the product.

## Branch progress as of 2026-12-13

| Milestone | Status | Evidence or remaining work |
| --- | --- | --- |
| M0-M4 | Implemented | Animated offline sprites, explicit approval, local redaction and step-by-step guidance. |
| M5 | Partial | Local Ollama passed controlled network failures on both protocols. A genuine primary provider outage and the original user workflow remain unverified. |
| M6 | Implemented | Recoverable plans, searchable history, finished-session deletion and summaries. |
| M7 | Acceptance in progress | See release evidence. A clean Windows machine and physical multi-monitor checks remain. |
| M7.1 | Implemented on `feature/rabu2-3d-model` | Fird, keyboard and tray controls, local reminders, focus sessions, spaced review and quizzes. |
| M8 | Opt-in foundation | Single-file diffs, confirmation, rollback and file-bound restore previews. |
| M9 | Partial | One-shot local label matching and approved checks pass synthetic tests. Reliable native control matching across applications is unverified. |
| M10 | Partial | Six Python outlines plus MDN JavaScript functions and SQLite SELECT. Video remains deferred. |

## Completed and verified

- [x] Separate desktop, application, domain and adapter responsibilities. Add automated dependency checks.
- [x] Integrate UI phases 1–4, including task input, provider settings, privacy and fallback indicators, progress, saved plans, history and local Python syntax checks.
- [x] Validate live cloud hints and a 10-step roadmap using synthetic inputs. Verify offline replay and a simulated primary outage with live Ollama fallback.
- [x] Omit invalid optional highlights, request a bounded text-only correction for eligible drafts and report safe validation errors.
- [x] Verify the combined companion source with 136 tests and Ruff. Investigate intermittent offscreen Qt stalls and repeat physical checks before release.
- [x] Verify the earlier acceptance package with 134 tests, Ruff lint and both packaged demo self-checks. See [release evidence](docs/RELEASE_EVIDENCE.md) for test conditions and limitations.

## Remaining work in recommended order

Defer real-world verification to the [final release checklist](#final-release-checklist) when development is complete.

1. **Provider reliability (M5).** Recheck the reported workflow with fresh approval. Observe fallback during a genuine primary provider outage when available.
2. **Desktop usability (M7.1).** Check approved capture and highlighting on physical mixed-scale monitors. Confirm that clicking the Windows tray icon restores the pet.
3. **Release acceptance (M7).** Complete both demos on a clean Windows machine and record results in [release evidence](docs/RELEASE_EVIDENCE.md).
4. **Optional follow-up.** Field-test local control matching, new trusted outlines, practice recommendations and file-bound restore previews. Keep broader rendering and video research separate from launch acceptance.

## Milestones

### M0 — Project foundation

- Confirm Python and frontend technology choices.
- Create the repository structure.
- Support environment configuration and document a credential-free example in the README.
- Define structured AI response schemas.
- Establish formatting, linting, and test commands.

### M1 — Desktop shell and native Qt pet

- Create the Windows desktop window.
- Implement frameless and transparent behavior where practical.
- Render Fird from the shared local frame atlas with Qt.
- Add idle and active animation states.
- Measure idle CPU and memory usage.

### M2 — Analyze workflow and privacy boundary

- Add the Analyze button.
- Capture only the approved screen region or screen.
- Add local secret redaction.
- Display a clear cloud-upload confirmation state.
- Use deterministic JSON fixtures for both demos.

### M3 — Connected guidance engine

- Implement Simple/Bug Mode.
- Implement the four-level hint ladder.
- Implement Complex Workflow Mode.
- Implement 10–20 step roadmap generation.
- Implement ignored-features disclosure.
- Add the provider-neutral online adapter.
- Validate structured online responses.
- Save validated roadmaps locally.
- Add deterministic mock responses for both demos.

### M4 — Guidance interface

- Display hints and roadmap steps.
- Add continue, repeat, and reveal-next controls.
- Add screen highlight overlay.
- Preserve current mode and roadmap progress.
- Add Tutor Mode restrictions.

### M5 — Online provider reliability and verification

- Connect at least one user-configured online provider.
- Keep provider selection configurable rather than vendor-specific.
- Generate validated plans through the configured provider. External source research belongs to M10.
- Add cached-plan loading when the network is unavailable.
- Add timeout and failure handling.
- Add local verification hooks for supported Python examples.
- Keep demo mode independent of external services.

### M6 — Session memory and summary

- Add SQLite session storage.
- Store hints, roadmap steps, and user progress.
- Generate an end-of-session summary.
- Display the native Qt summary flow. General Mermaid and KaTeX rendering is deferred.

### M7 — Packaging and evidence

- Add `--demo-mode`.
- Package a standalone Windows release.
- Write setup and troubleshooting instructions.
- Record demo evidence and resource measurements.
- Run the final acceptance checklist.

### M7.1 — Desktop UI polish and keyboard shortcuts

Target the active PySide6 window and dialogs. Keep the desktop companion lightweight.

- [x] Improve spacing, contrast, typography and button hierarchy. Make the current step, progress and next available action easy to find.
- [ ] Keep long guidance, error messages and provider destinations readable at 100%, 125% and 150% Windows scaling. Check small screens and monitor edges.
- [x] Refine pet transitions for idle, analyzing, guiding, waiting, completed and error states. Keep animations responsive and measure idle resource use.
- [x] Add visible keyboard focus, logical Tab order, shortcut tooltips and an in-app shortcut guide.
- [x] Connect shortcuts to the same actions and enabled states as the buttons. Keep shortcuts local to Rabu and preserve text editing in task, settings and code fields.

**Proposed defaults**

| Shortcut | Action |
| --- | --- |
| Ctrl+Shift+A | Open Analyze and focus the task field, or the scenario selector in demo mode |
| Ctrl+Right | Advance one hint or roadmap step when enabled |
| Ctrl+Shift+R | Repeat the current guidance |
| Ctrl+Shift+L | Open Saved plans |
| Ctrl+H | Open History |
| Ctrl+Shift+P | Open Verify Python |
| Ctrl+, | Open Settings |
| F1 | Show keyboard shortcuts |
| Esc | Dismiss the current panel or dialog and return focus |

**Acceptance checks**

- [ ] Complete both demos using the keyboard alone. Tab to **Reveal** and explicitly activate it for level 4. Advancing must stop at level 3 in bug mode.
- [ ] Verify that opening Analyze never captures or uploads an image. Require explicit activation of the selected analysis action. Esc must not end a session or discard progress.
- [ ] Add Qt tests for focus, disabled actions, typing conflicts, modal dialogs, consent and hint gating. Verify shortcuts stay inactive when another application has focus.
- [x] Update the [README](README.md) and [demo walkthrough](docs/DEMO_SCRIPT.md) with the shipped mappings after testing.

### Optional M8 — Co-Pilot Mode

- Only begin after the core demo is stable.
- Propose limited diffs instead of editing automatically.
- Require explicit user confirmation.
- Add tests proving Tutor Mode cannot modify project files.

### Optional M9 - Windows UI Automation enhancement

- Add an optional Windows UI Automation adapter for native control names and
  screen bounds.
- Invoke UIA only once during an explicit Analyze action; never poll or monitor
  the desktop continuously.
- Keep captured desktop control names local. Skip inspection on region and file inputs.
- Match native controls to per-step highlights when available, while retaining
  normalized vision coordinates as the fallback for custom and canvas apps.
- Keep UIA optional so the MVP remains lightweight and works without an
  additional automation dependency.

### Optional M10 - Official documentation and tutorial research

- Let the user provide an app, extension, or workflow target and an optional
  official documentation or help URL.
- Retrieve only user-requested, trusted sources first: official documentation,
  official help pages, and official video channels.
- Extract relevant text, images, and available video transcripts; do not treat
  arbitrary web pages or videos as authoritative by default.
- Convert the research into the existing provider-neutral roadmap schema and
  validate it before displaying or caching it.
- Cache the validated roadmap and source references locally so the workflow can
  be replayed offline without repeating the research request.
- Keep web research separate from screenshot analysis and require explicit user
  action before fetching external content.
- Redact secrets, avoid uploading private screenshots, respect source access
  limits and licensing, and do not add continuous browsing or monitoring.

## Priority rule

If time is limited, preserve this order:

1. Analyze flow and privacy boundary.
2. Connected online provider flow.
3. Simple/Bug Mode.
4. Complex Workflow Mode.
5. Local plan cache.
6. Demo mode.
7. Native Qt pet, visual polish and keyboard shortcuts.
8. Offline cached-plan playback.
9. Session summary.
10. Co-Pilot Mode.
11. Official documentation and tutorial research.

## Final release checklist

Run these checks when finishing the project, before public release. Keep development tests local and simulated. Obtain separate approval for live provider calls and real screen captures. Record the build, environment, results and outstanding issues in [release evidence](docs/RELEASE_EVIDENCE.md) before checking off each item.

- [ ] **AI response speed and accuracy (unverified).** Time the first useful hint or step and the complete response for representative bug and workflow tasks. Compare guidance with known correct outcomes.
- [ ] **Provider fallback (unverified).** During a genuine primary provider outage, verify automatic recovery through the configured fallback and confirm that the UI identifies the active provider.
- [ ] **Windows OCR and masking (unverified).** Use synthetic secrets with real Windows OCR. Inspect the masked payload locally and verify that OCR failure blocks remote submission.
- [ ] **Physical multi-monitor capture and highlighting (unverified).** Move the tutor between monitors with different scaling. Check approved full-display and region captures and verify highlight alignment near screen edges.
- [ ] **System tray restoration (unverified).** Hide Fird to the Windows tray, restore it from the tray icon and confirm that the active session retains its progress.
- [ ] **Keyboard-only navigation (partially verified).** Complete both packaged demos from launch to summary without a mouse. Confirm that level 4 requires explicit Reveal and Esc preserves progress.
- [ ] **Clean Windows PC (pending).** Set up the distributed package on a clean machine without development tools or API keys. Launch Rabu and complete both offline demos.
- [ ] **Memory and CPU during AI analysis (pending).** Record idle, active and peak working set and CPU usage during repeated live analyses. Check whether resource use settles after each session and report local model usage separately.

## Companion submission plan

On 18 December 2026 the 0.1.2 working tree on `feature/companion-home` implements Home and one optional exam. Local simulated checks passed. The remaining release gates include a trusted signature and physical Windows acceptance with protections enabled. See [release evidence](docs/RELEASE_EVIDENCE.md).

The following estimates are from 15 December. The published v0.1.1 beta and the browser previews
are separate from the work below. Estimates assume one developer, existing
assets and a working Windows build. They include focused tests. Stop at a
passing gate if the submission window is short.

| Order | Deliverable and acceptance check | Working days |
| --- | --- | --- |
| 1 | Redesign the existing master experience first. Use the English card layout without sidebar, clear navigation and a short skippable welcome. Preserve both offline demos. | 3–5 |
| 2 | Test keyboard, scaling, consent and recovery. Package and retest on a physical Windows PC with protections enabled. | 1–2 |
| 3 | First new feature after the UI passes is Exam Companion. Include it only if the existing demo remains stable and the release can be retested. | 1–2 |

UI and regression work totals 4–7 working days. With the exam card allow
5–9 days, excluding signing, Store review and access to a second PC. Keep
the existing submission candidate available until a replacement passes.
An unsigned executable was blocked by Smart App Control on a tester's PC.
A passing hosted installer test does not resolve that distribution blocker.

### Competition UI and acceptance checks

- Left-click Fird for Home. Use a greeting, up to three selected cards and
  real resumable work when available. Keep history, saved plans, reminders,
  avatar controls, Python verification and keyboard help reachable. Put
  screen help under Learn. Require explicit Analyze consent every time.
  Right-click offers Settings, Hide to tray and Close. Do not show inactive
  chat or future tools. Use solid theme surfaces before advanced glass effects.
- Three optional prompts at most for the initial UI. Ask preferred name,
  what the user does and which features should appear. Suggest locally and
  let the user decide. Skip all uses defaults. Put nickname, personality
  and startup in Settings as available. Offer exam setup separately.
- Use one card registry and stable order. Test all eight visibility masks
  for three initial cards including none, one and all. Ensure a recovery
  action for zero cards, keyboard access, no duplicated actions and saved
  selection after restart. Sample light/dark, demo/normal and scaling in
  pairs. Check both offline lessons end to end without credentials.
- Retain existing profile locations in this UI pass. For new preferences
  use minimal local feature data. No mandatory folder prompt or migration.
  See [Decision 037](docs/DECISIONS.md#decision-037---plan-user-controlled-companion-storage).

### Exam Companion in the local candidate

One optional editable exam. Ask for name and exact or approximate date
when the user adds it. Show days for exact dates and mark estimates clearly.
Provide independent Show countdown and Exam reminders toggles in the card
menu and Settings. Reminders default off. Stop pending reminders on disable.
Remove exam requires confirmation and clears its stored data and reminders.
Test date changes, today, past dates, restart and disable. Defer desktop widgets.

### Later features outside the competition baseline

- Offer English command buttons for study, focus, help and quizzes. Route
  locally to a known feature. Clarify ambiguity. Personal conversation needs
  an explicit online chat mode and configured provider. Show the destination
  before sending. Never forward unmatched commands automatically or execute
  model output. Keep screenshots behind a separate Analyze approval.
- Try Ctrl+Alt+R as a configurable three-key shortcut. Check availability,
  offer rebinding and test both warm and cold starts. No globally unique
  combination is assumed. Show the actual working binding in the greeting.
- Offer Disabled (default), Desktop, Tray or Greet and exit at sign-in.
  Greet and exit briefly shows Fird and a shortcut hint, then terminates
  Rabu completely. Verify no resident process. Cold launch needs a separate
  Windows shortcut. Explain that reminders cannot run after exit. Measure
  tray wakeups and battery separately. Respect Quiet and reduced motion.
- Budget 2–3 days for the initial shortcut, startup and local suggestions
  prototype. Estimate managed online chat separately. Guide users through
  optional provider configuration or local model setup without automatic
  downloads or remote fallback.
- Budget 2–4 days for optional custom storage, migration and deletion tests.
- Budget 3–5 more days for a movable widget with Glass, Minimal and Fird
  styles, position recovery, optional detail and visibility controls.
- Budget 2–4 days for normal focus with a study companion animation,
  breaks and celebration. Respect reduced motion. Gentle, Friendly (default),
  Savage (opt-in) and Silent control tone. Offer a mixed reminder style,
  avoid repeated lines and let silence override reminders.
- Budget 1–2 days for a static setup site with a versioned demo walkthrough,
  Windows installation limits, personal API key and local model setup,
  privacy, troubleshooting and feedback. Never collect credentials there.

## Future plan for the desktop companion startup

Start with students and beginner developers on Windows. Test whether Fird
helps them return to unfinished work and learn something on their next visit.
These are proposed milestones beyond the MVP. Estimates are provisional.

| Phase | Scope | Initial estimate |
| --- | --- | --- |
| 1. Personality | Share natural gaze, idle, sleep, drag reactions and transitions across avatars. Offer quiet and reduced-motion controls. | 2 weeks |
| 2. First use | Guide avatar choice and a first offline lesson. Unify chat, today's tasks, learning, history and settings. Check keyboard access, themes and display scaling. | 2–3 weeks |
| 3. Conversation and memory | Support Hindi, English and Hinglish. Let users opt into local memory for goals, preferences and learning progress, then inspect, edit or erase it. | 3–4 weeks |
| 4. Daily use | Offer to resume yesterday's task, schedule revision and suggest practice or breaks. Use explicit app events and local timers. Respect quiet mode and keep screen capture behind Analyze. | 2 weeks |
| 5. Windows distribution | Sign the installer, verify updates, protect credentials, test migrations and crash recovery, and offer optional startup. Run the clean-PC checks above. | 2–3 weeks |
| 6. Private beta | Invite 10–20 users. Observe first lesson completion, next-day returns and week-one reuse with consent. Ask what helped, what interrupted them and why they stopped. | 3–4 weeks |
| 7. Launch | Prepare the website, support channel, privacy policy, terms and licence audit. Measure provider costs and willingness to pay before offering subscriptions. | 2–3 weeks |

### Beta decisions

- Defer strict study restrictions. Ask for choices each session, allow an
  emergency exit and investigate opt-in browser controls separately. No
  background screen or webcam monitoring. Keep camera proposals outside MVP.
- Explore multiple exams, movable dashboard cards, multilingual conversation,
  more character activities and an entrance animation. Add online quote
  refresh only with permission. Validate and save distinct replacements
  before retiring overused entries. Keep the offline collection on failure.
- Research resource-based study plans using user-approved links or read-only
  files. Ask before sending content externally. Cache validated plans for
  offline use. Investigate managed AI only after privacy, abuse limits,
  service costs and support ownership are defined.

- Benchmark proposed targets on named hardware. Aim for idle CPU below 1%,
  idle RAM below 150 MB, startup under 3 seconds, installer below 100 MB
  and zero offline network requests. Record local model use separately.
- Keep feedback and diagnostics opt-in. Exclude screenshots, credentials
  and conversation content. Prioritize repeat use over adding features.
- Test a free local tier with user-provided keys. Treat ₹199 and ₹499 per
  month as pricing hypotheses for managed AI with usage limits.
- Revisit accessories, PDF learning, notes, weekly reports, VS Code integration
  and optional account sync after beta feedback establishes demand.

## Definition of done

The MVP is complete when both demo scenarios run from launch to summary, screenshots require explicit approval, Tutor Mode cannot edit project files, and an evaluator can run the packaged demo without API keys.
