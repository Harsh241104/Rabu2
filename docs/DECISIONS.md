# Architecture Decision Record

## Decision 001 — Windows-only MVP

The first release targets Windows only. This reduces platform complexity and improves the chance of delivering a reliable desktop demo within one month.

## Decision 002 — User-triggered analysis

The MVP uses an Analyze button instead of continuous screen monitoring. This creates a clear privacy boundary and makes behavior easier to test.

## Decision 003 — Canvas desk pet

The avatar uses HTML5 Canvas and ASCII-inspired liquid-to-solid animation instead of a VRM or heavy 3D asset. This reduces memory use and external asset dependencies.

## Decision 004 — Two guidance modes

Rabu separates isolated bugs from complex workflows because they require different teaching strategies: a hint ladder versus a roadmap.

## Decision 005 — Demo provider parity

Demo and live providers must use the same structured response contract. This keeps the judge experience reliable while preserving a realistic live integration.

## Decision 006 — Tutor Mode first

File editing is excluded from Tutor Mode. Co-Pilot Mode is optional and must not delay the core demonstration.
## Decision 007 — Phase 1 foundation

- Use standard-library dataclasses for provider response contracts to keep the
  MVP lightweight and dependency-neutral.
- Treat Analyze consent as a one-shot receipt. The service consumes it before
  reading the screenshot, so provider calls cannot happen without an explicit
  Analyze action.
- Keep screenshots transient: the connected service reads and redacts the
  temporary input inside `try` and removes the path in `finally` on both
  success and failure. Raw screenshot bytes are not persisted by this slice.

## Decision 008 — Provider-neutral HTTP contract

- The first connected adapter uses a configured JSON HTTP endpoint rather than
  coupling the application to one AI vendor.
- Requests contain the redacted screenshot as base64 plus its source label.
- Responses must be the provider-neutral `AnalysisResponse` JSON shape and are
  validated before they can be cached or rendered.
- Authentication is supplied through configuration and is never logged.

## Decision 009 - Normalized, per-step highlights

- Highlight rectangles use integer coordinates in a 0..1000 screenshot space,
  keeping cached plans independent of monitor resolution and Windows DPI.
- Workflow steps may override the response-level fallback target. Rendering
  remains in the desktop overlay; guidance and cache stay toolkit-independent.
- UI Automation is an optional, one-shot Analyze snapshot. Vision coordinates
  remain the fallback for custom or canvas-rendered applications.

## Decision 010 - Local structured session history

- Session history uses SQLite and stores only mode, title, source, timestamps,
  and bounded guidance-event text.
- Raw screenshots, API keys, provider prompts, and binary capture data are not
  written to the session database.
- Summaries are rendered locally from stored events and treat event text as
  untrusted data.

## Decision 011 - Provider schemas and cloud image checks

- Translate Gemini types and nullable fields to strict JSON Schema for compatible chat endpoints. Validate every resulting analysis with the shared domain model.
- Delete temporary captures immediately after reading. If either endpoint is remote, use Windows OCR locally before transmission. Mask complete rows matching likely secrets and stop on OCR failure or detected private key headers. OCR is best effort.
- Keep demo analysis separate from the latest connected plan. Save the guidance position after advancing or explicitly revealing a resolution.
- The packaged verification command runs offline Qt controls against bundled fixtures and stores session history in the working directory.

## Decision 012 - Application-owned contracts and adapter wiring

- Keep the existing packages for platform and storage adapters. Assemble them in
  `bootstrap.py` for both entry points. Preserve old application imports for callers.
- Use a two-stage handoff so Qt capture runs on the GUI thread and provider
  work runs on the worker. Consume approval before capture and expire queued
  input after 15 seconds. Use the same lifecycle synchronously in the CLI.
- Require masking unless the provider explicitly declares local-only handling.
  A missing masking adapter must prevent cloud submission.
- Route guidance actions through the application. Keep session data types in
  the domain so rendering does not import storage.

## Decision 013 - Desktop tools and offline continuation

- The PySide6 shell owns the desktop experience. Keep the standalone HTML prototype labeled separately.
- Use session-only routing and custom credentials. Do not copy keys between distinct providers or write them into preferences. Block redirects for analysis requests.
- Start local models on demand. Show configured destinations before approval and the successful provider after validation. A configured route does not establish availability.
- Preserve the prior desktop plan when replacing latest. Use no capture or provider adapter when resuming. Continue recording progress and local session events.
- Render the fixed summary flow with Qt labels instead of interpreting arbitrary model markup or bundling a browser. The current summary schema has no math fields. General Mermaid and KaTeX rendering remain outside this implementation.
- Verify Python snippets by local parsing only.

## Decision 014 - Recover incomplete guidance safely

- Drop malformed optional highlight boxes and number roadmap steps by list position. Validate the active mode before caching or display. Never invent missing hints or promote the resolution to an earlier hint.
- When a bounded draft has a recognized mode but invalid guidance, allow one text-only correction at the same endpoint before fallback. Exclude the original image and request context, redact the draft, and rebuild transport headers for the smaller request.
- Report safe field and count errors without exposing raw model content.
