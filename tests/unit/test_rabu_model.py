"""Check the shipped GLB without adding a desktop or test dependency."""

import json
import math
import struct
from pathlib import Path


def test_rabu_idle_asset():
    raw = (Path(__file__).parents[2] / "assets/rabu3d/rabu2.glb").read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    assert (magic, version, size, kind) == (b"glTF", 2, len(raw), b"JSON")
    doc = json.loads(raw[20 : 20 + length])
    binary = raw[28 + length :]
    assert len(binary) == doc["buffers"][0]["byteLength"]

    def values(index):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        offset = view["byteOffset"]
        fmt = "<" + ("H" if a["componentType"] == 5123 else "f") * (3 if a["type"] == "VEC3" else 1)
        rows = list(struct.iter_unpack(fmt, binary[offset : offset + view["byteLength"]]))
        assert len(rows) == a["count"]
        assert all(math.isfinite(v) for row in rows for v in row)
        return rows

    for mesh in doc["meshes"]:
        part = mesh["primitives"][0]
        vertices = values(part["attributes"]["POSITION"])
        normals = values(part["attributes"]["NORMAL"])
        assert len(vertices) == len(normals)
        assert all(abs(math.hypot(*n) - 1) < 1e-5 for n in normals)
        indices = values(part["indices"])
        assert len(indices) % 3 == 0 and max(indices)[0] < len(vertices)
    (idle,) = doc["animations"]
    assert idle["name"] == "Idle"
    targets = set()
    for channel in idle["channels"]:
        target = channel["target"]
        assert target["path"] == "scale"
        targets.add(doc["nodes"][target["node"]]["name"])
        sampler = idle["samplers"][channel["sampler"]]
        times = values(sampler["input"])
        scales = values(sampler["output"])
        assert len(times) == len(scales)
        assert times == sorted(set(times)) and times[0] == (0,) and times[-1] == (4,)
        assert scales[0] == scales[-1] == (1, 1, 1)
        assert len(set(scales)) > 1 and all(min(row) > 0 for row in scales)
    assert targets == {"Rabu", "Blink L", "Blink R"}
