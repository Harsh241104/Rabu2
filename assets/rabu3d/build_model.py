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


def add(a):
    a = np.asarray(a, dtype="<u2" if a.ndim == 1 else "<f4")
    views.append({"buffer": 0, "byteOffset": len(data), "byteLength": a.nbytes})
    data.extend(a.tobytes())
    data.extend(bytes(-len(data) % 4))
    item = {
        "bufferView": len(views) - 1,
        "count": len(a),
        "componentType": 5123 if a.ndim == 1 else 5126,
        "type": "SCALAR" if a.ndim == 1 else "VEC3",
    }
    if a.ndim == 2:
        item.update(min=a.min(0).tolist(), max=a.max(0).tolist())
    accessors.append(item)
    return len(views) - 1


def shape(power):
    if power in cache:
        return cache[power]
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
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    cache[power] = {
        "attributes": {"POSITION": add(np.sign(p) * abs(p) ** power), "NORMAL": add(normals)},
        "indices": add(np.array(f)),
    }
    return cache[power]


def part(name, color, x, y, z, w, h, d, power=1, angle=0):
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
    mesh = {"primitives": [dict(**shape(power), material=materials.index(mat))]}
    if mesh not in meshes:
        meshes.append(mesh)
    a = np.radians(angle) / 2
    nodes.append(
        {
            "name": name,
            "mesh": meshes.index(mesh),
            "translation": [x / 100, (y + 43) / 100, z / 100],
            "scale": [w / 100, h / 100, d / 100],
            "rotation": [0, 0, np.sin(a), np.cos(a)],
        }
    )


mint = "67efba"
ink = "163043"
teal = "2c8796"
part("Body", mint, 0, 1, 0, 38, 36, 32, 0.8)
part("Bib", "d9fbf0", 0, -20, 23, 19, 15, 8)
for s, side in [(-1, "L"), (1, "R")]:
    part("Foot " + side, mint, s * 21, -31, 2, 12, 12, 16, 0.8)
    part("Strap " + side, teal, s * 31, -5, 5, 5, 19, 20, 0.8, -s * 9)
    part("Arm " + side, "59e6b0", s * 37, -9, 11, 7, 14, 9, 1, s * 17)
    x = s * 11
    part("Eye " + side, ink, x, 6, 31, 5.2, 6.2, 2.6, 0.8)
    part("Glint " + side, "ffffff", x - 1.4, 8, 33.3, 1.85, 1.85, 0.65)
    part("Spark " + side, "ffffff", x + 2, 4, 33.3, 0.92, 0.92, 0.46)
part("Smile", ink, 0, -2, 32, 4.8, 3.4, 1.2, 0.8)
part("Tongue", "ff8ea3", 0, -3.5, 33, 2.8, 1.5, 0.5)
part("Pack", teal, 0, -2, -34, 34, 36, 19, 0.65)
part("Front pouch", "216b78", 0, -12, -50, 27, 18, 8, 0.55)
part("Flap", teal, 0, -5, -56, 27, 7, 3, 0.55)
part("Clasp", "c7dce5", 0, -11, -59, 3, 4, 1, 0.55)
for s in (-1, 1):
    part("Side pocket", "369aa9", s * 32, -15, -34, 6, 11, 10, 0.55)
    part("Trim", "216b78", s * 33, -11, -34, 6, 1, 10, 0.55)
    part("Snap", "c7dce5", s * 38, -15, -34, 1, 1.6, 1.6)
    part("Zip pull", "c7dce5", s * 34, 5, -34, 1.5, 5, 2, 0.55)
    part("Handle post", teal, s * 8, 35, -34, 3, 8, 3)
part("Handle", teal, 0, 41, -34, 10, 3, 3, 0.8)
doc = {
    "asset": {"version": "2.0", "generator": "Rabu2"},
    "scene": 0,
    "scenes": [{"nodes": list(range(len(nodes)))}],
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
