"""Command-line entry point for Project Rabu."""

from __future__ import annotations

import argparse
from pathlib import Path

from rabu.app import DemoApplication
from rabu.desktop.capture import DemoCapture
from rabu.domain.enums import GuidanceMode
from rabu.providers.demo import DemoProvider


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Project Rabu desktop companion.")
    parser.add_argument(
        "--demo-mode",
        action="store_true",
        help="Use deterministic local demo scenarios without cloud credentials.",
    )
    parser.add_argument("--scenario", choices=("bug", "workflow"), default="bug")
    args = parser.parse_args()
    if args.demo_mode:
        mode = GuidanceMode(args.scenario)
        fixture = "bug_case.json" if mode is GuidanceMode.BUG else "workflow_case.json"
        payload = (Path(__file__).parents[2] / "demo" / "fixtures" / fixture).read_bytes()
        application = DemoApplication(
            DemoCapture(payload),
            DemoProvider(Path(__file__).parents[2] / "demo" / "fixtures", mode),
        )
        run = application.analyze()
        print(f"Rabu demo ready: {run.response.title}")
        print(f"Step 1: {application.repeat().text if mode is GuidanceMode.BUG else application.repeat().explanation}")
    else:
        print("Project Rabu ready. Use --demo-mode for the offline demo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
