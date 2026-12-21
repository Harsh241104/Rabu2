"""Command-line entry point for Project Rabu."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rabu.bootstrap import ApplicationFactory, replay
from rabu.domain.enums import GuidanceMode
from rabu.domain.models import Hint, RoadmapStep


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Project Rabu desktop companion.")
    parser.add_argument(
        "--demo-mode",
        action="store_true",
        help="Use deterministic local demo scenarios without cloud credentials.",
    )
    parser.add_argument("--scenario", choices=("bug", "workflow"), default="bug")
    parser.add_argument(
        "--analyze", type=Path, metavar="IMAGE", help="Analyze one explicitly approved image."
    )
    parser.add_argument("--plan-id", default="latest", help="Cache identifier for --analyze.")
    parser.add_argument(
        "--offline-plan",
        metavar="PLAN_ID",
        help="Replay a previously cached plan without contacting a provider.",
    )
    parser.add_argument(
        "--desktop", action="store_true", help="Launch the optional Windows desktop shell."
    )
    args = parser.parse_args()
    if args.offline_plan:
        try:
            run = replay(args.offline_plan)
            response, item = run.response, run.current.item
            print(f"Offline plan: {response.title}")
            if isinstance(item, Hint):
                print(f"Hint {item.level}: {item.text}")
            else:
                print(f"Step {run.current.position}: {item.explanation}")
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            print(f"Offline plan unavailable: {exc}")
            return 1
    elif args.desktop:
        try:
            from rabu.features.learning.tutor import launch_desktop
        except ImportError as exc:
            print("Desktop mode requires the optional 'desktop' dependencies: PySide6.")
            print(exc)
            return 1
        return launch_desktop(demo_mode=args.demo_mode, scenario=GuidanceMode(args.scenario))
    elif args.demo_mode:
        mode = GuidanceMode(args.scenario)
        application = ApplicationFactory(demo_mode=True).create(scenario=mode)
        run = application.analyze()
        print(f"Rabu demo ready: {run.response.title}")
        current = application.repeat()
        if mode is GuidanceMode.BUG:
            assert isinstance(current, Hint)
            print(f"Step 1: {current.text}")
        else:
            assert isinstance(current, RoadmapStep)
            print(f"Step 1: {current.explanation}")
    elif args.analyze:
        factory = ApplicationFactory()
        try:
            application = factory.create(source=args.analyze)
            run = application.analyze(plan_id=args.plan_id)
            print(f"Analysis ready: {run.response.title}")
            print(run.response.summary)
        except ValueError as exc:
            print(f"Setup error: {exc}")
            return 1
        except (OSError, RuntimeError) as exc:
            print(f"Analysis failed: {exc}")
            return 1
        finally:
            factory.close()
    else:
        print("Project Rabu ready. Use --demo-mode or --analyze IMAGE after configuring .env.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
