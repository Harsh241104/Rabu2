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
