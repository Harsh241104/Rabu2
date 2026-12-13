"""Build the standalone Rabu2 idle model with Python and NumPy."""

import json
import struct
from pathlib import Path

import numpy as np

data = bytearray()
views = []
accessors = []
materials = []
meshes = []
nodes = []
cache = {}


def add(a, *, times=False):
    indices = a.ndim == 1 and not times
    a = np.asarray(a, dtype="<u2" if indices else "<f4")
    views.append({"buffer": 0, "byteOffset": len(data), "byteLength": a.nbytes})
    data.extend(a.tobytes())
    data.extend(bytes(-len(data) % 4))
    item = {
        "bufferView": len(views) - 1,
        "count": len(a),
        "componentType": 5123 if indices else 5126,
        "type": "SCALAR" if a.ndim == 1 else "VEC3",
    }
    if times:
        item.update(min=[float(a.min())], max=[float(a.max())])
    elif a.ndim == 2:
        item.update(min=a.min(0).tolist(), max=a.max(0).tolist())
    accessors.append(item)
    return len(views) - 1


def ring():
    """Closed elliptical tube in the XY plane, reused for straps and handle."""
    if "ring" in cache:
        return cache["ring"]
    points, normals, indices = [], [], []
    for i in range(48):
        a = i * np.pi / 24
        for j in range(12):
            b = j * np.pi / 6
            radius = 1 + 0.16 * np.cos(b)
            points.append([radius * np.cos(a), radius * np.sin(a), np.sin(b)])
            normals.append([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), 0.16 * np.sin(b)])
            u = i * 12 + j
            v = i * 12 + (j + 1) % 12
            w, t = (u + 12) % 576, (v + 12) % 576
            indices.extend([u, w, v, v, w, t])
    normals = np.array(normals)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    cache["ring"] = {
        "attributes": {"POSITION": add(np.array(points)), "NORMAL": add(normals)},
        "indices": add(np.array(indices)),
    }
    return cache["ring"]


def shape(power, surface=None):
    if power == "ring":
        return ring()
    key = power, surface
    if key in cache:
        return cache[key]
    n = 40
    p = [[0, -1, 0]]
    f = []
    for j in range(1, 20):
        b = np.pi * (j / 20 - 0.5)
        for i in range(n):
            a = i * 2 * np.pi / n
            p.append([np.cos(b) * np.cos(a), np.sin(b), np.cos(b) * np.sin(a)])
            u = 1 + (j - 1) * n + i
            v = 1 + (j - 1) * n + (i + 1) % n
            if j == 1:
                f.extend([0, u, v])
            if j < 19:
                f.extend([u, u + n, v, v, u + n, v + n])
            else:
                f.extend([u, 19 * n + 1, v])
    p.append([0, 1, 0])
    p = np.array(p)
    normals = np.sign(p) * abs(p) ** (2 - power)
    p = np.sign(p) * abs(p) ** power
    if surface:
        # Shear the volume onto the curved front of the body. Transform
        # normals by the inverse transpose of the local shear.
        x, y, z, w, h, d = surface
        u = (p[:, 0] * w + x) / 38
        v = (p[:, 1] * h + y - 1) / 36
        r = 1 - abs(u) ** 2.5 - abs(v) ** 2.5
        p[:, 2] += (32 * r**0.4 - z) / d
        slope = 32 * r ** (-0.6) * normals[:, 2] / d
        normals[:, 0] += slope * w / 38 * u * abs(u) ** 0.5
        normals[:, 1] += slope * h / 36 * v * abs(v) ** 0.5
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    cache[key] = {
        "attributes": {"POSITION": add(p), "NORMAL": add(normals)},
        "indices": add(np.array(f)),
    }
    return cache[key]


def part(name, color, x, y, z, w, h, d, power=1, angle=0, *, fitted=False, yaw=0):
    rgb = np.array(list(bytes.fromhex(color))) / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    mat = {
        "name": color,
        "pbrMetallicRoughness": {
            "baseColorFactor": [*linear, 1],
            "metallicFactor": 0,
            "roughnessFactor": 0.35 if color == ink else 0.64,
        },
    }
    if mat not in materials:
        materials.append(mat)
    surface = (x, y, z, w, h, d) if fitted else None
    mesh = {"primitives": [dict(**shape(power, surface), material=materials.index(mat))]}
    if mesh not in meshes:
        meshes.append(mesh)
    a = np.radians(angle) / 2
    b = np.radians(yaw) / 2
    nodes.append(
        {
            "name": name,
            "mesh": meshes.index(mesh),
            "translation": [x / 100, (y + 43) / 100, z / 100],
            "scale": [w / 100, h / 100, d / 100],
            "rotation": [0, np.sin(b), np.sin(a), np.cos(a) * np.cos(b)],
        }
    )


mint = "67efba"
ink = "163043"
teal = "2c8796"
part("Body", mint, 0, 1, 0, 38, 36, 32, 0.8)
part("Bib", "d9fbf0", 0, -19.5, 27, 19, 13, 1.25, fitted=True)
for s, side in [(-1, "L"), (1, "R")]:
    part("Foot " + side, mint, s * 20, -31, 3, 12.5, 12, 16, 0.8)
    part("Strap " + side, teal, s * 32, -3, -4, 27, 22, 4, "ring", yaw=90)
    part("Arm " + side, "59e6b0", s * 39, -8, 10, 7.5, 14, 9, 1, s * 17)
    x = s * 11
    part("Eye " + side, ink, x, 6, 31, 5.2, 6.2, 2.6, 0.8)
    part("Glint " + side, "ffffff", x - 1.4, 8, 33.3, 1.85, 1.85, 0.65)
    part("Spark " + side, "ffffff", x + 2, 4, 33.3, 0.92, 0.92, 0.46)
    part("Blush " + side, "ffacaa", s * 18.5, -1, 29.7, 3.6, 1.7, 0.55, yaw=s * 20)
part("Smile", ink, 0, -2, 32, 4.8, 3.4, 1.2, 0.8)
part("Tongue", "ff8ea3", 0, -3.5, 33, 2.8, 1.5, 0.5)
part("Pack", teal, 0, -1, -34, 34, 33, 18, 0.65)
part("Zipper track", "195465", 0, -1, -34, 34.55, 33.55, 1.25, 0.65)
part("Front pouch", "216b78", 0, -12, -49, 26, 16, 8, 0.55)
part("Flap", "369aa9", 0, -5, -55, 26, 7, 3, 0.55)
part("Buckle strap", ink, 0, -12, -57, 4, 7, 1.6, 0.55)
part("Buckle", "ffcb65", 0, -12, -58.5, 3.3, 3.3, 1, 0.55)
part("Button", ink, 0, -12, -59.4, 1, 1, 0.5)
for s, side in [(-1, "L"), (1, "R")]:
    part("Side pocket " + side, "369aa9", s * 32, -15, -34, 6, 11, 10, 0.55)
    part("Trim " + side, "216b78", s * 33, -11, -34, 6, 1, 10, 0.55)
    part("Snap " + side, "ffcb65", s * 38, -15, -34, 1, 1.6, 1.6)
    part("Slider " + side, ink, s * 34, 9, -34, 1.8, 2, 2)
    part("Zip pull " + side, "c7dce5", s * 35, 5, -34, 1.5, 5, 2, 0.55)
    part("Zip tab " + side, "ffcb65", s * 35, 2, -34, 1.7, 2, 2.1, 0.55)
part("Handle", teal, 0, 31, -34, 10, 11, 3, "ring")

# Pivot each blink at the center of the eye so both highlights follow it.
roots = list(range(len(nodes)))
eyes = []
for side in ("L", "R"):
    children = [
        i
        for i, n in enumerate(nodes)
        if n["name"] in ("Eye " + side, "Glint " + side, "Spark " + side)
    ]
    pivot = nodes[children[0]]["translation"]
    for i in children:
        nodes[i]["translation"] = (np.array(nodes[i]["translation"]) - pivot).tolist()
        roots.remove(i)
    eyes.append(len(nodes))
    roots.append(len(nodes))
    nodes.append({"name": "Blink " + side, "children": children, "translation": pivot})
root = len(nodes)
nodes.append({"name": "Rabu", "children": roots})
# The origin is at the soles. A gentle stretch keeps the feet grounded.
phase = np.linspace(0, 2 * np.pi, 33)
rise = (1 - np.cos(phase)) / 2
breath = np.column_stack([1 - 0.006 * rise, 1 + 0.018 * rise, 1 + 0.008 * rise])
blink = np.array([1, 1, 0.4, 0.12, 0.12, 0.55, 1, 1])
samplers = [
    {"input": add(np.linspace(0, 4, len(phase)), times=True), "output": add(breath)},
    {
        "input": add(np.array([0, 2.45, 2.5, 2.54, 2.57, 2.62, 2.69, 4]), times=True),
        "output": add(np.column_stack([np.ones_like(blink), blink, np.ones_like(blink)])),
    },
]
channels = [
    {"sampler": int(i != root), "target": {"node": i, "path": "scale"}} for i in [root, *eyes]
]
doc = {
    "animations": [{"name": "Idle", "samplers": samplers, "channels": channels}],
    "asset": {"version": "2.0", "generator": "Rabu2"},
    "scene": 0,
    "scenes": [{"nodes": [root]}],
    "nodes": nodes,
    "meshes": meshes,
    "materials": materials,
    "accessors": accessors,
    "bufferViews": views,
    "buffers": [{"byteLength": len(data)}],
}


def chunk(tag, b):
    return struct.pack("<I4s", len(b), tag) + b


if __name__ == "__main__":
    meta = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    payload = chunk(b"JSON", meta + b" " * (-len(meta) % 4)) + chunk(b"BIN\0", data)
    Path(__file__).with_name("rabu2.glb").write_bytes(
        struct.pack("<4sII", b"glTF", 2, 12 + len(payload)) + payload
    )
