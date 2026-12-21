# Rabu

Rabu is a Windows study companion. Fird, the animated tutor, helps you debug with questions, follow a software workflow and plan your next review.

[Meet Fird](https://meet-fird.vercel.app) · [Try the browser demo](https://meet-fird.vercel.app/#demo) · [One-minute walkthrough](docs/DEMO_SCRIPT.md) · [What works offline](#choose-a-mode)

[**Try v0.1.2 beta**](https://github.com/Harsh241104/Rabu2/releases/tag/v0.1.2) · [What we built](src/rabu/features/README.md) · [Test index](tests/README.md) · [Download stable v0.1.0 for Windows](https://github.com/Harsh241104/Rabu2/releases/download/v0.1.0/Rabu-Windows.zip) · [Checksum and release notes](https://github.com/Harsh241104/Rabu2/releases/tag/v0.1.0) · [Run from source](#quick-start)

## Meet Fird

**On a phone or computer**, choose **Try the demo**. Predict whether a score of 50 passes, then use **Next hint** and **Reveal fix**. Switch to the Blender lesson to animate a cube in 12 steps. Scroll down to find Fird in the corner. Tap for shortcuts or drag to the other side.

Both lessons use fixed examples. No sign-in, screenshot or AI key is required. For an offline presentation, download the repository and open [website/index.html](website/index.html) with its neighboring files intact. The full desktop companion requires Windows.

**Companion Home preview · 0.1.2 beta**

The dashboard below is available from source. The stable ZIP has the earlier tutor interface.

![Fird’s dashboard opens directly to Learn and Study.](website/art/home.png)

[Read the walkthrough](docs/DEMO_SCRIPT.md) · [View a still image](docs/screenshots/companion-home.png) · [Watch the stable version tour](https://github.com/Harsh241104/Rabu2/releases/download/v0.1.0/Rabu-tour.mp4)

## Choose a Windows build

| Version | How to try it |
| --- | --- |
| **Stable 0.1.0** | [Download the portable ZIP](https://github.com/Harsh241104/Rabu2/releases/download/v0.1.0/Rabu-Windows.zip). Extract the entire archive, open PowerShell in the folder containing `Rabu` and run `.\Rabu\Rabu.exe --demo-mode`. No Python installation needed. |
| **Beta 0.1.1** | [Public prerelease](https://github.com/Harsh241104/Rabu2/releases/tag/v0.1.1) with a per-user Windows installer. Open **Analyze** to choose a demo. |
| **Beta 0.1.2** | [Portable ZIP](https://github.com/Harsh241104/Rabu2/releases/download/v0.1.2/Rabu-Windows.zip) or [per-user MSI](https://github.com/Harsh241104/Rabu2/releases/download/v0.1.2/Rabu-0.1.2.msi) with Companion Home and study tools. Both are unsigned. Keep Windows protections enabled. |

The installer creates **Rabu** and **Rabu Offline Demo** Start menu entries.
Launching from those entries uses `%LOCALAPPDATA%\Rabu` for study data and settings.
Portable history stays in its original working directory. Uninstalling leaves personal files in place.
See [Windows build checks](docs/TESTING.md#windows-installer).

## Build with Codex

The [Codex Evidence Pack](docs/RELEASE_EVIDENCE.md#codex-evidence-pack) covers development, verification and remaining checks. [Windows CI](https://github.com/Harsh241104/Rabu2/actions/workflows/windows.yml) builds the package and exercises the offline demos.

### Ask the project researcher

In Codex, open this repository and use [`$rabu-researcher`](.agents/skills/rabu-researcher/SKILL.md) for answers backed by code, tests and release evidence. It distinguishes the browser demo, the source preview and the downloadable Windows build.

- `$rabu-researcher What can I demonstrate without Wi-Fi?`
- `$rabu-researcher What happens to a screenshot after I click Analyze?`
- `$rabu-researcher Which claims about Fird can we prove to a hackathon judge?`

This skill runs in the development workspace. The website and desktop app do not need Codex to run their sample lessons.

[Quick start](#quick-start) · [Modes](#choose-a-mode) · [Shortcuts](#keyboard-shortcuts) · [Provider setup](#online-provider-setup) · [Privacy](#privacy-and-scope)

| Offline tutor | Review planner |
| :---: | :---: |
| ![Fird offering the Simple/Bug demo without screen capture](docs/screenshots/tutor.png) | ![Review planner with a topic, review date and focus duration](docs/screenshots/gate.png) |

## Choose a mode

Start with **Demo** to try a lesson. For your own work, launch normally. You can use the local tools immediately and connect a provider when you need a new analysis.

| Feature | Demo | Normal app, offline | Connected |
| --- | --- | --- | --- |
| Bug hints and workflow roadmaps | Two built-in scenarios | New analysis requires a running local vision model | Configured provider |
| Saved plans | Fixtures leave saved plans unchanged | Resume from the saved step | Create and resume plans |
| Study outlines | Unavailable | Replay saved practice plans | Choose from eight trusted outlines |
| Fird, gestures, quiet mode and focus timer | Fixed greeting and temporary preferences | Local | Local |
| Exam Companion | Disabled | Local countdown and optional alerts | Local |
| Reminders | Disabled | Local, including overdue alerts | Local |
| Spaced review and quizzes | Resets on exit | Saved locally | Saved locally |
| Python syntax checks | Local | Local | Local |
| Session history and summaries | Demo runs can write local history | Local | Local |

**Offline** covers features you can use without internet access. There is no separate offline switch. For local analysis, select a local endpoint without a remote fallback and install the model beforehand. The built-in demos require no model, API key or screenshot.

## Guidance and limits

- **Simple/Bug** starts with a nudge, then explains the concept and gives a structural clue. **Next** stops at level three. Choose **Reveal** for the full resolution.
- **Complex Workflow** presents one step at a time from a 10–20 step plan and lists advanced features left out. **Repeat** revisits the current step. A screen marker appears only when a valid target is available for a live capture.
- **Check step** records your own assessment. **Verify Python** checks syntax only. Neither action confirms that a program produces the expected result.
- **End Session** shows a summary and progress diagram. **History** lists the latest 100 sessions. Keep the working folder private because it contains local study data.

## Using Companion Home

[Preview Home with a sample exam](docs/screenshots/companion-home.png)

In the 0.1.2 beta, click Fird or press **Home** while the pet has focus.
Home opens with Learn and Study. Use **Customize** to choose a nickname, role and up to three cards. **All tools** stays available even with no cards.
The current lesson takes priority over a saved offline plan. **Learn** opens
analysis choices and requires a separate approval for each input. In demo mode
it offers the two built-in lessons. Demo preferences last until exit.

Right-click Fird for **Settings**, **Hide to tray** or **Close**.
Choose **Settings → Avatar and provider** in normal mode or **Choose avatar** in demo.
Classic Fird is the default. Golden Fird uses the same tutor states and drag
controls. Normal mode remembers the choice locally. Demo mode starts fresh.
Use **Preview emotions → Movement** to try walking, running, jumping, sadness
and four pointer directions. Fast horizontal drags switch to running.

[Preview the gestures](docs/fird-soft/Personality/Motion.webp) or open the
[offline motion studio](docs/fird-soft/Personality/Preview.html) from a local checkout.
The preview simulates events without monitoring other apps.

### Local reminders

Open **Home → All tools → Reminders → Add reminder**. Enter a message and a local 24-hour time such as `16:30`. A time that has already passed schedules the reminder for tomorrow. Pending messages stay in `.data/reminders.sqlite3` until you dismiss the popup. Keep Rabu running for on-time alerts. Missed reminders appear when you next start the normal app.

Fird gives a curious look when a reminder is within 15 minutes, then waves and shows a bubble and a plain-text popup when due. Gestures only play when the pet is available. Quiet mode keeps the popup and suppresses the bubble and gestures. Greetings vary by time of day. Demo mode keeps its fixed greeting and ignores reminders.

### Exam Companion

In normal mode, open **Study → Exam Companion** or **Settings → Exam Companion**.
Save one exam name and date. An exact date shows days remaining, Today or Date passed.
An approximate date is marked as estimated. The card menu and editor control
**Show countdown** and **Exam reminders** independently. If hidden, open the
editor from Settings or All tools. Reminders start off. Enabling them schedules
future 9 AM local alerts seven days before, one day before and on the date.
Disabling reminders cancels outstanding exam alerts. **Remove exam** asks for
confirmation and clears only the exam and its alerts. The name and dates are
stored locally and can appear in reminder popups, including in quiet mode.

### Pet controls

Fird is the character in Rabu. Drag him while idle to see his walk cycle. Pause to watch him breathe, blink and occasionally adjust his backpack. Run `Rabu.exe --preview-emotions` from the packaged folder to review gestures, including the teaching pointer and jump.

Open **Show study tools** for saved plans, history and Python syntax checks. In connected mode, **Study** offers six official Python chapters, MDN JavaScript functions and SQLite SELECT. **History** searches session titles and filters by mode. Deleting a finished session leaves its saved plan available. **Progress** shows practice results and suggested topics. Try the 24 built-in questions or add your own.

For a smaller capture, choose **Select region...**, drag a rectangle and approve it. Cancel to share nothing. Region analysis skips desktop control metadata. For eligible full-display workflows on the primary monitor, **Analyze controls locally...** checks a label once after approval. A match cannot prove completion. You decide when to advance. Saved plans and selected images do not place live highlights on your desktop.

Launch from source with `python -m rabu.desktop_entry --demo-mode` after installing the desktop dependencies. Press Enter on the floating pet to open the tutor directly. Drag to move, press F1 for shortcuts, and select **Pet** to collapse the tutor without ending the session. **Analyze** opens the choices without capturing anything.

Open **Study** on Home or under All tools to start, pause, resume or cancel a focus timer. The default is 25 minutes. It runs only while Rabu is open. Quiet mode suppresses greetings and motion. Size, quiet mode and the last dragged pet position are local preferences. Demo runs ignore these preferences.

### Review planner and practice

Choose **Study → Practice and review**, or open **Show study tools** in the tutor. Choose a topic or type your own, pick a revision date and save. **Start focus** starts a 15, 25, 45 or 60 minute timer for that topic. Only completed sessions count. You can cancel from Study. A break reminder appears at the end.

Select a saved topic and mark it revised to schedule the next review in 1, 3, 7 and then 14 days. **Practice** offers 24 built-in questions across eight topics. Add your own questions for custom topics. Missed questions return after another question and flag their topic for review. The score summary prioritizes outstanding misses and then the historical error rate.

Normal runs remember topics, dates, review counts, completed minutes, practice outcomes and the last saved topic and duration in the local working folder at .data/gate.sqlite. Keep this folder private. Demo sessions use an in-memory notebook that resets on exit. No cloud connection is needed for review and practice.

### Minimize and restore

Choose **Pet** to collapse the tutor while keeping your place. To hide both windows, right-click Fird and choose **Hide to tray**, or click the tutor’s **−** button. Click the Rabu icon in the Windows notification area to restore it, or right-click the icon and choose **Restore Rabu**. If the tray is unavailable, Rabu minimizes to the taskbar.

**Close** on the pet menu exits Rabu. Resume saved focus time manually after reopening. Closed time earns no credit. Pending reminders remain saved until the next normal launch.

## Keyboard shortcuts

These work while Rabu has focus. Text fields and open dialogs can handle keys themselves. An unavailable action stays disabled.

| Keys | Action |
| --- | --- |
| Home on Fird | Open Companion Home |
| Enter or Space on Fird | Open the tutor |
| Shift+F10 or Menu on Fird | Open the pet menu |
| F1 | Show shortcuts |
| Ctrl+Shift+A | Open analysis choices without capturing anything |
| Ctrl+Right | Advance one hint or step when available |
| Ctrl+Shift+R | Repeat the current guidance |
| Ctrl+Shift+L | Open saved plans |
| Ctrl+H | Open history |
| Ctrl+Shift+P | Verify Python syntax |
| Ctrl+, | Open settings |
| Esc | Close analysis choices, return to the pet or dismiss its bubble |

## Official Python study plans

Open **Study** in connected mode. Choose a chapter on control flow, data structures, exceptions, classes, modules or input and output. **Fetch outline and save practice plan** requests that one page from docs.python.org. Rabu uses its section headings and local exercises to build a validated plan. Saved plans include the source URL and progress, not a copy of the chapter. Arbitrary links, video retrieval and provider submission are outside this feature.

For screen-based workflows, select **Request a 10-step roadmap** before choosing an analysis action. This requests the workflow schema even when an error appears in the image. Direct goals beginning with “Walk me through…” or “Give me a roadmap…” also request ten steps. Use the checkbox for other wording.

## Quick start

For the **0.1.2 source build**, use Windows, Git and Python 3.11 or newer.
Open PowerShell. Skip the first two commands if you are already in the repository root.

```powershell
git clone https://github.com/Harsh241104/Rabu2.git
Set-Location Rabu2
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[desktop,dev]"
.\.venv\Scripts\python.exe -m rabu.desktop_entry --demo-mode
```

The demo opens in the tutor. To follow the GIF, choose **Pet**, click Fird,
then choose **Learn → Try a bug hint → Next**. For the second lesson, choose
**Try a guided workflow** under Learn. Demo mode ignores provider settings.

For local reminders, exams and saved progress, close the demo and launch the regular app.

```powershell
.\.venv\Scripts\python.exe -m rabu.desktop_entry
```

The short `python` commands below assume the virtual environment is active.
You can use `.\.venv\Scripts\python.exe` directly for every command without
changing PowerShell policy. See [provider setup](#online-provider-setup) for optional connected analysis.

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

Choose **Settings** for a session-only endpoint. If no route is available, the local preset expects Ollama and `qwen2.5vl:3b` already installed. It does not install a model. Select **Apply to next analysis**, then choose Analyze again.

In source builds and the CLI, use `.env` in the working directory. Updated Windows builds after v0.1.0 read `%LOCALAPPDATA%\Rabu\.env` first, otherwise `.env` next to Rabu.exe. Keep credentials private and outside distributed ZIPs. Existing environment variables take precedence. Leave the working folder unchanged to keep using the same study history.

For a desktop route that can reach the cloud, inspect the masked image and destination. Scroll to review the entire image. Choose **Send reviewed image** only if safe. Cancel to select a smaller area. Empty OCR results stop cloud analysis. Local-only analysis does not show this upload dialog.

This template uses a chat completions endpoint and an optional local fallback. Replace the example address, model and key privately before use. Remove the fallback lines if you do not have that model installed.

```dotenv
RABU_PROVIDER_ENDPOINT=https://provider.invalid/v1/chat/completions
RABU_PROVIDER_MODEL=replace-with-your-vision-model
RABU_PROVIDER_API_KEY=replace-with-your-key
RABU_PROVIDER_TIMEOUT=30
RABU_PROVIDER_FALLBACK_ENDPOINT=http://localhost:11434/v1/chat/completions
RABU_PROVIDER_FALLBACK_MODEL=qwen2.5vl:3b
RABU_PROVIDER_FALLBACK_TIMEOUT=120
```

Set the endpoint and its key together in the same place for each provider.
The current source skips a file key when the environment selects a different URL.
An environment key alone cannot be paired with a URL from the file.
Restart Rabu after editing the file.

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
reads the selected image in memory, preserves the original and saves the validated CLI plan under `.data/plans/`.

When a request reaches a configured local Ollama endpoint on port 11434, Rabu checks availability and starts `ollama serve` if needed. Demo mode and offline replay never start Ollama.

Replay a saved plan without network access:

```powershell
python -m rabu --offline-plan first-analysis
```

## Packaging and measurements

### Website

Vercel serves the static [website](website/) directory at [meet-fird.vercel.app](https://meet-fird.vercel.app). The project uses a manual deployment with no build command. Publish only that directory. If either lesson changes, run `python scripts/export_web_lessons.py` in the project environment and [test the offline site](docs/TESTING.md#offline-website) before redeploying.

### Windows app

Build a standalone Windows desktop package:

```powershell
.\scripts\build_windows.ps1 -InstallBuilder -Verify
```

The build script produces `dist\Rabu`, a verified ZIP and a SHA-256 file. Choose a fresh `-OutputRoot` for repeat builds. Keep that folder together. Start either offline demo from a writable directory.

```powershell
.\dist\Rabu\Rabu.exe --demo-mode --scenario bug
.\dist\Rabu\Rabu.exe --demo-mode --scenario workflow
```

In the source build, click **Try a bug hint**, or use **Switch lesson**, select Blender and click **Start lesson**. Use **Next** to advance, **Reveal** to request the full bug resolution, and **End Session** to read the local summary. Replace `--demo-mode` with `--verify-demo` for an automated check that exits with code 0 on success and writes demo history under the working directory.

If the executable fails to start, extract the full archive including `_internal`. If cloud analysis stops at the OCR check, verify that Windows has an OCR language installed for your profile. Local-only providers and offline demos do not require OCR. OCR can miss sensitive text. Crop or obscure private information before approving an image.

Measure a short demo run:

```powershell
.\scripts\measure_resources.ps1
```

Measurements are written to `.data/resource-measurements.csv`.

## Testing and quality

```powershell
.\scripts\check_quality.ps1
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
- In normal mode, open **Verify Python** > **Review a local diff**. Enable Co-Pilot, select one existing file inside the working directory, paste a unified diff and review both versions before confirming. Use **Roll back last patch** in the same dialog. After reopening, select the same file to preview and confirm a restore from a compatible backup or separately confirm backup deletion. Backups remain private in `.data/backups/`. Read [the limits](docs/SECURITY.md#file-modification-safety) first.
- Live screenshots stay in memory. Local desktop workflows can show a provisional first step. Esc cancels an active stream. Only a validated full plan is saved.

Start with [Project context](docs/PROJECT_CONTEXT.md) and
[Project rules](RULES.md). See [the implementation plan](PLANS.md) for
milestones and [agent instructions](AGENTS.md) for the coding workflow.

## Preview emotions

![Fird’s gallery of twelve poses, including thinking, pointing and sleeping](docs/screenshots/fird.png)

Right-click the floating pet and choose **Settings → Preview emotions** in a build that includes the gallery. Select a tile to replay its gesture or choose **Play all** for one pass. Fird breathes and blinks between gestures. Fird follows pointer movements inside the pet window. Press Enter on Fird for the tutor and a playful reaction when idle. After nine seconds he adjusts his straps, then looks around at about 30 seconds, stretches and yawns. At 90 seconds Fird snores once and keeps blowing bubbles while visibly asleep. Disable **Sleep sound** in Settings to keep the bubbles, or use **Quiet mode** to disable both. The preview has its own **Sound** switch. The gallery runs separately from guidance and uses no screen capture or provider. From the project environment, run `python -m rabu.desktop_entry --preview-emotions`.

Select **Reaching** to watch the crouch, jump and landing. **Pointing** shows a teaching stick. During a workflow Rabu uses the pointer for a highlighted step and reaches on steps without a target. The on-screen marker identifies the actual target. The stick is a local gesture. For the standing loop, select **Idle** and let the backpack adjustment finish.

## Authoring character motion

[Classic authoring](.agents/skills/rabu-animation/SKILL.md) and
[Golden authoring](assets/rabu3d/personality/bake.py) run separately from the app.
The Windows package uses PNG and WebP frames and a local sleep sound.
