"""Frozen Windows entry point for the Rabu desktop companion."""

import argparse

from rabu.desktop.window import launch_desktop
from rabu.domain.enums import GuidanceMode

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo-mode", action="store_true")
    parser.add_argument("--scenario", choices=("bug", "workflow"), default="bug")
    parser.add_argument("--verify-demo", action="store_true")
    args = parser.parse_args()
    if args.verify_demo:
        from rabu.desktop.verify_demo import verify_demo

        raise SystemExit(verify_demo(GuidanceMode(args.scenario)))
    raise SystemExit(launch_desktop(demo_mode=args.demo_mode, scenario=GuidanceMode(args.scenario)))
