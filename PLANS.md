# Project Rabu — Implementation Plan

## Objective

Build a Windows-only, privacy-first desktop companion that analyzes user-approved screenshots and provides Socratic coding help or step-by-step software workflow guidance through a lightweight PySide6 desk pet.

## Delivery strategy

The project will be built vertically: each milestone must produce a working, demonstrable slice of the product.

## Progress as of 2026-12-12

| Milestone | Status | Evidence or remaining work |
| --- | --- | --- |
| M0–M4 | Implemented | Windows shell, one-shot approval, redaction, structured guidance, overlay and progress controls. |
| M5 | Implemented with an open reliability issue | Live Gemini returned valid hints and a roadmap. Ollama returned hints, but the latest workflow retry timed out. |
| M6 | Implemented | Saved plans, offline resume, local history and native session summaries. |
| M7 | Acceptance in progress | Windows package and both self-checks passed. Clean-machine visual review and the original user scenario remain unverified. |
| M8 | Optional, deferred | No project editing or diff approval UI. |
| M9 | Partial | Optional one-shot control metadata exists. Reliable native control matching across applications is unverified. |
| M10 | Optional, deferred | No official documentation or tutorial retrieval. |

The architecture refactor and desktop UI phases 1–4 are integrated. The next checks are to reproduce the failed workflow on the updated build, investigate local model latency and complete Windows acceptance. See [release evidence](docs/RELEASE_EVIDENCE.md) for the latest results.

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
- Draw the pet with QPainter.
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
- Pass only compact, locally redacted control metadata to the configured
  provider and never include passwords, secrets, or raw screenshots in UIA
  data.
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
7. Native Qt pet and visual polish.
8. Offline cached-plan playback.
9. Session summary.
10. Co-Pilot Mode.
11. Official documentation and tutorial research.

## Definition of done

The MVP is complete when both demo scenarios run from launch to summary, screenshots require explicit approval, Tutor Mode cannot edit project files, and a judge can run the packaged demo without API keys.
