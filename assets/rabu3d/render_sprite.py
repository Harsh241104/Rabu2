"""Bake Rabu's transparent desktop sprite from the GLB using NumPy and Pillow."""

import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE = 768


def render():
    raw = (HERE / "rabu2.glb").read_bytes()
    length = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + length])
    binary = raw[28 + length :]

    def array(index):
        item = doc["accessors"][index]
        view = doc["bufferViews"][item["bufferView"]]
        dtype = "<f4" if item["componentType"] == 5126 else "<u2"
        return np.frombuffer(
            binary,
            dtype,
            offset=view["byteOffset"],
            count=item["count"] * (3 if dtype == "<f4" else 1),
        ).reshape(-1, 3)

    angle = np.radians(27)
    c, s = np.cos(angle), np.sin(angle)
    camera = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    depth = np.full((SIZE, SIZE), -2.0)
    pixels = np.zeros((SIZE, SIZE, 4))

    def visit(i, origin):
        node = doc["nodes"][i]
        pos = origin + node.get("translation", [0, 0, 0])
        for child in node.get("children", []):
            visit(child, pos)
        if "mesh" not in node:
            return
        part = doc["meshes"][node["mesh"]]["primitives"][0]
        rgb = np.array(list(bytes.fromhex(doc["materials"][part["material"]]["name"])))
        _, y, z, w = node["rotation"]
        rotation = (
            np.array(
                [
                    [1 - 2 * (y * y + z * z), 2 * z * w, -2 * y * w],
                    [-2 * z * w, 1 - 2 * z * z, 0],
                    [2 * y * w, 0, 1 - 2 * y * y],
                ]
            )
            @ camera
        )
        points = array(part["attributes"]["POSITION"]) * node["scale"] @ rotation + pos @ camera
        normals = array(part["attributes"]["NORMAL"]) / node["scale"] @ rotation
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        points = points * [690, -690, 1] + [356, 685, 0]
        faces = array(part["indices"])
        triangles = points[faces]
        # Evaluate barycentric coordinates inside each front-facing triangle's bounds.
        u, v = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
        det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        keep = det < -1e-7
        u, v, triangles, faces, det = u[keep], v[keep], triangles[keep], faces[keep], det[keep]
        start = np.ceil(triangles[:, :, :2].min(1)).astype(int)
        span = np.maximum(0, np.floor(triangles[:, :, :2].max(1)).astype(int) - start + 1)
        counts = span.prod(1)
        idx = np.repeat(np.arange(len(triangles)), counts)
        offset = np.arange(len(idx)) - (counts.cumsum() - counts)[idx]
        x = start[idx, 0] + offset % span[idx, 0]
        y = start[idx, 1] + offset // span[idx, 0]
        dx = x - triangles[idx, 0, 0]
        dy = y - triangles[idx, 0, 1]
        a = (dx * v[idx, 1] - dy * v[idx, 0]) / det[idx]
        b = (dy * u[idx, 0] - dx * u[idx, 1]) / det[idx]
        z = triangles[idx, 0, 2] + a * u[idx, 2] + b * v[idx, 2]
        mask = (a >= 0) & (b >= 0) & (a + b <= 1) & (z > depth[y, x])
        x, y, z, a, b, idx = [i[mask] for i in (x, y, z, a, b, idx)]
        depth[y, x] = z
        h = np.einsum("ij,ijk->ik", np.stack([1 - a - b, a, b], 1), normals[faces[idx]])
        h /= np.linalg.norm(h, axis=1)[:, None]
        light = h @ [-0.45, 0.72, 0.53]
        shine = np.maximum(0, h @ [-0.26, 0.41, 0.874]) ** 35
        pixels[y, x, :3] = (
            rgb * (0.74 + 0.31 * light[:, None]) + shine[:, None] * 22 + 20 * (1 - h[:, 2:]) ** 3
        )
        pixels[y, x, 3] = 255

    for root in doc["scenes"][0]["nodes"]:
        visit(root, np.zeros(3))
    return Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).resize(
        (384, 384), Image.Resampling.LANCZOS
    )


if __name__ == "__main__":
    render().save(HERE.parents[1] / "src/rabu/desktop/companion.png")
