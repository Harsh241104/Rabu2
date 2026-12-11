"""Command-line entry point for Project Rabu."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rabu.app import DemoApplication
from rabu.config import ProviderConfig, load_environment
from rabu.desktop.capture import ApprovedFileCapture, DemoCapture
from rabu.domain.enums import GuidanceMode
from rabu.domain.models import Hint, RoadmapStep
from rabu.plans.cache import PlanCache
from rabu.providers.demo import DemoProvider
from rabu.providers.ollama import OllamaRuntime, OllamaStartupError
from rabu.providers.online import OnlineProvider, ProviderError


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Project Rabu desktop companion.")
    parser.add_argument(
        "--demo-mode",
        action="store_true",
        help="Use deterministic local demo scenarios without cloud credentials.",
    )
    parser.add_argument("--scenario", choices=("bug", "workflow"), default="bug")
    parser.add_argument("--analyze", type=Path, metavar="IMAGE", help="Analyze one explicitly approved image.")
    parser.add_argument("--plan-id", default="latest", help="Cache identifier for --analyze.")
    parser.add_argument(
        "--offline-plan",
        metavar="PLAN_ID",
        help="Replay a previously cached plan without contacting a provider.",
    )
    parser.add_argument("--desktop", action="store_true", help="Launch the optional Windows desktop shell.")
    args = parser.parse_args()
    load_environment()
    if args.offline_plan:
        try:
            cache = PlanCache(Path(".data") / "plans")
            response, progress = cache.load(args.offline_plan)
            from rabu.guidance.bug_mode import BugGuidanceSession
            from rabu.guidance.engine import GuidanceEngine

            session = GuidanceEngine().start(response, progress)
            print(f"Offline plan: {response.title}")
            if isinstance(session, BugGuidanceSession):
                print(f"Hint {session.level}: {session.current_hint.text}")
            else:
                print(f"Step {session.step_number}: {session.current_step.explanation}")
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            print(f"Offline plan unavailable: {exc}")
            return 1
    elif args.desktop:
        try:
            from rabu.desktop.window import launch_desktop
        except ImportError as exc:
            print("Desktop mode requires the optional 'desktop' dependencies: PySide6.")
            print(exc)
            return 1
        return launch_desktop(demo_mode=args.demo_mode, scenario=GuidanceMode(args.scenario))
    elif args.demo_mode:
        mode = GuidanceMode(args.scenario)
        fixture = "bug_case.json" if mode is GuidanceMode.BUG else "workflow_case.json"
        payload = (Path(__file__).parents[2] / "demo" / "fixtures" / fixture).read_bytes()
        application = DemoApplication(
            DemoCapture(payload),
            DemoProvider(Path(__file__).parents[2] / "demo" / "fixtures", mode),
        )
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
        runtime = OllamaRuntime()
        try:
            config = ProviderConfig.from_environment()
            runtime.ensure(config)
            application = DemoApplication(
                ApprovedFileCapture(args.analyze),
                OnlineProvider(config),
            )
            application.analysis.cache = PlanCache(Path(".data") / "plans")
            run = application.analyze()
            print(f"Analysis ready: {run.response.title}")
            print(run.response.summary)
        except ValueError as exc:
            print(f"Setup error: {exc}")
            return 1
        except (OSError, ProviderError) as exc:
            print(f"Analysis failed: {exc}")
            return 1
        except OllamaStartupError as exc:
            print(f"Local Ollama startup failed: {exc}")
            return 1
        finally:
            runtime.stop()
    else:
        print("Project Rabu ready. Use --demo-mode or --analyze IMAGE after configuring .env.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
