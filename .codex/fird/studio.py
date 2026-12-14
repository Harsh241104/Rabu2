"""Local stdio adapter. Expose only disposable primitive studies."""

import json
import math
import runpy
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor"
BLENDER = Path(r"C:\Program Files\Blender Foundation\blender.exe")
OUTPUT = HERE.parents[1] / ".tmp" / "fird-studio"
TYPES = ["sphere", "beveled_box", "cube", "cylinder"]
VECTOR = {
    "type": "array",
    "minItems": 3,
    "maxItems": 3,
    "items": {"type": "number", "minimum": -10, "maximum": 10},
}
PROPS = {
    "type": {"type": "string", "enum": TYPES},
    "location": VECTOR,
    "dimensions": VECTOR,
    "color": VECTOR,
    "rotation": VECTOR,
    **{
        key: {"type": "number", "minimum": 0.01, "maximum": 10}
        for key in ("radius", "depth", "bevel")
    },
}
for key, low, high in (("dimensions", 0.01, 10), ("color", 0, 1)):
    PROPS[key] = {**VECTOR, "items": {"type": "number", "minimum": low, "maximum": high}}
PROPS["bevel"]["maximum"] = 1
TOOL = {
    "name": "fird_blockout",
    "description": "Create, inspect and render a new disposable Blender shape study. RGB is linear 0..1, rotation in radians. Returns local paths. Never edits an existing scene.",
    "inputSchema": {
        "type": "object",
        "required": ["items"],
        "additionalProperties": False,
        "properties": {
            "items": {
                "type": "array",
                "minItems": 1,
                "maxItems": 64,
                "items": {
                    "type": "object",
                    "properties": PROPS,
                    "required": ["type"],
                    "additionalProperties": False,
                },
            }
        },
    },
}


def validate(args):
    if (
        not isinstance(args, dict)
        or set(args) != {"items"}
        or not isinstance(args["items"], list)
        or not 1 <= len(args["items"]) <= 64
    ):
        raise ValueError("Expected 1 to 64 items")
    for item in args["items"]:
        if not isinstance(item, dict) or item.get("type") not in TYPES or set(item) - PROPS.keys():
            raise ValueError("Unsupported primitive or property")
        for key, value in item.items():
            if key == "type":
                continue
            if PROPS[key]["type"] == "array":
                if not isinstance(value, list) or len(value) != 3:
                    raise ValueError("Expected a vector")
                nums = value
            else:
                nums = [value]
            low, high = (
                (0, 1)
                if key == "color"
                else (-10, 10)
                if key in ("location", "rotation")
                else (0.01, 1 if key == "bevel" else 10)
            )
            if any(
                type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high
                for x in nums
            ):
                raise ValueError("Value outside limits")


def worker(folder):
    import bpy

    args = json.loads((folder / "request.json").read_text())
    validate(args)
    for item in args["items"]:
        if "color" in item:
            item["color"].append(1)
    addon = runpy.run_path(str(VENDOR / "blender_addon/codex_blender_addon.py"))
    addon["action_create_primitive"](args)
    scene = bpy.context.scene
    scene.cycles.samples = 8
    scene.cycles.device = "CPU"
    scene.render.resolution_x = scene.render.resolution_y = 480
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.filepath = str(folder / "study.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "study.blend"))
    bpy.ops.render.render(write_still=True)
    (folder / "scene.json").write_text(json.dumps(addon["action_inspect_scene"]({})))


def call(name, args):
    try:
        if name != TOOL["name"]:
            raise ValueError("Tool unavailable")
        validate(args)
        OUTPUT.mkdir(parents=True, exist_ok=True)
        if not OUTPUT.resolve().is_relative_to(HERE.parents[1]):
            raise ValueError("Invalid workspace")
        folder = OUTPUT / uuid.uuid4().hex
        folder.mkdir()
        (folder / "request.json").write_text(json.dumps(args, allow_nan=False))
        with (folder / "blender.log").open("wb") as log:
            result = subprocess.run(
                [
                    str(BLENDER),
                    "-b",
                    "--factory-startup",
                    "--offline-mode",
                    "--disable-autoexec",
                    "-t",
                    "3",
                    "--python-exit-code",
                    "1",
                    "-P",
                    str(HERE / "studio.py"),
                    "--",
                    str(folder),
                ],
                cwd=folder,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=100,
                check=False,
            )
        if result.returncode or not all(
            (folder / f).is_file() for f in ("scene.json", "study.png", "study.blend")
        ):
            raise RuntimeError(f"Blender failed. Review {folder}/blender.log")
        return {
            "ok": True,
            "folder": str(folder),
            "files": ["study.blend", "study.png", "scene.json"],
        }, False
    except (
        ValueError,
        TypeError,
        OverflowError,
        RuntimeError,
        OSError,
        subprocess.TimeoutExpired,
    ) as exc:
        return {"ok": False, "error": str(exc)}, True


if __name__ == "__main__":
    if "--" in sys.argv:
        worker(Path(sys.argv[-1]))
    else:
        mcp = runpy.run_path(str(VENDOR / "scripts/codex_blender_mcp.py"))
        mcp["handle_request"].__globals__.update(TOOLS=[TOOL], call_tool=call)
        mcp["main"]()
