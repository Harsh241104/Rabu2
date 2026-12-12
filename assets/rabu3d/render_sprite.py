"""Bake Rabu's transparent desktop sprite from the GLB using NumPy and Pillow."""

import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE = 768


def render(pose="idle"):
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
        name = node["name"]
        if pose in ("blink", "happy", "sleep") and name.startswith(("Eye", "Glint", "Spark")):
            pos[1] = origin[1]
            node["scale"][1] *= 0.16
            if not name.startswith("Eye"):
                return
        if pose in ("sleep", "think", "error") and name == "Tongue":
            return
        if pose in ("sleep", "think", "error") and name == "Smile":
            node["scale"][0] *= 0.57
            node["scale"][1] *= 0.32 if pose == "sleep" else 0.8
        if pose == "think" and name.startswith(("Eye", "Glint", "Spark")):
            pos[1] += 0.026 if name.endswith("R") else -0.014
        if pose == "error" and name in ("Body", "Arm L", "Arm R", "Foot L", "Foot R"):
            tint = "ff9aa6"
        else:
            tint = None
        if name.startswith("Arm") and pose in ("happy", "wave", "reach", "point", "think"):
            side = 1 if name.endswith("R") else -1
            if side == 1 or pose == "happy":
                degrees = {"happy": 136, "wave": 153, "reach": 115, "point": 85, "think": 55}[pose]
                angle_arm = np.radians(degrees * side)
                pos += np.array(
                    [
                        side * 0.09 * np.sin(np.radians(degrees)) - 0.025 * side,
                        0.09 * (1 - np.cos(angle_arm)),
                        0.03,
                    ]
                )
                node["rotation"] = [0, 0, np.sin(angle_arm / 2), np.cos(angle_arm / 2)]

        for child in node.get("children", []):
            visit(child, pos)
        if "mesh" not in node:
            return
        part = doc["meshes"][node["mesh"]]["primitives"][0]
        rgb = np.array(list(bytes.fromhex(tint or doc["materials"][part["material"]]["name"])))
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
        points = points * [622, -622, 1] + [365, 665, 0]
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
        x = x.clip(0, SIZE - 1)
        y = y.clip(0, SIZE - 1)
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
    poses = ("idle", "blink", "wave", "reach", "think", "sleep", "happy", "error", "point")
    sheet = Image.new("RGBA", (768, 768))
    for i, pose in enumerate(poses):
        sheet.paste(
            render(pose).resize((256, 256), Image.Resampling.LANCZOS),
            (256 * (i % 3), 256 * (i // 3)),
        )
    sheet.save(HERE.parents[1] / "src/rabu/desktop/companion.png", optimize=True)
