"""Command-line entry point for Project Rabu."""

from __future__ import annotations

import argparse


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Project Rabu desktop companion.")
    parser.add_argument(
        "--demo-mode",
        action="store_true",
        help="Use deterministic local demo scenarios without cloud credentials.",
    )
    args = parser.parse_args()
    # The desktop composition is added in the first implementation milestone.
    print("Project Rabu scaffold ready (demo_mode=%s)" % args.demo_mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
