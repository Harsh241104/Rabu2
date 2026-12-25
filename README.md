# Rabu

**[Try Fird in your browser](https://meet-fird.vercel.app/#demo)** · [Windows v0.1.2 beta](https://github.com/Harsh241104/Rabu2/releases/tag/v0.1.2) · [One-minute walkthrough](docs/DEMO_SCRIPT.md)

Fird is a Windows study companion who helps you debug code, learn software and plan your next review. Try two lessons without an account, screenshot or API key.

- **Debug Python.** Should a score of 50 pass? Follow three hints, then choose **Reveal** when you want the fix.
- **Learn Blender.** Animate a cube in 12 steps. Fird shows one step at a time.

![Fird’s dashboard opens directly to Learn and Study.](website/art/home.png)

| Offline tutor | Review planner |
| :---: | :---: |
| ![Fird offering the Simple/Bug demo without screen capture](docs/screenshots/tutor.png) | ![Review planner with a topic, review date and focus duration](docs/screenshots/gate.png) |

## Run on Windows

Extract the [portable ZIP](https://github.com/Harsh241104/Rabu2/releases/download/v0.1.2/Rabu-Windows.zip) and run `.\Rabu\Rabu.exe --demo-mode` in PowerShell from the extracted folder. The beta is unsigned. Keep Windows protections enabled.

To run from the repository root with Python 3.11 or newer, use PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[desktop,dev]"
.\.venv\Scripts\python.exe -m rabu.desktop_entry --demo-mode
```

Omit `--demo-mode` for reminders, study plans and your own tasks. For screen help, choose **Analyze** and approve the input. Review the masked image and destination before sending it to a cloud provider. Masking can miss private details.

[Windows guide](docs/GUIDE.md) · [Provider setup](docs/GUIDE.md#online-provider-setup) · [Privacy](docs/SECURITY.md) · [Tests](tests/README.md)

## Meet Fird

![Fird’s gallery of twelve poses, including thinking, pointing and sleeping](docs/screenshots/fird.png)

[Build with Codex evidence](docs/RELEASE_EVIDENCE.md#codex-evidence-pack) · [Agent instructions](AGENTS.md) · [Windows checks](https://github.com/Harsh241104/Rabu2/actions/workflows/windows.yml)
