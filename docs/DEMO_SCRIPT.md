# Rabu desktop demonstration

## One-minute hackathon walkthrough

1. **First 10 seconds** — Open `website/index.html` in a browser and click Fird. “This is Fird, the study buddy in Rabu. When I get stuck, Fird gives me one question to think about.”
2. **Next 20 seconds** — Open **Try the demo**. Ask the audience whether a score of 50 passes. Click **Next hint** twice, pause at the boundary clue and choose **Reveal fix**. “I decide when to see the answer.”
3. **Next 15 seconds** — Pick **Blender workflow**. Advance one step. “Here Fird breaks a project into 12 steps. I see one at a time, with advanced features left out.”
4. **Last 15 seconds** — In the Windows demo, choose **Home → Study → Practice and review → Practice**. Answer one question. “These examples and quizzes run offline. For a new task, I choose a provider and approve exactly what to share.”

Keep the Windows demo open before presenting. If Windows blocks the unsigned build, leave protections enabled and stay in the browser. Expand **More inside the Windows app** to show offline study tools. Both lessons are fixed examples. Live AI, real highlights and a remote outage are separate tests.

## Windows launch

In the presentation kit, extract everything into a writable folder and double-click `Start Fird Demo.cmd`. For the Windows-only ZIP, open PowerShell in the extracted folder and run `.\Rabu\Rabu.exe --demo-mode`. For a source launch, activate the project environment and run one of these commands from the repository root.

```powershell
python -m rabu --desktop --demo-mode --scenario bug
python -m rabu --desktop --demo-mode --scenario workflow
```

Both demos use local JSON fixtures. They require no credentials, provider connection, Ollama installation or screenshot. Without `--desktop`, the CLI prints the first guidance item and exits.

Click the pet or press Home for the dashboard. Select **Learn** for the two offline lessons. Enter on the pet opens the tutor directly. F1 shows shortcuts. Ctrl+Shift+A opens choices without capture. Tab to the demo action and press Space. Ctrl+Right advances, Ctrl+Shift+R repeats and Esc closes actions or collapses the tutor. Use Tab and Space to reveal the fourth hint explicitly. Right-click or Shift+F10 opens the pet menu.

## Simple/Bug

The source demo opens directly in the tutor. If collapsed, press Enter on Fird to reopen it or choose **Resume guidance** on Home during a lesson. For v0.1.1, use **Analyze** and **Run selected demo** instead of the new lesson buttons.

1. Click **Try a bug hint** or open **Switch lesson**, select **Python · Find the bug** and click **Start lesson**.
2. Read the first nudge. Click **Repeat** and show that the level stays the same.
3. Use **Next** twice to reach the structural clue. Confirm Next is now disabled.
4. Click **Reveal** to request level 4. Tutor Mode leaves project files untouched.
5. Click **End Session** and show the local summary.

## Complex Workflow

1. Open **Switch lesson** (or **Choose a lesson** after a summary), select **Blender · Animate a cube** and click **Start lesson**.
2. Show the first of 12 steps and the ignored features. Screen highlights require a real approved capture with a valid target.
3. Advance with **Next** and show the changing progress bar. These fixture steps demonstrate navigation and do not control Blender.
4. Click **End Session**. Show the native flow diagram, then open **History** to review the session.
5. Open **Verify Python** and check `if True` for a syntax error. The checker does not execute code.

## Optional connected and offline demonstration

Use the regular desktop app and a synthetic test image. Choose **Settings** to select a trusted provider. Open **Analyze**, enter a goal, review the route and choose **Choose Image + Analyze**. Advance once. Reopen the same working directory without a network connection and use **Saved plans** to resume. Demo runs alone do not populate the plan library.

## Optional companion walkthrough

1. Press Esc to return to Fird. Click Fird and select **Study → Practice and review**. Save a revision topic and try **Practice**. Demo progress resets on exit.
2. Choose **Settings → Preview emotions** and select a pose. Return to the pet, right-click and select **Hide to tray** and click the Rabu icon to restore it.
3. Show **Quiet mode** in Settings and the focus timer in Study. Cancel the timer before ending the walkthrough.

Exam Companion, **Add reminder** and connected chapter fetching are absent in the demo. For a separate reminder check, launch normally in a clean working directory and follow [Testing](TESTING.md#companion-regression-checks).

## Offline launch rehearsal

Start in an isolated working folder. Run both packaged self-checks first. Walk through the bug hints using Tab and request Reveal explicitly. Switch to the workflow scenario and demonstrate one step at a time, then open the summary. Use synthetic data throughout. Reserve physical display, tray and connected-provider acceptance for a separate approved run.
