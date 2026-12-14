"""Offline transport simulation. No network, model, screen, files or credentials."""

from __future__ import annotations

import argparse
import json
from statistics import median
from time import perf_counter

from rabu.providers.guidance import first_step, parse_guidance


def synthetic_plan() -> dict:
    actions = (
        ("Open a terminal", "Start a shell in your project directory."),
        ("Check Python", "Use python --version and check the reported version."),
        ("Create the environment", "Run python -m venv .venv in the project folder."),
        ("Check the folder", "Confirm .venv contains Scripts and pyvenv.cfg on Windows."),
        ("Activate", "In Command Prompt run .venv\\Scripts\\activate.bat."),
        ("Check the interpreter", "Run where python and inspect the first location."),
        ("Check pip", "Use python -m pip --version to check the package path."),
        ("Inspect packages", "Run python -m pip list to see the isolated packages."),
        ("Check isolation", "Compare sys.prefix and sys.base_prefix in the interpreter."),
        ("Leave the environment", "Run deactivate in your shell."),
    )
    return {
        "mode": "workflow",
        "steps": [
            {"number": i, "title": a, "explanation": b} for i, (a, b) in enumerate(actions, 1)
        ],
        "title": "Python virtual environment",
        "summary": "Create and verify an isolated environment on Windows.",
        "ignored_features": ["Publishing packages"],
        "hints": [],
    }


def trial(chunk_size: int, step_first: bool) -> tuple[int, int, float, float]:
    plan = synthetic_plan()
    if not step_first:
        plan = {
            key: plan[key]
            for key in ("mode", "title", "summary", "hints", "steps", "ignored_features")
        }
    wire = json.dumps(plan, separators=(",", ":"))
    start = perf_counter()
    prefix = ""
    preview = None
    for offset in range(0, len(wire), chunk_size):
        chunk = wire[offset : offset + chunk_size]
        prefix += chunk
        if preview is None and "}" in chunk:
            preview = first_step(prefix, requested=True)
            if preview is not None:
                ready = len(prefix)
                first = perf_counter()
    result = parse_guidance(json.loads(prefix))
    if preview is None or preview != result.steps[0] or ready >= len(prefix):
        raise RuntimeError("Missing or inconsistent preview")
    return ready, len(prefix), (first - start) * 1000, (perf_counter() - start) * 1000


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.trials <= 10000:
        parser.error("Choose 1 to 10000 trials.")
    for size in (1, 8, 32):
        for order in (False, True):
            runs = [trial(size, order) for _ in range(args.trials)]
            print(
                json.dumps(
                    {
                        "simulation": "offline parser only",
                        "trials": args.trials,
                        "chunk_bytes": size,
                        "step_first": order,
                        "preview_bytes": runs[0][0],
                        "total_bytes": runs[0][1],
                        "median_preview_ms": round(median(r[2] for r in runs), 4),
                        "median_complete_ms": round(median(r[3] for r in runs), 4),
                    }
                )
            )


if __name__ == "__main__":
    main()
