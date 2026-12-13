# Project Rabu

Rabu is a privacy-first Windows desktop coding and software-workflow companion.
It analyzes a screenshot only after the user clicks **Analyze**, then provides
Socratic hints or a one-step-at-a-time workflow roadmap through a lightweight
desk pet.

## Meet Fird on the 3D branch

Use `E:\Rabu2` on `feature/rabu2-3d-model` for the combined Windows companion and tutor. The desktop app uses PySide6 and local character frames. It needs no separate PyQt5 installation, web viewer, or speech engine.

### Local reminders

Right-click Fird and choose **Add reminder**. Enter a message and a local 24-hour time such as `16:30`. A time that has already passed schedules the reminder for tomorrow. Pending messages stay in `.data/reminders.sqlite3` until delivery. Keep Rabu running for on-time alerts. Missed reminders appear when you next start the normal app.

Fird gives a curious look when a reminder is within 15 minutes, then waves and shows a bubble and a plain-text popup when due. Gestures only play when the pet is available. Quiet mode keeps the popup and suppresses the bubble and gestures. Greetings vary by time of day. Demo mode keeps its fixed greeting and ignores reminders.

### Pet controls

Fird is the character in Rabu. Drag him while idle to see his walk cycle. Pause to watch him breathe, blink and occasionally adjust his backpack. Run `Rabu.exe --preview-emotions` from the packaged folder to review gestures, including the teaching pointer and jump.

Open **Show study tools** for saved plans, history and Python syntax checks. In connected mode, **Study** offers six official Python chapters. The capture button shares the display containing the tutor. Saved plans and selected images do not place live highlights on your desktop.

Launch from source with `python -m rabu.desktop_entry --demo-mode` after installing the desktop dependencies. Click the floating pet or press Enter to open the tutor. Drag to move, right-click or press Shift+F10 for shortcuts, and select **Pet** to collapse the tutor without ending the session. **Analyze options** opens the choices without capturing anything.

Right-click the pet to start or cancel a focus timer. The default is 25 minutes. It runs only while Rabu is open. Quiet mode suppresses greetings and motion. Size, quiet mode and the last dragged pet position are local preferences. Demo runs ignore these preferences.

### GATE practice

Right-click Fird and choose **GATE**, or open **Show study tools** in the tutor. Choose a topic or type your own, pick a revision date and save. **Start focus** starts a 15, 25, 45 or 60 minute timer for that topic. Only completed sessions count. You can cancel from the pet menu. A break reminder appears at the end.

Select a saved topic and mark it revised to schedule the next review in 1, 3, 7 and then 14 days. **Practice** offers 12 original warm-up questions covering algorithms, operating systems, databases and general aptitude. The planner accepts additional topics without generating questions. Missed questions return after another question and flag their topic for review. The score summary prioritizes outstanding misses and then the historical error rate.

Normal runs remember topics, dates, review counts, completed minutes, practice outcomes and the last saved topic and duration in the local working folder at .data/gate.sqlite. Keep this folder private. Demo sessions use an in-memory notebook that resets on exit. No cloud connection is needed for GATE practice.

Press **F1** for shortcuts. **Ctrl+Shift+A** opens analysis choices, **Ctrl+Right** advances when available, **Ctrl+Shift+R** repeats and **Esc** dismisses actions or returns to the pet. **Check step** saves a self-assessment in local history. It never inspects the desktop. Use **Verify Python** separately for syntax.

## Try the Windows motion build

Keep the whole `dist/motion/Rabu` folder together. From the repository root run `.\dist\motion\Rabu\Rabu.exe --demo-mode` for the offline demo or omit the flag for the connected tutor. The older ZIP and recovery builds predate these changes.

See [release evidence](docs/RELEASE_EVIDENCE.md) for test results and limitations, including the latest Ollama workflow timeout.

## Current status

Implemented:

- Windows/PySide6 desktop shell and lightweight pet.
- Explicit screenshot consent, local redaction, and temporary-file cleanup.
- Provider-neutral online analysis with structured response validation.
- Gemini-primary/Ollama-fallback configuration support.
- Automatic local Ollama startup for `localhost:11434`.
- Four-level Simple/Bug guidance.
- 10–20 step Complex Workflow guidance with ignored-feature disclosure.
- Highlight overlay and one-step progress controls.
- Deterministic offline demos and cached-plan replay.
- SQLite session history and end-of-session summaries.
- Python syntax verification without executing generated code.
- Windows packaging and resource-measurement scripts.

## Official Python study plans

Open **Study** in connected mode. Choose a chapter on control flow, data structures, exceptions, classes, modules or input and output. **Fetch outline and save practice plan** requests that one page from docs.python.org. Rabu uses its section headings and local exercises to build a validated plan. Saved plans include the source URL and progress, not a copy of the chapter. Arbitrary links, video retrieval and provider submission are outside this feature.

For screen-based workflows, select **Request a 10-step roadmap** before choosing an analysis action. This requests the workflow schema even when an error appears in the image. Direct goals beginning with “Walk me through…” or “Give me a roadmap…” also request ten steps. Use the checkbox for other wording.

## Quick start

From PowerShell in `E:\Rabu2`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,dev]"
```

Start the desktop app:

```powershell
.\scripts\start_rabu.ps1
```

If PowerShell blocks local scripts, run this once in a user-owned PowerShell
session, or launch the script with `powershell -ExecutionPolicy Bypass`:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

The execution-policy command is only a PowerShell setup step; it is not the
Rabu application itself.

## Desktop controls

The PySide6 window is the active UI. The HTML files under `src/rabu/ui/web` are a standalone prototype.

- **Analyze** opens a task field and the approved screen or file actions. The optional goal is limited to 500 characters. Review the destination before approving. The app redacts likely secrets in task text, and checks images locally with OCR before cloud submission. Both checks can miss secrets.
- **Settings** selects automatic fallback, primary only, secondary only or a custom endpoint. Custom chat endpoints need a model. Remote endpoints require HTTPS and a separate API key. Use a trusted endpoint. The selection and custom key last only for this run. Your `.env` stays unchanged.
- The destination label shows the intended route before approval and the responding provider after success. It identifies fallback use. It does not probe provider availability.
- An incomplete response may trigger one additional text-only correction request to the same provider. The correction uses a redacted draft and does not attach the image again. Optional invalid highlights are omitted.
- **Saved plans** resumes a validated plan at its saved position without capture, model startup or network access. Desktop analyses preserve earlier plans in `.data/plans`. Demo fixtures do not replace saved plans.
- **History** displays the latest 100 sessions from the local database. **End Session** shows a summary and a native progress diagram.
- **Verify Python** checks the syntax of a pasted snippet locally. It never runs code or sends it to a provider.

## Deterministic demos

Run the interactive desktop demos without an API key, network connection or Ollama installation.

```powershell
python -m rabu --desktop --demo-mode --scenario bug
python -m rabu --desktop --demo-mode --scenario workflow
```

Omit `--desktop` to print the first guidance item in the terminal. The helper script's `-Mode demo` option also uses this CLI path. Follow the [demo walkthrough](docs/DEMO_SCRIPT.md) for the full interaction.

## Online provider setup

Choose **Settings** for a session-only endpoint. For persistent configuration or CLI use, create or edit `.env` in the working directory. Keep existing values you need. Never commit credentials.

This example uses Gemini with an optional local Ollama fallback. Replace the placeholder privately. Remove the fallback lines if you do not have that model installed.

```dotenv
RABU_PROVIDER_ENDPOINT=https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent
RABU_PROVIDER_API_KEY=replace-with-your-key
RABU_PROVIDER_TIMEOUT=30
RABU_PROVIDER_FALLBACK_ENDPOINT=http://localhost:11434/v1/chat/completions
RABU_PROVIDER_FALLBACK_MODEL=qwen2.5vl:3b
RABU_PROVIDER_FALLBACK_TIMEOUT=120
```

For a chat endpoint set `RABU_PROVIDER_MODEL` as well. Restart Rabu after editing the file. Existing environment variables take priority over file entries.

Local primary and fallback endpoints default to 120 seconds. A remote primary defaults to 30 seconds. An explicit primary timeout also applies to a remote fallback unless you set its own timeout. Transient HTTP retries and text-only corrections use the time remaining for that provider. A fallback has its own budget.

Then analyze an explicitly approved image:

```powershell
.\scripts\start_rabu.ps1 -Mode online -ImagePath .\approved-screen.png
```

Or:

```powershell
python -m rabu --analyze .\approved-screen.png --plan-id first-analysis
```

Rabu sends the redacted image only after this explicit Analyze action. It
removes the temporary copy immediately after reading it and saves the validated CLI plan under `.data/plans/`.

When a request reaches a configured local Ollama endpoint on port 11434, Rabu checks availability and starts `ollama serve` if needed. Demo mode and offline replay never start Ollama.

Replay a saved plan without network access:

```powershell
python -m rabu --offline-plan first-analysis
```

## Packaging and measurements

Build a standalone Windows desktop package:

```powershell
.\scripts\build_windows.ps1 -InstallBuilder
```

The build script outputs `dist\Rabu`. Keep that folder together. Start either offline demo from a writable directory.

```powershell
.\dist\Rabu\Rabu.exe --demo-mode --scenario bug
.\dist\Rabu\Rabu.exe --demo-mode --scenario workflow
```

Click **Analyze**, choose a scenario and click **Run selected demo**. Use **Next** to advance, **Reveal** to request the full bug resolution, and **End Session** to read the local summary. Replace `--demo-mode` with `--verify-demo` for an automated check that exits with code 0 on success and writes demo history under the working directory.

If the executable fails to start, extract the full archive including `_internal`. If cloud analysis stops at the OCR check, verify that Windows has an OCR language installed for your profile. Local-only providers and offline demos do not require OCR. OCR can miss sensitive text. Crop or obscure private information before approving an image.

Measure a short demo run:

```powershell
.\scripts\measure_resources.ps1
```

Measurements are written to `.data/resource-measurements.csv`.

## Testing and quality

```powershell
python -m ruff check src tests
python -m pytest
```

The managed agent environment may block pytest temporary-directory cleanup.
Run the full suite from a normal Windows terminal if that occurs.

## Privacy and scope

- No continuous screen monitoring.
- No screenshot upload without explicit Analyze consent.
- No raw screenshots in SQLite or logs.
- Tutor Mode cannot edit project files.
- Model output is validated and treated as untrusted data.
- Windows is the MVP platform.
- Co-Pilot Mode remains optional and requires confirmed diffs before changes.

Start with [Project context](docs/PROJECT_CONTEXT.md) and
[Project rules](RULES.md). See [the implementation plan](PLANS.md) for
milestones and [agent instructions](AGENTS.md) for the coding workflow.

## Preview emotions

Right-click the floating pet and choose **Preview emotions** in a build that includes the gallery. Select a tile to replay its gesture or choose **Play all** for one pass. Fird breathes and blinks between gestures. Fird follows pointer movements inside the pet window. Clicking him opens the tutor with a playful reaction when idle. After nine seconds he adjusts his straps, then looks around at about 30 seconds, stretches and yawns. At 90 seconds Fird snores once and keeps blowing bubbles while visibly asleep. Disable **Sleep sound** in the pet menu to keep the bubbles, or use **Quiet mode** to disable both. The preview has its own **Sound** switch. The gallery runs separately from guidance and uses no screen capture or provider. From the project environment, run `python -m rabu.desktop_entry --preview-emotions`.


## Authoring character motion

Use the project [rabu-animation skill](.agents/skills/rabu-animation/SKILL.md) to regenerate the 68-frame atlas and inspect poses. Blender, Pillow and NumPy are authoring tools only. The desktop uses the packaged PNG and the existing sleep sound.

Select **Reaching** to watch the crouch, jump and landing. **Pointing** shows a teaching stick. During a workflow Rabu uses the pointer for a highlighted step and reaches on steps without a target. The on-screen marker identifies the actual target. The stick is a local gesture. For the standing loop, select **Idle** and let the backpack adjustment finish.
