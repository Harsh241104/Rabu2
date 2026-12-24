# Architecture Decision Record

## Decision 001 — Windows-only MVP

The first release targets Windows only. This reduces platform complexity and improves the chance of delivering a reliable desktop demo within one month.

## Decision 002 — User-triggered analysis

The MVP uses an Analyze button instead of continuous screen monitoring. This creates a clear privacy boundary and makes behavior easier to test.

## Decision 003 — Canvas desk pet (superseded by Decision 013)

The original prototype used HTML5 Canvas. The Windows app now draws the pet with PySide6 QPainter.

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
- Remove the temporary capture immediately after reading it, before masking and submission.

## Decision 008 — Provider-neutral HTTP contract

- The first connected adapter uses a configured JSON HTTP endpoint rather than
  coupling the application to one AI vendor.
- Initial requests carry the image and prompt, with optional redacted goal and control metadata. Cloud routes require local image masking.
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

## Decision 015 - Keep desktop design guidance local to Rabu

- Adapt the frontend design guidance for PySide6 and synthetic demo reviews. Preserve the Apache license and attribution alongside the [design reference](../.agents/reference/frontend-design/GUIDE.md). It supplies contributor guidance only.
- Review upstream changes as a diff before updating. Preserve the local consent and offline rules and exclude automatic screenshots, downloads and executable helpers.

## Decision 016 - Keep guidance beside a compact desk pet

- Group the QPainter pet with status and source information. Show session controls below the current guidance only during a session. Keep Reveal specific to bug hints.
- Animate the pet only during visible analysis at about 15 updates per second. Use one-shot layout adjustments when panels change. Keep capture and provider logic outside the presentation changes.

## Decision 017 - Verify the VS Code Extensions icon locally

- For explicit full-screen analysis, check the existing image for a unique three-square pattern in the standard left activity bar. Keep only normalized bounds in the capture adapter. For matching English Extensions icon steps, omit the marker when detection is uncertain.
- Place step badges beside small targets. Positions describe the approved frame and cannot follow later window moves.

## Decision 018 - Keep the animated pet asset separate from desktop rendering

- The standalone GLB contains a four-second Idle clip with a grounded breathing cycle and paired blink pivots. Its default pose works in static viewers.
- Rebuild with `python assets/rabu3d/build_model.py` using NumPy on the authoring machine. The desktop continues to use QPainter with no new dependencies or timers.

## Decision 019 - Launch the 3D branch as a floating pet

- Use a transparent local sprite baked from the idle GLB with `python assets/rabu3d/render_sprite.py` (NumPy and Pillow for authoring). The launcher has a one-shot message timer and no WebEngine, network, or idle rendering loop.
- Switch views in the same window to preserve the tutor session. Shortcuts open the existing panels. Screen analysis still requires a dedicated capture action.

## Decision 020 - Study and companion behavior

- Bake nine poses from the local GLB into one PNG. Rebuild with the authoring script from Decision 019. Use brief gesture sequences, a single rest timeout and animation during visible analysis. Quiet mode disables movement. No camera, microphone, continuous monitoring or runtime renderer is required.
- Use a user-started, session-only focus timer. Store only pet preferences in the local INI. Save a workflow confirmation as a user report with step number in session history. It is independent of code checks.
- Accept only three built-in HTTPS Python tutorial URLs after the explicit fetch action. Disallow redirects, limit input to 1 MB, use heading text only, and generate validated local study plans. The demo cannot invoke the network path.
- Pass the roadmap option as structured input alongside the redacted task. Constrain the response schema per request and cap the text-only correction timeout to the remaining time. Provider retries and fallback may still add latency.

## Decision 021 - Brief backpack and sleep gestures

- Bake 18 frames and a 1.65-second synthetic WAV from the authoring script. Use the Windows sound API asynchronously, without microphone access. Sleep sound can be muted separately. Quiet mode disables both motion and sound.
- Adjust the backpack once nine seconds after greeting. Enter sleep after 90 seconds in the idle pet view, then settle after a short bubble animation. Only visible analysis cycles continuously.

## Decision 022 - Continuous visible sleep bubbles

Supersedes the short sleep animation in Decision 021. Stagger bubbles across the loop boundary for the entire visible sleep state. Keep the 90-second trigger and one snore on entry. Hiding, waking or enabling quiet mode stops the effect.

## Decision 023 - Bake grounded motion on the authoring machine

Use Blender to generate the reach, teaching pointer and standing motion from the original GLB. Render the remaining poses under the same camera and lighting. The packaged app shares one decoded atlas across widgets. The short action clock stops between gestures. A separate single-shot timer samples breathing about three times per second and briefly speeds up for blinks. Hidden and quiet pets stop both timers. All sleep behavior from Decision 022 remains in place.

## Fird review build

- Keep Rabu as the product and Fird as the character. Bake 12 walking frames in Blender and share an 80-frame, 160-pixel atlas across Qt widgets. Idle uses low-rate breathing and occasional gestures. The 59 ms walking timer runs only during movement.
- Bind approved live capture and highlighting to the tutor display. Skip primary-display control metadata on other monitors. Suppress live targets for file input and offline replay. A step check repeats the current task and records learner confirmation only.
- Expand the approved official Python chapter list from three to six with the same direct HTTPS fetch and validation limits.
- Native Ollama roadmap generation omits optional target rectangles to reduce response work. Keep contextual controls and the goal, strict validation and the configured time budget. Other protocols keep their original schemas.

## Review planner and Fird animation

- Use local Qt mouse events inside the pet widget. No global pointer poll, screenshot or monitoring is needed. Keep the 90-second sleep deadline and quiet mode. Bake weight transfer, backpack settling and asymmetric expressions offline.
- Store the shared 88-frame animation as indexed PNG with reserved alpha gradients and gold. Reuse the last converted tile and lower idle and sleep timer frequency.
- Open the planner store lazily. Keep demo state in memory and real practice in local SQLite. Count completed focus sessions only. Review intervals are product defaults. Prioritize unresolved mistakes and show the learner the results behind the recommendation.
- Use an original offline question bank. No generated claims about exam coverage or predictions of exam scores.

## Windows acceptance and local workflow reliability

- Treat a direct walkthrough or roadmap request at the start of the learner's goal as an explicit workflow. Keep the checkbox for other wording. Only learner input can trigger this shortcut.
- Extend the compact native Ollama roadmap schema to the loopback OpenAI-compatible route on port 11434. Omit optional rectangles for these requests and validate the same ten steps. Other OpenAI-compatible servers retain their usual schema.
- Allow 120 seconds by default for either local route. Deduct elapsed request and backoff time before retrying. These socket timeouts do not guarantee a hard wall-clock cutoff for streaming responses.
- Select the destination Qt screen before applying logical coordinates. This avoids temporarily scaling a new display's rectangle according to the previous display.

## 2026-12-13 - Consolidate the Windows companion on feature/rabu2-3d-model

Use the existing Fird poses and Qt event loop for local greetings and one-shot reminders. Only the normal pet polls SQLite, every five seconds. The floating UI may import the dedicated reminders module. Demo mode never opens this store. No legacy browser runtime, speech stack, new network path or system-wide activity tracking is required.

Keep the active focus countdown in memory and save completed focus minutes separately from one-shot reminders. The reminder store removes due rows before displaying a plain-text popup, so delivery has no acknowledgement or retry guarantee. See [local data handling](SECURITY.md#local-companion-data) and [architecture](ARCHITECTURE.md#fird-and-local-study-tools).

## Decision 024 - Keep approved live capture in memory

Consume one receipt on the GUI thread before grabbing the chosen display. Encode the pixmap into a QBuffer and pass bytes through the existing single-use handoff. Reject queued input after 15 seconds. Windows OCR reads stdin and masks before remote submission. The disposable path contract remains for selected-image copies and demo fixtures only. A failed encode stops analysis.

## Decision 025 - Acknowledge reminders after display

Migrate legacy rows transactionally with a pending default. Polling is read-only. Mark a batch delivered after its popup becomes visible and acknowledge it on dismissal. Retry a failed acknowledgement on the next tick. Requeue unacknowledged deliveries on store startup. This favors a repeated reminder after a crash over a lost reminder and assumes one running companion.

## Decision 026 - Separate the first workflow preview from committed guidance

Use bounded loopback NDJSON and chat-compatible SSE reads in the desktop worker. Send a validated first step over a Qt signal as a provisional plain-text view. Keep navigation and persistence gated on the complete schema. Recover eligible partial drafts with one redacted text-only correction within the remaining budget or use configured fallback. Cancel active reads on Esc or close. A corrected plan can replace the preview.

## Decision 027 - Restrict Co-Pilot to a confirmed single-file transaction

The normal Verify Python panel opens a separate opt-in dialog. Tutor, demo and provider output cannot enable it. Accept pasted unified diffs for one explicitly chosen local file under the working folder. Use strict context and hunk counts, AST-check Python, invalidate edited previews, and require confirmation. Atomically publish a private backup before replacing the target. Roll back only while the latest result and backup still match. Never execute the proposed code. See [security limits](SECURITY.md#file-modification-safety).

## Decision 028 - Bound desktop inspection to the approved surface

Select a rectangle before capture. Exclude native control metadata from region requests. For full primary-display workflows prefer a unique local control match. A separately approved label check provides evidence only. The learner advances manually.

## Decision 029 - Recover interrupted local work

Keep a previous plan generation during atomic updates. Give reminders and focus timers independent process locks. Checkpoint focus time every 30 seconds, resume manually and credit completed sessions once. A crash can lose the latest interval.

## Decision 030 - Require a fresh review for persistent restores

Bind new snapshots to the approved file. Reopening a compatible snapshot produces a bounded reverse diff for preview and explicit approval. Keep immediate rollback within the active dialog and leave unbound historical backups alone.

## Decision 031 - Prioritize early workflow feedback

Ask local workflow models for steps before summary text. Keep previews provisional and cache only validated complete plans. Measure parser input separately from model latency.

## Decision 032 - Share avatar state and ship offline frames

Keep Classic Fird as the default and use one pose controller for both avatars.
Golden Fird loads only local 176 px WebP sheets with a two-sheet decode cache.
The app ships no Blender runtime. Demo avatar selection lives in memory.
The native Classic walk strip plays in reverse frame order to match the planted
foot to travel. Golden gait changes are baked from the rig before packaging.

## Decision 033 - Make remote sharing reviewable

Require desktop users to review the locally masked image whenever the route
can reach a remote provider, including fallback. Cancel is the default.
Keep the preview in memory and stop on timeout, an unreadable image or empty
OCR output. Mask the full row of an ID label even if Windows separated the
value into another text block. A label alone may hide an innocuous row.
Offer local-only analysis when OCR cannot read the image.

## Decision 034 - Separate packaged provider settings from the launch folder

Use the per-user Rabu profile first and the executable folder second in
frozen builds. Never search parent folders. Keep Settings overrides in
memory and limit remote primary and fallback providers to HTTPS.
The desktop and command-line source runs keep working-directory configuration.

## Decision 035 - Constrain explicit hints and gate strict typing

Ask for four hints on recognized direct debugging requests and reject a
workflow response before display or caching. Preserve explicit roadmap
precedence. A valid response shape still requires semantic evaluation.
Run strict mypy with Ruff and pytest before packaging.

## Decision 036 - Keep installation and personal data separate

The MSI uses a fixed upgrade identity and per-user installation. Both Start
menu entries start from the user profile folder. No migration or removal of
portable data is implicit. Build the MSI from the verified ZIP, exclude
unused PDF and virtual keyboard plug-ins and bundle Python and Qt notices.
Review the exact distributed libraries, source availability and artwork
rights before public commercial distribution.

Update checks are opt-in and separate from the companion. Require a trusted
signature on both installed application and replacement package, and refuse
a certificate change or downgrade. Test builds never install remote updates.

## Decision 037 - Plan user-controlled companion storage

Proposed for the companion redesign. Current builds still use existing
working-directory stores. Decisions 034 and 036 continue to govern provider
configuration and installer behavior.

Defer custom paths until after the competition UI. Keep existing profiles
in place. In the future storage flow, skipping folder selection uses the
recommended location automatically for a new profile. Offer **Choose folder**
as an optional override and show the destination in Settings. Recommend
`%LOCALAPPDATA%\Rabu\UserData` for new profiles. For a custom parent create
a dedicated Rabu-owned subfolder. Never take ownership of an existing
unrelated folder. Keep only the location pointer and schema information in
the Windows user profile outside that folder. Explain this exception.
Warn about shared or synced folders. Prefer local fixed storage.

Keep only settings and state needed by enabled features, such as nickname,
dashboard choices, selected exam, reminders, review progress and saved plans.
Make history optional and clearable. Keep API credentials, raw prompts,
screenshots, source documents and diagnostic traces out of this store.
Do not move provider files or Co-Pilot recovery backups with the profile.
Explain their separate locations. Do not change the process working
directory to implement this choice.

Provide per-category cleanup, onboarding reset and a separate confirmed
delete-all action for Rabu-owned profile records. Preview exactly what will
be lost. Disabling a card must not erase progress. Never recursively delete
a selected parent, follow redirected paths or delete unrelated files.
Do not promise physical erasure or removal of external backups.

If an existing store is detected, offer to keep it or explicitly migrate.
Close writers, copy consistently, verify, then switch the pointer. Leave the
original intact until separately approved cleanup. On failure keep the prior
pointer. If a drive is absent or read-only, offer retry or explicit recovery.
Never silently create a second empty profile. Test paths with spaces and
Unicode, concurrent launches, interrupted migration, full disks, unavailable
drives, deletion isolation and restart after reset with synthetic data.

## Decision 038 - Companion Home and optional exam

Left-click and the Home key open the dashboard. Enter and Space preserve
direct tutor access. The smaller context menu moves study and reminder
actions into Home. This adds a click for frequent users. Keep the current
lesson reachable and retain the tutor shortcuts. Opening Home, Learn or
Code never starts capture. Skip uses the Student defaults. Hiding a card
preserves its data and All tools remains available.

Save the nickname, profile and card choices in the existing companion
preferences. Keep the same card order across profiles. Demo uses memory only for these settings. Normal mode
uses a single optional exam in the reminder database. Save schedule edits
atomically with the exam and reject stale edits from a second window.
The countdown never implies precision for estimated dates. Reminders
default off and use future local 09:00 slots at seven days, one day and
the exam date. Disabling alerts clears only exam rows. An already visible
popup may remain until dismissed. Removal requires confirmation. There
is no background helper after exit. On restart, missed alerts may arrive
together. Custom storage, startup registration and desktop widgets stay
outside this submission.

## Decision 039 - Bind provider keys to endpoints and avoid image copies

A Windows environment override could redirect an API key from a different
provider in the local configuration. Load each route as a pair. When a process
sets only a key, ignore the file URL for that route. Import a file key alongside
a process URL only when the file declares the same URL. Keep provider variables
out of OCR and Ollama child processes. Users who split a key and URL across
settings may need to move them together before connecting.

Extend Decision 024 to selected images and demo fixtures. Encode images in
memory, keep originals intact and retain cleanup for legacy disposable paths.
This avoids temporary files but may increase peak memory during PNG encoding.
The 15-second admission limit, one-shot approval and cloud review stay in place.
Regression tests cover both routes, child environments, file preservation and
archive exclusions. Physical Windows acceptance remains separate.

## Decision 040 - Give the first click a purpose

Show Learn and Study immediately on a fresh Home. Keep nickname, role and card selection in Customize. Existing choices stay intact. The tutor links back to Home and the planner explains how to start when there are no saved reviews. This removes a setup screen but makes personalization less prominent.

The desktop and browser use the same two deterministic examples. Validate the JSON with AnalysisResponse and export it to a local script so the static site works from disk. Do not add a server or browser runtime to the Windows app. Reuse the project's Blender poses as compressed web frames and stop playback while hidden. A test detects a stale lesson export.

A fixture has no connection to the user's desktop coordinates. Remove synthetic screen rectangles from both demos. Continue testing actual overlay drawing separately and preserve one-shot live highlighting. A stage demo now demonstrates guidance without implying that Rabu located a real control.

## Decision 041 - Keep the web companion inside the page

Publish only the static website. Use the existing animation loop for either the large Fird or the floating corner companion, with shared pause and reduced-motion settings. Offer an explicit move button alongside drag, and close shortcuts on Escape. Side selection stays in the page. The companion cannot see other apps or capture the screen.

## Decision 042 - Publish the static demo on Vercel

Use the Vercel Hobby project `meet-fird` for the public hackathon link. Deploy only the contents of `website/`. The existing ChatGPT Sites link remains available for previously shared invitations. Manual deployment keeps the desktop repository and private stores outside the host, but future site changes require a separate upload. Reassess the plan before commercial use.

## 2026-12-19 — Feature navigation

Group focused tests by feature and link to their implementation from [the feature guide](../tests/README.md). Shared capture, privacy, provider and storage code keeps its existing import paths. Scripts that call individual tests must use the new paths. Full discovery still starts at `tests`.

## Decision 043 - Check keyboard access and incomplete guidance before submission

On 25 December 2026, synthetic requests exposed two ways a structurally valid answer could leave a learner stuck. For explicit hints, four texts ending in question marks trigger the existing one-correction path. For an explicit ten-step roadmap, the same applies to a repeated block of three distinct explanations after case and whitespace normalization. Recheck the correction before accepting it. These narrow checks can reject intentional repetition and add latency within the provider timeout. They cannot establish factual accuracy. Keep the existing model-neutral prompt and never run suggested commands.

The packaged checks now send Qt key events inside the demo window, including Tab, explicit Reveal, Escape and return to the same step. No system-wide key injection or QtTest runtime dependency is needed. Let the tutor's scroll area handle long errors. A fixed 120-pixel label clipped the recovery instructions.
