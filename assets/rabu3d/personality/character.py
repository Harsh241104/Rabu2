"""Golden Fird character source. Run only via the standalone background bake."""

import math
from contextlib import suppress
from math import atan2, cos, pi, radians, sin, sqrt

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

# ----------------------------------------------------------------------------------------------
# GLOBAL SETTINGS
# ----------------------------------------------------------------------------------------------
CHAR_HEIGHT = 0.90  # final height in Blender units (feet at Z=0)

HEX_MINT = "#57E1BC"
HEX_CREAM = "#FBF6EE"
HEX_TEAL = "#103C53"
HEX_GOLD = "#AEE6D8"
HEX_BLUSH = "#FF8280"
HEX_EYE = "#101735"
HEX_LINE = "#14203C"

MAT_NAMES = [
    "Fird_BodyVinyl",
    "Fird_CreamSoft",
    "Fird_BeanieKnit",
    "Fird_BackpackCanvas",
    "Fird_GoldHardware",
    "Fird_EyeBlack",
    "Fird_EyeCatchlight",
    "Fird_BlushCoral",
    "Fird_FaceLine",
    "Fird_BadgeLetter",
]
(M_BODY, M_CREAM, M_BEANIE, M_CANVAS, M_GOLD, M_EYE, M_CATCH, M_BLUSH, M_LINE, M_BADGE) = range(10)

# Body = one plump "pill" super-ellipsoid (head + torso are the same volume)
BODY_ZC, BODY_RX, BODY_RY, BODY_RZ, BODY_P = 0.42, 0.285, 0.262, 0.330, 2.6

# Beanie (dome hugs the body, the folded cuff is a thicker ring around it)
DOME_GAP = 0.022
CUFF_Z, CUFF_RR, CUFF_RV = 0.631, 0.032, 0.048

# Arms (shoulder point -> hand point, mirrored for the right side)
ARM_P0 = Vector((0.255, 0.000, 0.365))
ARM_P1 = Vector((0.355, -0.065, 0.150))

# Face layout (z heights on the body surface)
EYE_X, EYE_Z = 0.106, 0.466
MOUTH_Z = 0.385
BROW_Z = 0.544
BLUSH_X, BLUSH_Z = 0.163, 0.398

# Backpack
BAG_C = Vector((0.0, 0.303, 0.267))
BAG_S = Vector((0.340, 0.170, 0.350))
BAG_R = 0.075
LEG_LIFT = 0.040  # extra leg length: everything above the feet is raised by this much
BUILD = {}  # information handed from build_mesh() to the rig / shape-key step
FPS = 24
SK_NAMES = [
    "Blink",
    "Half_Lid_Sleepy",
    "Gaze_Left",
    "Gaze_Right",
    "Gaze_Up",
    "Mouth_O_Snore",
    "Mouth_Happy_Open",
    "Mouth_Frown_Error",
]
FACE_PROPS = ["sk_" + name for name in SK_NAMES] + ["bubble", "pointer"]
FACE_PROPS += ["ask", "aim"]
FACE_KEY_BINDINGS = {
    "Look_L": "sk_Gaze_Left",
    "Look_R": "sk_Gaze_Right",
    "Look_Up": "sk_Gaze_Up",
    "Heavy_Lids": "sk_Half_Lid_Sleepy",
    "Sad": "sk_Mouth_Frown_Error",
    "Question": "ask",
    "Blink": "sk_Blink",
    "Happy_Smile": "sk_Mouth_Happy_Open",
    "Surprised_O": "sk_Mouth_O_Snore",
}


# ----------------------------------------------------------------------------------------------
# SMALL MATH HELPERS
# ----------------------------------------------------------------------------------------------
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgba(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), a)


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def mat_cols(a, b, c):
    return Matrix(((a.x, b.x, c.x), (a.y, b.y, c.y), (a.z, b.z, c.z)))


def rot_from_z(axis):
    return Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized()).to_matrix()


def mirror(v, sx):
    return Vector((v.x * sx, v.y, v.z))


def catmull(points, n):
    """Catmull-Rom through 2D points -> n samples."""
    pts = [points[0]] + list(points) + [points[-1]]
    segs = len(points) - 1
    out = []
    for k in range(n):
        t = k / (n - 1) * segs
        i = min(int(t), segs - 1)
        f = t - i
        p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
        res = []
        for d in range(2):
            a, b, c, e = p0[d], p1[d], p2[d], p3[d]
            res.append(
                0.5
                * (
                    (2 * b)
                    + (-a + c) * f
                    + (2 * a - 5 * b + 4 * c - e) * f * f
                    + (-a + 3 * b - 3 * c + e) * f**3
                )
            )
        out.append(tuple(res))
    return out


# ----------------------------------------------------------------------------------------------
# BODY SURFACE MODEL  (used to stick face, patches and straps exactly onto the body)
# ----------------------------------------------------------------------------------------------
def super_r(zn, p=BODY_P):
    a = abs(zn)
    return 0.0 if a >= 1.0 else (1.0 - a**p) ** (1.0 / p)


def body_radii_at(z):
    s = super_r((z - BODY_ZC) / BODY_RZ)
    return BODY_RX * s, BODY_RY * s


def _body_field(x, y, z):
    return sqrt((x / BODY_RX) ** 2 + (y / BODY_RY) ** 2) - super_r((z - BODY_ZC) / BODY_RZ)


def body_normal(p):
    e = 1e-4
    n = Vector(
        (
            _body_field(p.x + e, p.y, p.z) - _body_field(p.x - e, p.y, p.z),
            _body_field(p.x, p.y + e, p.z) - _body_field(p.x, p.y - e, p.z),
            _body_field(p.x, p.y, p.z + e) - _body_field(p.x, p.y, p.z - e),
        )
    )
    return n.normalized()


def body_surface(x, z, offset=0.0):
    """Point on the FRONT of the body at (x, z) -> (position, outward normal)."""
    s = super_r((z - BODY_ZC) / BODY_RZ)
    val = max(s * s - (x / BODY_RX) ** 2, 0.0)
    p = Vector((x, -BODY_RY * sqrt(val), z))
    n = body_normal(p)
    return p + n * offset, n


def body_frame(x, z):
    p, n = body_surface(x, z)
    tx = Vector((0, 0, 1)).cross(n).normalized()
    tup = n.cross(tx).normalized()
    return p, n, tx, tup


def body_point_angle(theta, z, offset=0.0):
    """theta = 0 front, +90deg = character-left side (+X), 180deg = back."""
    rx, ry = body_radii_at(z)
    p = Vector((rx * sin(theta), -ry * cos(theta), z))
    n = body_normal(p)
    return p + n * offset, n


def bag_back_y(x, z):
    """Back (+Y) surface of the rounded-box backpack at (x, z)."""
    hx, hz = BAG_S.x / 2, BAG_S.z / 2
    dx = max(abs(x) - (hx - BAG_R), 0.0)
    dz = max(abs(z - BAG_C.z) - (hz - BAG_R), 0.0)
    inside = max(BAG_R**2 - dx * dx - dz * dz, 0.0)
    return BAG_C.y + (BAG_S.y / 2 - BAG_R) + sqrt(inside)


# ----------------------------------------------------------------------------------------------
# SWEEP (tube / ribbon) COORDINATES - shared by mesh building and by the shape keys
# ----------------------------------------------------------------------------------------------
def sweep_coords(pts, nrefs, hw, ht, nv=6, expo=2.0):
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            T = pts[1] - pts[0]
        elif i == n - 1:
            T = pts[-1] - pts[-2]
        else:
            T = pts[i + 1] - pts[i - 1]
        T = T.normalized()
        N = nrefs[i] - T * nrefs[i].dot(T)
        N = N.normalized()
        B = T.cross(N)
        u = i / (n - 1)
        w, t = hw(u), ht(u)
        ring = []
        for j in range(nv):
            a = 2.0 * pi * j / nv
            c, s = cos(a), sin(a)
            if not math.isclose(expo, 2.0):
                c = (1 if c >= 0 else -1) * abs(c) ** (2.0 / expo)
                s = (1 if s >= 0 else -1) * abs(s) ** (2.0 / expo)
            ring.append(p + B * (w * c) + N * (t * s))
        rings.append(ring)
    return rings


def taper(r, power=6.0):
    """Radius profile that closes both ends of a tube with a round cap."""
    return lambda u: r * max(0.0, 1.0 - abs(2.0 * u - 1.0) ** power) ** 0.5


def face_path(xz_list, lift=0.0035):
    pts, nrefs = [], []
    for x, z in xz_list:
        p, n = body_surface(x, z, lift)
        pts.append(p)
        nrefs.append(n)
    return pts, nrefs


def mouth_xz(w=0.040, k=0.016, zc=MOUTH_Z, n=16):
    out = []
    for i in range(n):
        u = i / (n - 1)
        x = -w + 2 * w * u
        out.append((x, zc + k * (x / w) ** 2))
    return out


def mouth_o_xz(r=0.021, zc=MOUTH_Z - 0.004, n=16):
    out = []
    for i in range(n):
        u = i / (n - 1)
        phi = -0.985 * pi + 1.97 * pi * u
        out.append((r * 0.92 * sin(phi), zc - r * cos(phi)))
    return out


def brow_xz(xc, zb, bw=0.030, arch=0.013, n=12):
    out = []
    for i in range(n):
        t = 2.0 * i / (n - 1) - 1.0
        out.append((xc + bw * t, zb + arch * (1.0 - t * t)))
    return out


# ----------------------------------------------------------------------------------------------
# MESH BUILDER  (pure bmesh, no bpy.ops -> works in any context)
# ----------------------------------------------------------------------------------------------
class FirdBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.layer = self.bm.verts.layers.int.new("fird_part")
        self.seq_layer = self.bm.verts.layers.int.new("fird_seq")
        self.counter = 0
        self.part_ids = {}
        self.part_names = []
        self.part_verts = {}

    # -- bookkeeping --------------------------------------------------------------------------
    def pid(self, name):
        if name not in self.part_ids:
            self.part_ids[name] = len(self.part_names)
            self.part_names.append(name)
        return self.part_ids[name]

    def _finish_part(self, part, verts, mat, smooth=True):
        pid = self.pid(part)
        verts = [v for v in verts if v.is_valid]
        for v in verts:
            v[self.layer] = pid
            v[self.seq_layer] = self.counter
            self.counter += 1
            for f in v.link_faces:
                f.material_index = mat
                f.smooth = smooth
        return verts

    # -- primitives ---------------------------------------------------------------------------
    def ellipsoid(
        self,
        part,
        center,
        radii,
        mat,
        rot=None,
        p=2.0,
        seg=24,
        rings=14,
        cut_z=None,
        post=None,
        smooth=True,
    ):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=1.0)
        verts = res["verts"]
        if not math.isclose(p, 2.0):
            for v in verts:
                x, y, z = v.co
                rh = sqrt(max(1.0 - z * z, 0.0))
                if rh > 1e-6:
                    s = super_r(z, p) / rh
                    v.co = Vector((x * s, y * s, z))
        rot3 = rot if rot is not None else Matrix.Identity(3)
        M = (
            Matrix.Translation(Vector(center))
            @ rot3.to_4x4()
            @ Matrix.Diagonal(Vector((radii[0], radii[1], radii[2], 1.0)))
        )
        bmesh.ops.transform(self.bm, matrix=M, verts=verts)
        if cut_z is not None:
            doomed = [v for v in verts if v.co.z < cut_z]
            bmesh.ops.delete(self.bm, geom=doomed, context="VERTS")
            verts = [v for v in verts if v.is_valid]
        if post is not None:
            for v in verts:
                v.co = post(v.co.copy())
        return self._finish_part(part, verts, mat, smooth)

    def torus(self, part, center, rot, rx, ry, rr, rv, mat, nu=32, nv=6, ribs=0, amp=0.0):
        """Elliptical ring (rx, ry) with a tube of radial radius rr / vertical radius rv."""
        rot3 = rot if rot is not None else Matrix.Identity(3)
        grid = []
        for iu in range(nu):
            u = 2 * pi * iu / nu
            row = []
            for iv in range(nv):
                v_ = 2 * pi * iv / nv
                rib = amp * sin(ribs * u) * (0.5 + 0.5 * cos(v_)) if ribs else 0.0
                radial = rr * cos(v_) + rib
                co = Vector(((rx + radial) * cos(u), (ry + radial) * sin(u), rv * sin(v_)))
                row.append(self.bm.verts.new(Vector(center) + rot3 @ co))
            grid.append(row)
        for iu in range(nu):
            for iv in range(nv):
                self.bm.faces.new(
                    (
                        grid[iu][iv],
                        grid[(iu + 1) % nu][iv],
                        grid[(iu + 1) % nu][(iv + 1) % nv],
                        grid[iu][(iv + 1) % nv],
                    )
                )
        return self._finish_part(part, [v for row in grid for v in row], mat)

    def sweep(self, part, pts, nrefs, hw, ht, mat, nv=6, expo=2.0, cap=False, smooth=True):
        rings = sweep_coords(pts, nrefs, hw, ht, nv, expo)
        grid = [[self.bm.verts.new(c) for c in ring] for ring in rings]
        for i in range(len(grid) - 1):
            for j in range(nv):
                j2 = (j + 1) % nv
                self.bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j2], grid[i][j2]))
        if cap:
            self.bm.faces.new(grid[0])
            self.bm.faces.new(list(reversed(grid[-1])))
        verts = [v for row in grid for v in row]  # i-major order (used by shape keys)
        return self._finish_part(part, verts, mat, smooth)

    def rounded_box(self, part, center, size, radius, mat, rot=None, cuts=4, smooth=True):
        # build a welded, subdivided unit cube directly (no bmesh.ops needed)
        n = cuts + 1
        weld = {}

        def vtx(co):
            key = (round(co[0] * 1e4), round(co[1] * 1e4), round(co[2] * 1e4))
            if key not in weld:
                weld[key] = self.bm.verts.new(Vector(co))
            return weld[key]

        for axis in range(3):
            for sgn in (-0.5, 0.5):
                a1, a2 = (axis + 1) % 3, (axis + 2) % 3
                grid = []
                for i in range(n + 1):
                    row = []
                    for j in range(n + 1):
                        co = [0.0, 0.0, 0.0]
                        co[axis] = sgn
                        co[a1] = -0.5 + i / n
                        co[a2] = -0.5 + j / n
                        row.append(vtx(co))
                    grid.append(row)
                for i in range(n):
                    for j in range(n):
                        q = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
                        nrm = (q[1].co - q[0].co).cross(q[3].co - q[0].co)
                        if nrm[axis] * sgn < 0:
                            q.reverse()
                        self.bm.faces.new(q)
        verts = list(weld.values())
        h = Vector((size[0] / 2, size[1] / 2, size[2] / 2))
        inner_lim = Vector((max(h.x - radius, 0), max(h.y - radius, 0), max(h.z - radius, 0)))
        rot3 = rot if rot is not None else Matrix.Identity(3)
        for v in verts:
            p = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
            inner = Vector(
                (
                    max(-inner_lim.x, min(inner_lim.x, p.x)),
                    max(-inner_lim.y, min(inner_lim.y, p.y)),
                    max(-inner_lim.z, min(inner_lim.z, p.z)),
                )
            )
            d = p - inner
            if d.length > 1e-9:
                p = inner + d.normalized() * radius
            v.co = Vector(center) + rot3 @ p
        return self._finish_part(part, verts, mat, smooth)

    def box(self, part, center, size, mat, rot=None, smooth=False):
        rot3 = rot if rot is not None else Matrix.Identity(3)
        M = (
            Matrix.Translation(Vector(center))
            @ rot3.to_4x4()
            @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0)))
        )
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        return self._finish_part(part, res["verts"], mat, smooth)

    def disc(self, part, center, rot, radius, depth, mat, seg=28):
        rot3 = rot if rot is not None else Matrix.Identity(3)
        M = Matrix.Translation(Vector(center)) @ rot3.to_4x4()
        res = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=seg,
            radius1=radius,
            radius2=radius,
            depth=depth,
            matrix=M,
        )
        return self._finish_part(part, res["verts"], mat, True)

    def surface_patch(self, part, cx, cz, rx, rz, bulge, mat, na=32, nr=6, rim=-0.004):
        """Oval patch that hugs the front of the body (smooth bulge, hidden rim under the skin)."""
        bm = self.bm

        def vert(a, b, off):
            x = cx + a * rx
            z = cz + b * rz
            lim = body_radii_at(z)[0] * 0.985
            x = max(-lim, min(lim, x))
            p, _n = body_surface(x, z, off)
            return bm.verts.new(p)

        center = vert(0.0, 0.0, bulge)
        rings = []
        for j in range(1, nr + 1):
            rho = j / nr
            off = (bulge - rim) * (1 - rho * rho) + rim
            rings.append(
                [
                    vert(rho * cos(2 * pi * i / na), rho * sin(2 * pi * i / na), off)
                    for i in range(na)
                ]
            )
        for i in range(na):
            bm.faces.new((center, rings[0][i], rings[0][(i + 1) % na]))
        for j in range(nr - 1):
            for i in range(na):
                i2 = (i + 1) % na
                bm.faces.new((rings[j][i], rings[j + 1][i], rings[j + 1][i2], rings[j][i2]))
        verts = [center] + [v for r in rings for v in r]
        return self._finish_part(part, verts, mat, True)


# ----------------------------------------------------------------------------------------------
# 1) MATERIALS
# ----------------------------------------------------------------------------------------------
def _set(node, names, value):
    if isinstance(names, str):
        names = [names]
    for n in names:
        sock = node.inputs.get(n)
        if sock is not None:
            with suppress(AttributeError, TypeError, ValueError):
                sock.default_value = value
                return True
    return False


def _new_material(name, color_hex):
    mat = bpy.data.materials.new(name)
    with suppress(AttributeError, TypeError, ValueError):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    rgba = hex_to_rgba(color_hex)
    _set(bsdf, "Base Color", rgba)
    mat.diffuse_color = rgba
    return mat, nt, bsdf


def _coord(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1200, 0)
    return tc.outputs["Object"]


def _noise(nt, vec, scale, detail=5.0, rough=0.55):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _wave(nt, vec, scale, direction="X", distortion=0.0):
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"
    w.bands_direction = direction
    w.wave_profile = "SIN"
    w.inputs["Scale"].default_value = scale
    w.inputs["Distortion"].default_value = distortion
    nt.links.new(vec, w.inputs["Vector"])
    return w.outputs["Fac"]


def _math(nt, op, a, b=None, vb=None, clamp=False):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    m.use_clamp = clamp
    for idx, val in ((0, a), (1, b)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            m.inputs[idx].default_value = val
        else:
            nt.links.new(val, m.inputs[idx])
    return m.outputs["Value"]


def _bump(nt, bsdf, height, strength, distance):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(height, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def create_materials():
    mats = []

    # 1. Body vinyl - soft-touch matte, mint
    mat, nt, b = _new_material(MAT_NAMES[M_BODY], HEX_MINT)
    _set(b, "Roughness", 0.42)
    _set(b, ["Subsurface Weight", "Subsurface"], 0.15)
    _set(b, "Subsurface Radius", (0.6, 0.9, 0.6))
    _set(b, "Subsurface Scale", 0.02)
    _bump(nt, b, _noise(nt, _coord(nt), 700.0, 6.0, 0.6), 0.12, 0.0004)
    mats.append(mat)

    # 2. Cream rubber / fabric (belly, gloves, socks, ribbed cuffs are modelled geometry)
    mat, nt, b = _new_material(MAT_NAMES[M_CREAM], HEX_CREAM)
    _set(b, "Roughness", 0.50)
    _set(b, ["Sheen Weight", "Sheen"], 0.15)
    co = _coord(nt)
    weave = _math(nt, "ADD", _wave(nt, co, 380.0, "X"), _wave(nt, co, 380.0, "Z"))
    fine = _math(nt, "MULTIPLY", _noise(nt, co, 500.0, 4.0), 0.5)
    _bump(nt, b, _math(nt, "ADD", weave, fine), 0.18, 0.0006)
    mats.append(mat)

    # 3. Knit beanie - wool: meridian ribs (atan2) + stitch rows + fuzz
    mat, nt, b = _new_material(MAT_NAMES[M_BEANIE], "#116478")
    _set(b, "Roughness", 0.85)
    _set(b, ["Sheen Weight", "Sheen"], 0.4)
    _set(b, "Sheen Tint", hex_to_rgba("#2F7F73"))
    _set(b, "Sheen Roughness", 0.5)
    co = _coord(nt)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(co, sep.inputs["Vector"])
    ang = _math(nt, "ARCTAN2", sep.outputs["Y"], sep.outputs["X"])
    rib = _math(nt, "SINE", _math(nt, "MULTIPLY", ang, 40.0))
    rib = _math(nt, "MULTIPLY", _math(nt, "ADD", rib, 1.0), 0.5)
    rows = _wave(nt, co, 120.0, "Z", 0.5)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 260.0
    nt.links.new(co, vor.inputs["Vector"])
    height = _math(
        nt,
        "ADD",
        _math(nt, "MULTIPLY", rib, 0.55),
        _math(
            nt,
            "ADD",
            _math(nt, "MULTIPLY", rows, 0.25),
            _math(nt, "MULTIPLY", vor.outputs["Distance"], 0.35),
        ),
    )
    _bump(nt, b, height, 1.0, 0.0035)
    mats.append(mat)

    # 4. Backpack canvas / nylon - tight cross-hatch weave
    mat, nt, b = _new_material(MAT_NAMES[M_CANVAS], HEX_TEAL)
    _set(b, "Roughness", 0.65)
    _set(b, ["Sheen Weight", "Sheen"], 0.2)
    co = _coord(nt)
    hatch = _math(
        nt,
        "ADD",
        _wave(nt, co, 330.0, "X"),
        _math(nt, "ADD", _wave(nt, co, 330.0, "Y"), _wave(nt, co, 330.0, "Z")),
    )
    _bump(nt, b, hatch, 0.35, 0.0006)
    mats.append(mat)

    # 5. Brushed gold hardware
    mat, nt, b = _new_material(MAT_NAMES[M_GOLD], HEX_GOLD)
    _set(b, "Metallic", 0.08)
    _set(b, "Roughness", 0.55)
    _set(b, "Anisotropic", 0.5)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (500.0, 500.0, 10.0)  # long vertical streaks
    nt.links.new(_coord(nt), mp.inputs["Vector"])
    _bump(nt, b, _noise(nt, mp.outputs["Vector"], 1.0, 3.0, 0.6), 0.15, 0.0004)
    mats.append(mat)

    # 6a. Glossy black eyes
    mat, nt, b = _new_material(MAT_NAMES[M_EYE], HEX_EYE)
    _set(b, "Roughness", 0.05)
    _set(b, ["Specular IOR Level", "Specular"], 0.24)
    mats.append(mat)

    # 6b. White emissive catchlights
    mat, nt, b = _new_material(MAT_NAMES[M_CATCH], "#FFFFFF")
    _set(b, "Roughness", 0.1)
    _set(b, ["Emission Color", "Emission"], (1.0, 1.0, 1.0, 1.0))
    _set(b, "Emission Strength", 3.0)
    mats.append(mat)

    # 6c. Coral blush
    mat, nt, b = _new_material(MAT_NAMES[M_BLUSH], HEX_BLUSH)
    _set(b, "Roughness", 0.7)
    mats.append(mat)

    # extra: brows + mouth line
    mat, nt, b = _new_material(MAT_NAMES[M_LINE], HEX_LINE)
    _set(b, "Roughness", 0.35)
    mats.append(mat)

    # extra: "F" letter on the badge
    mat, nt, b = _new_material(MAT_NAMES[M_BADGE], "#103C53")
    _set(b, "Roughness", 0.4)
    mats.append(mat)
    mat, nt, b = _new_material("Fird_Honey", "#FFB42F")
    _set(b, "Metallic", 0.08)
    _set(b, "Roughness", 0.55)
    mats.append(mat)
    return mats


M_ACCENT = 10


# ----------------------------------------------------------------------------------------------
# 2) MESH
# ----------------------------------------------------------------------------------------------
def build_mesh(materials):
    B = FirdBuilder()
    info = {"eyes": {}, "catch": {}, "blush": {}}

    # ---- body (head + torso = one pill) ---------------------------------------------------
    B.ellipsoid(
        "BODY", (0, 0, BODY_ZC), (BODY_RX, BODY_RY, BODY_RZ), M_BODY, p=BODY_P, seg=56, rings=36
    )

    # ---- belly patch ----------------------------------------------------------------------
    B.surface_patch("BELLY", 0.0, 0.235, 0.149, 0.105, 0.010, M_CREAM, na=48, nr=7, rim=0.0006)

    # ---- arms + gloves + ribbed cuffs ----------------------------------------------------
    for side, sx in (("L", 1), ("R", -1)):
        p0, p1 = mirror(ARM_P0, sx), mirror(ARM_P1, sx)
        axis = (p1 - p0).normalized()
        length = (p1 - p0).length
        rot = rot_from_z(axis)
        for start, end, radius in [(0, 0.39, 0.059), (0.39, 0.71, 0.053)]:
            B.ellipsoid(
                "ARM_" + side,
                p0 + axis * length * (start + end) / 2,
                (radius, radius, length * (end - start) / 2 + 0.042),
                M_BODY,
                rot=rot,
                seg=18,
                rings=10,
            )
        B.torus(
            "CUFF_ARM_" + side,
            p0 + axis * length * 0.66,
            rot,
            0.056,
            0.056,
            0.016,
            0.021,
            M_ACCENT,
            nu=32,
            nv=8,
            ribs=8,
            amp=0.001,
        )
        gc = p0 + axis * length * 0.84
        B.ellipsoid(
            "GLOVE_" + side, gc, (0.058, 0.056, 0.060), M_CREAM, rot=rot, p=2.6, seg=20, rings=12
        )
        # small thumb nub on the front / inner side of the mitten
        tc = gc + Vector((-0.032 * sx, -0.046, 0.012))
        trot = rot_from_z(Vector((-0.35 * sx, -0.55, -0.75)))
        B.ellipsoid("GLOVE_" + side, tc, (0.027, 0.027, 0.036), M_CREAM, rot=trot, seg=14, rings=8)

    # ---- legs + socks --------------------------------------------------------------------
    for side, sx in (("L", 1), ("R", -1)):
        lx = 0.115 * sx
        B.ellipsoid(
            "LEG_" + side, (lx, -0.010, 0.165), (0.066, 0.066, 0.090), M_BODY, seg=12, rings=8
        )
        B.ellipsoid(
            "FOOT_" + side,
            (lx, -0.050, 0.056),
            (0.088, 0.110, 0.056),
            M_CREAM,
            p=2.6,
            seg=24,
            rings=14,
        )
        B.torus(
            "CUFF_LEG_" + side,
            (lx, -0.036, 0.094),
            None,
            0.078,
            0.082,
            0.020,
            0.027,
            M_BEANIE,
            nu=36,
            nv=8,
            ribs=12,
            amp=0.001,
        )

    # ---- beanie --------------------------------------------------------------------------
    def dome_post(co):
        k = 1.0 + 0.019 * sin(16 * atan2(co.y, co.x))
        return Vector((co.x * k, co.y * k, co.z))

    B.ellipsoid(
        "BEANIE_DOME",
        (0, 0, BODY_ZC),
        (BODY_RX + DOME_GAP, BODY_RY + DOME_GAP, BODY_RZ + DOME_GAP + 0.006),
        M_BEANIE,
        p=BODY_P,
        seg=52,
        rings=14,
        cut_z=0.600,
        post=dome_post,
    )
    brx, bry = body_radii_at(CUFF_Z)
    B.torus(
        "BEANIE_CUFF",
        (0, 0, CUFF_Z),
        None,
        brx + 0.010,
        bry + 0.010,
        CUFF_RR,
        CUFF_RV,
        M_BEANIE,
        nu=144,
        nv=10,
        ribs=36,
        amp=0.0028,
    )
    cuff_rx = brx + 0.010 + CUFF_RR
    cuff_ry = bry + 0.010 + CUFF_RR

    pom_c = Vector((0, 0, 0.803))

    def pom_post(co):
        d = co - pom_c
        if d.length < 1e-6:
            return co
        return co + d.normalized() * 0.0025 * noise.noise(co * 55.0)

    B.ellipsoid("POM", pom_c, (0.069, 0.069, 0.065), M_ACCENT, seg=24, rings=16, post=pom_post)

    # ---- "F" badge on the front-left of the cuff ----------------------------------------
    th = radians(19)
    bp = Vector((cuff_rx * sin(th), -cuff_ry * cos(th), CUFF_Z))
    bn = Vector((bp.x / cuff_rx**2, bp.y / cuff_ry**2, 0.0)).normalized()
    btx = Vector((0, 0, 1)).cross(bn).normalized()
    bty = bn.cross(btx).normalized()
    brot = mat_cols(btx, bty, bn)
    bc = bp + bn * 0.005
    B.disc("BADGE", bc, brot, 0.037, 0.012, M_ACCENT)
    for cx, cy, sx_, sy_ in (
        (-0.0075, 0.0, 0.0050, 0.0280),
        (0.0020, 0.0115, 0.0150, 0.0050),
        (0.0005, 0.0010, 0.0110, 0.0045),
    ):
        B.box(
            "BADGE_F",
            bc + brot @ Vector((cx * 1.38, cy * 1.38, 0.007)),
            (sx_ * 1.55, sy_ * 1.45, 0.004),
            M_BADGE,
            rot=brot,
        )

    # ---- face -------------------------------------------------------------------------------
    for side, sx in (("L", 1), ("R", -1)):
        ex = EYE_X * sx
        p, n, tx, tup = body_frame(ex, EYE_Z)
        rd = 0.018
        ec = p - n * 0.0075
        erot = mat_cols(tx, -n, tup)
        B.ellipsoid("EYE_" + side, ec, (0.045, rd, 0.060), M_EYE, rot=erot, seg=24, rings=16)
        cverts = []
        for lx, lz, rcx, rcz in ((-0.012, 0.021, 0.0125, 0.0125), (0.012, -0.015, 0.0052, 0.0052)):
            depth = rd * sqrt(max(1 - (lx / 0.045) ** 2 - (lz / 0.060) ** 2, 0.0))
            cc = ec + tx * lx + tup * lz + n * (depth - 0.0012)
            cverts += B.ellipsoid(
                "CATCH_" + side, cc, (rcx, 0.0035, rcz), M_CATCH, rot=erot, seg=12, rings=8
            )
        info["eyes"][side] = {"center": ec.copy(), "up": tup.copy()}
        info["catch"][side] = {"center": ec.copy()}

        pts, nrefs = face_path(brow_xz(ex, BROW_Z), 0.003)
        B.sweep("BROW_" + side, pts, nrefs, taper(0.0051), taper(0.0051), M_LINE, nv=6)

        B.surface_patch(
            "BLUSH_" + side,
            BLUSH_X * sx,
            BLUSH_Z,
            0.040,
            0.022,
            0.0045,
            M_BLUSH,
            na=24,
            nr=4,
            rim=0.001,
        )

    pts, nrefs = face_path(mouth_xz(), 0.0032)
    B.sweep("MOUTH", pts, nrefs, taper(0.0062), taper(0.0062), M_LINE, nv=6)

    # ---- backpack -------------------------------------------------------------------------
    B.rounded_box("BAG", BAG_C, BAG_S, BAG_R, M_CANVAS, cuts=4)
    back_y = BAG_C.y + BAG_S.y / 2
    B.rounded_box(
        "POCKET", (0, back_y + 0.010, 0.195), (0.260, 0.050, 0.170), 0.022, M_CANVAS, cuts=4
    )
    B.rounded_box("CLASP", (0, back_y + 0.037, 0.248), (0.036, 0.012, 0.030), 0.004, M_GOLD, cuts=2)
    # carry handle
    hp, hn = [], []
    for i in range(14):
        t = pi - pi * i / 13
        hp.append(Vector((0.052 * cos(t), BAG_C.y, 0.428 + 0.050 * sin(t))))
        hn.append(Vector((0, 1, 0)))
    B.sweep("HANDLE", hp, hn, lambda u: 0.0095, lambda u: 0.0075, M_CANVAS, nv=6, cap=True)
    # zipper along the arch of the main seam
    zc_z, zr_x, zr_z = 0.300, 0.135, 0.110
    arch = []
    for i in range(22):
        t = radians(7) + (pi - 2 * radians(7)) * i / 21
        x, z = -zr_x * cos(t), zc_z + zr_z * sin(t)
        arch.append((x, z, atan2(zr_z * cos(t), zr_x * sin(t))))
    rp = [Vector((x, bag_back_y(x, z) + 0.002, z)) for x, z, _ in arch]
    B.sweep(
        "ZIP_RAIL",
        rp,
        [Vector((0, 1, 0))] * len(rp),
        lambda u: 0.0038,
        lambda u: 0.0028,
        M_GOLD,
        nv=4,
        cap=True,
    )
    for k, (x, z, al) in enumerate(arch):
        rotY = Matrix.Rotation(-al, 3, "Y")
        side_off = 0.002 * (1 if k % 2 == 0 else -1)
        c = Vector((x, bag_back_y(x, z) + 0.004, z)) + rotY @ Vector((0, 0, side_off))
        B.box("ZIP_TEETH", c, (0.004, 0.004, 0.009), M_GOLD, rot=rotY)
    x0, z0, al0 = arch[1]
    B.rounded_box(
        "ZIP_PULL",
        (x0, bag_back_y(x0, z0) + 0.008, z0 - 0.012),
        (0.012, 0.008, 0.032),
        0.0035,
        M_GOLD,
        rot=Matrix.Rotation(-al0, 3, "Y"),
        cuts=2,
    )

    # ---- straps + buckles -----------------------------------------------------------------
    route = [
        (radians(150), 0.395),
        (radians(128), 0.448),
        (radians(102), 0.465),
        (radians(80), 0.445),
        (radians(63), 0.400),
        (radians(59), 0.310),
        (radians(60), 0.215),
        (radians(61), 0.160),
    ]
    for side, sx in (("L", 1), ("R", -1)):
        samples = catmull(route, 30)
        pts, nrefs = [], []
        for th_, z_ in samples:
            p_, n_ = body_point_angle(th_, z_, 0.0068)
            pts.append(Vector((p_.x * sx, p_.y, p_.z)))
            nrefs.append(Vector((n_.x * sx, n_.y, n_.z)))
        B.sweep(
            "STRAP_" + side,
            pts,
            nrefs,
            lambda u: 0.031,
            lambda u: 0.0066,
            M_CANVAS,
            nv=8,
            expo=4.0,
            cap=True,
        )
        # buckle at the lower strap end
        p_, n_ = body_point_angle(route[-1][0], route[-1][1], 0.0)
        p_ = Vector((p_.x * sx, p_.y, p_.z))
        n_ = Vector((n_.x * sx, n_.y, n_.z))
        tx_ = Vector((0, 0, 1)).cross(n_).normalized()
        ty_ = n_.cross(tx_).normalized()
        brot2 = mat_cols(tx_, ty_, n_)
        B.rounded_box(
            "BUCKLE_" + side,
            p_ + n_ * 0.0125,
            (0.068, 0.046, 0.011),
            0.0051,
            M_GOLD,
            rot=brot2,
            cuts=3,
        )
        B.rounded_box(
            "BUCKLE_BAR_" + side,
            p_ + n_ * 0.0165,
            (0.060, 0.014, 0.007),
            0.0030,
            M_CANVAS,
            rot=brot2,
            cuts=2,
        )

    keep = {B.pid(n) for n in ("FOOT_L", "FOOT_R", "CUFF_LEG_L", "CUFF_LEG_R", "LEG_L", "LEG_R")}
    for v in B.bm.verts:
        if v[B.layer] not in keep:
            v.co.z += LEG_LIFT

    # ---- normalise height / feet on Z=0 ---------------------------------------------------
    bm = B.bm
    zs = [v.co.z for v in bm.verts]
    zmin, zmax = min(zs), max(zs)
    k = CHAR_HEIGHT / (zmax - zmin)
    for v in bm.verts:
        v.co = Vector((v.co.x * k, v.co.y * k, (v.co.z - zmin) * k))
    BUILD["scale"] = k
    BUILD["shift"] = zmin

    # ---- to mesh object -------------------------------------------------------------------
    bm.verts.index_update()
    mesh = bpy.data.meshes.new("Fird_Avatar_Mesh")
    bm.to_mesh(mesh)
    for m in materials:
        mesh.materials.append(m)
    index_of = {}
    for v in bm.verts:
        index_of.setdefault(B.part_names[v[B.layer]], []).append((v[B.seq_layer], v.index))
    index_of = {n: [i for _, i in sorted(lst)] for n, lst in index_of.items()}
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new("Fird_Avatar", mesh)
    bpy.context.scene.collection.objects.link(obj)

    BUILD["part_names"] = B.part_names
    BUILD["part_index"] = index_of
    BUILD["info"] = info
    return obj


# ----------------------------------------------------------------------------------------------
# 3) RIG + SHAPE KEYS
# ----------------------------------------------------------------------------------------------
def _bone_table():
    k = BUILD["scale"]
    sh = BUILD["shift"]

    def T(x, y, z, lift=True):  # design coords -> final coords
        return Vector((x * k, y * k, (z + (LEG_LIFT if lift else 0.0) - sh) * k))

    rows = [
        ("Root", T(0, 0, 0.0, False), T(0, 0, 0.10, False), None, False),
        ("Spine_Base", T(0, 0, 0.10, False), T(0, 0, 0.26), "Root", False),
        ("Spine_Mid", T(0, 0, 0.26), T(0, 0, 0.50), "Spine_Base", True),
        ("Head", T(0, 0, 0.50), T(0, 0, 0.73), "Spine_Mid", True),
        ("Beanie_Pom", T(0, 0, 0.73), T(0, 0, 0.855), "Head", True),
        ("Backpack", T(0, 0.22, 0.27), T(0, 0.40, 0.27), "Spine_Mid", False),
    ]
    for side, sx in (("L", 1), ("R", -1)):
        rows += [
            (
                "Shoulder." + side,
                T(0.10 * sx, 0, 0.385),
                T(0.255 * sx, 0, 0.372),
                "Spine_Mid",
                False,
            ),
            (
                "Arm." + side,
                T(0.255 * sx, 0, 0.372),
                T(0.294 * sx, -0.025, 0.286),
                "Shoulder." + side,
                True,
            ),
            (
                "Elbow." + side,
                T(0.294 * sx, -0.025, 0.286),
                T(0.325 * sx, -0.045, 0.224),
                "Arm." + side,
                True,
            ),
            (
                "Wrist." + side,
                T(0.325 * sx, -0.045, 0.224),
                T(0.345 * sx, -0.058, 0.184),
                "Elbow." + side,
                True,
            ),
            (
                "Leg." + side,
                T(0.115 * sx, 0, 0.21, False),
                T(0.115 * sx, -0.010, 0.092, False),
                "Root",
                False,
            ),
            (
                "Foot." + side,
                T(0.115 * sx, -0.010, 0.092, False),
                T(0.115 * sx, -0.115, 0.018, False),
                "Leg." + side,
                True,
            ),
        ]
    return rows


def _create_armature():
    arm_data = bpy.data.armatures.new("Fird_Rig_Data")
    arm_obj = bpy.data.objects.new("Fird_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_data.display_type = "OCTAHEDRAL"
    arm_obj.show_in_front = True
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    for name, head, tail, parent, connect in _bone_table():
        b = eb.new(name)
        b.head, b.tail = head, tail
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
    bpy.ops.object.mode_set(mode="OBJECT")
    arm_obj.select_set(False)
    return arm_obj


def _spine_blend(z):
    if z <= 0.22:
        return {"Spine_Base": 1.0}
    if z <= 0.40:
        t = smoothstep(0.22, 0.40, z)
        return {"Spine_Base": 1 - t, "Spine_Mid": t}
    if z <= 0.56:
        t = smoothstep(0.40, 0.56, z)
        return {"Spine_Mid": 1 - t, "Head": t}
    return {"Head": 1.0}


def _weights_for(part, co):
    """co is in final character space. Returns {bone: weight} (unnormalised)."""
    k, sh = BUILD["scale"], BUILD["shift"]
    z = co.z / k + sh  # back to design space for the thresholds
    y = co.y / k
    side = part[-1] if part.endswith(("_L", "_R")) else None
    base = part[:-2] if side else part
    sx = 1 if side == "L" else -1
    if base not in ("LEG", "FOOT", "CUFF_LEG"):
        z -= LEG_LIFT  # upper body was raised by LEG_LIFT

    if base in ("BODY", "BELLY", "BLUSH", "MOUTH", "EYE", "BROW", "CATCH"):
        w = dict(_spine_blend(z))
        ax = abs(co.x / k)
        zone = smoothstep(0.17, 0.27, ax) * (1 - smoothstep(0.06, 0.16, abs(z - 0.37)))
        if zone > 0:
            sb = "Shoulder." + ("L" if co.x >= 0 else "R")
            w = {b: v * (1 - 0.45 * zone) for b, v in w.items()}
            w[sb] = 0.45 * zone
        mix = smoothstep(0.19, 0.35, z) * smoothstep(0.04, 0.145, -y)
        w = {b: v * (1 - mix) for b, v in w.items()}
        w["Head"] = w.get("Head", 0) + mix
        return w
    if base in ("BELLY", "BUCKLE", "BUCKLE_BAR"):
        return _spine_blend(z)
    if base == "ARM":
        p0 = mirror(ARM_P0, sx)
        p1 = mirror(ARM_P1, sx)
        t = ((Vector((co.x / k, y, z)) - p0).dot((p1 - p0).normalized())) / (p1 - p0).length
        ws = 0.5 * (1 - smoothstep(0, 0.26, t))
        e = smoothstep(0.22, 0.56, t)
        return {
            "Shoulder." + side: ws,
            "Arm." + side: (1 - ws) * (1 - e),
            "Elbow." + side: (1 - ws) * e,
        }
    if base == "CUFF_ARM":
        return {"Elbow." + side: 1}
    if base == "GLOVE":
        return {"Wrist." + side: 1}
    if base == "LEG":
        t = smoothstep(0.17, 0.25, z)
        return {"Leg." + side: 1 - 0.6 * t, "Spine_Base": 0.6 * t}
    if base == "CUFF_LEG":
        return {"Leg." + side: 0.5, "Foot." + side: 0.5}
    if base == "FOOT":
        return {"Foot." + side: 1.0}
    if base == "POM":
        t = smoothstep(0.755, 0.835, z)
        return {"Beanie_Pom": t, "Head": 1 - t}
    if base in ("BAG", "POCKET", "CLASP", "HANDLE", "ZIP_RAIL", "ZIP_TEETH", "ZIP_PULL"):
        return {"Backpack": 1.0}
    if base == "STRAP":
        t = smoothstep(0.12, 0.24, y)
        w = {b: v * (1 - t) for b, v in _spine_blend(z).items()}
        w["Backpack"] = t
        return w
    # beanie dome/cuff, badge, eyes, catchlights, brows, mouth, blush -> Head
    return {"Head": 1.0}


def _clean(w, max_inf=4, cutoff=0.01):
    items = sorted(((b, v) for b, v in w.items() if v > cutoff), key=lambda kv: -kv[1])[:max_inf]
    tot = sum(v for _, v in items)
    if tot <= 0:
        return {"Spine_Base": 1.0}
    return {b: v / tot for b, v in items}


def _apply_weights(avatar, arm_obj):
    mesh = avatar.data
    names = BUILD["part_names"]
    attr = mesh.attributes["fird_part"].data
    groups = {b.name: avatar.vertex_groups.new(name=b.name) for b in arm_obj.data.bones}
    bad = 0
    for v in mesh.vertices:
        part = names[attr[v.index].value]
        w = _clean(_weights_for(part, v.co))
        if not w:
            bad += 1
        for bone, val in w.items():
            groups[bone].add([v.index], val, "REPLACE")
    BUILD["unweighted"] = bad
    avatar.parent = arm_obj
    avatar.matrix_parent_inverse = arm_obj.matrix_world.inverted()
    mod = avatar.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj


def _create_shape_keys(avatar):
    mesh = avatar.data
    idx = BUILD["part_index"]
    info = BUILD["info"]
    k, sh = BUILD["scale"], BUILD["shift"]

    def D(v):  # design-space vector -> final space
        return Vector((v.x * k, v.y * k, (v.z + LEG_LIFT - sh) * k))

    avatar.shape_key_add(name="Basis", from_mix=False)
    base_co = [v.co.copy() for v in mesh.vertices]

    def new_key(name):
        key = avatar.shape_key_add(name=name, from_mix=False)
        key.value = 0.0
        return key

    def sweep_new(key, part, xz, lift, hw, ht, nv=6):
        pts, nrefs = face_path(xz, lift)
        rings = sweep_coords(pts, nrefs, hw, ht, nv)
        flat = [c for ring in rings for c in ring]
        for i, c in zip(idx[part], flat):
            key.data[i].co = D(c)

    def eye_info(side):
        e = info["eyes"][side]
        return D(e["center"]), (e["up"]), e["center"]

    for label, dx, dz in [
        ("Look_L", -0.019, 0),
        ("Look_R", 0.019, 0),
        ("Look_Up", 0, 0.012),
        ("Heavy_Lids", 0, 0),
    ]:
        key = new_key(label)
        for side in ("L", "R"):
            center, up, _e = eye_info(side)
            tangent = body_frame(EYE_X * (1 if side == "L" else -1), EYE_Z)[2]
            for i in idx["EYE_" + side] + idx["CATCH_" + side]:
                delta = base_co[i] - center
                offset = (dx * tangent + dz * up + Vector((0, -0.003, 0))) * k
                if label == "Heavy_Lids":
                    offset = -up * (delta.dot(up) * 0.42 + 0.005 * k) + Vector((0, -0.002, 0))
                key.data[i].co = base_co[i] + offset
    for label in ("Sad", "Question"):
        key = new_key(label)
        sad = label == "Sad"
        mouth = mouth_xz(0.041, -0.023 if sad else -0.003, MOUTH_Z + 0.011)
        if not sad:
            mouth = [(x, z + 0.22 * x) for x, z in mouth]
        sweep_new(key, "MOUTH", mouth, 0.004, taper(0.007), taper(0.007))
        for side, sign in [("L", 1), ("R", -1)]:
            x = sign * EYE_X
            brow = [
                (u, z + (-0.38 * sign * (u - x) if sad else sign * 0.013 + 0.18 * (u - x)))
                for u, z in brow_xz(x, BROW_Z - 0.002, arch=0.006)
            ]
            sweep_new(key, "BROW_" + side, brow, 0.004, taper(0.0055), taper(0.0055))
    # ---- Blink ---------------------------------------------------------------------------
    key = new_key("Blink")
    for side in ("L", "R"):
        c_final, up, _ = eye_info(side)
        for i in idx["EYE_" + side]:
            d = base_co[i] - c_final
            key.data[i].co = base_co[i] - up * (
                d.dot(up) * 0.89 + 0.009 - 0.015 * (d.x / 0.04) ** 2
            )
        for i in idx["CATCH_" + side]:
            key.data[i].co = c_final
        sx = 1 if side == "L" else -1
        sweep_new(
            key,
            "BROW_" + side,
            brow_xz(EYE_X * sx, BROW_Z - 0.006),
            0.003,
            taper(0.0051),
            taper(0.0051),
        )

    # ---- Happy_Smile -----------------------------------------------------------------------
    key = new_key("Happy_Smile")
    sweep_new(
        key,
        "MOUTH",
        mouth_xz(w=0.054, k=0.034, zc=MOUTH_Z + 0.002),
        0.0032,
        taper(0.0050),
        taper(0.0050),
    )
    for side in ("L", "R"):
        sx = 1 if side == "L" else -1
        for i in idx["BLUSH_" + side]:
            c = base_co[i]
            key.data[i].co = Vector((c.x + sx * 0.0005 * k, c.y - 0.001 * k, c.z + 0.002 * k))
        sweep_new(
            key,
            "BROW_" + side,
            brow_xz(EYE_X * sx, BROW_Z + 0.005),
            0.003,
            taper(0.0051),
            taper(0.0051),
        )
        c_final, up, _ = eye_info(side)
        for i in idx["EYE_" + side]:  # slight happy squint
            d = base_co[i] - c_final
            key.data[i].co = base_co[i] - up * (d.dot(up) * 0.18)
        for i in idx["CATCH_" + side]:
            d = base_co[i] - c_final
            key.data[i].co = base_co[i] - up * (d.dot(up) * 0.18)

    # ---- Surprised_O -----------------------------------------------------------------------
    key = new_key("Surprised_O")
    sweep_new(key, "MOUTH", mouth_o_xz(), 0.0032, lambda u: 0.0052, lambda u: 0.0052)
    for side in ("L", "R"):
        sx = 1 if side == "L" else -1
        sweep_new(
            key,
            "BROW_" + side,
            brow_xz(EYE_X * sx, BROW_Z + 0.014, arch=0.016),
            0.003,
            taper(0.0051),
            taper(0.0051),
        )
        c_final, up, _ = eye_info(side)
        for i in idx["EYE_" + side] + idx["CATCH_" + side]:  # eyes a touch bigger
            key.data[i].co = c_final + (base_co[i] - c_final) * 1.08

    mesh.update()


def setup_rig_and_shapekeys(avatar):
    arm_obj = _create_armature()
    _apply_weights(avatar, arm_obj)
    _create_shape_keys(avatar)
    head = arm_obj.pose.bones["Head"]
    for prop in FACE_PROPS:
        head[prop] = 0.0
    for key_name, prop_name in FACE_KEY_BINDINGS.items():
        key_block = avatar.data.shape_keys.key_blocks[key_name]
        _add_driver(key_block, "value", arm_obj, f'pose.bones["Head"]["{prop_name}"]')
    return arm_obj


# ----------------------------------------------------------------------------------------------
# 4) SCENE
# ----------------------------------------------------------------------------------------------
def clear_scene():
    with suppress(AttributeError, TypeError, ValueError):
        if bpy.context.object and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (
        bpy.data.meshes,
        bpy.data.armatures,
        bpy.data.materials,
        bpy.data.lights,
        bpy.data.cameras,
    ):
        for blk in list(coll):
            if blk.users == 0:
                coll.remove(blk)
    for action in list(bpy.data.actions):
        if action.name[:2].isdigit() and action.name[2:3] == "_":
            bpy.data.actions.remove(action)


def _aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def setup_scene(avatar):
    scene = bpy.context.scene

    # render engine: Eevee under whichever name this Blender version uses
    engines = [
        e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    ]
    for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        if cand in engines:
            scene.render.engine = cand
            break
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1080
    with suppress(AttributeError, TypeError, ValueError):
        scene.eevee.taa_render_samples = 64
    scene.view_settings.view_transform = "Standard"

    # world
    world = bpy.data.worlds.new("Fird_World")
    with suppress(AttributeError, TypeError, ValueError):
        world.use_nodes = True
    scene.world = world
    bg = world.node_tree.nodes.get("Background") if world.node_tree else None
    if bg:
        bg.inputs["Color"].default_value = (0.76, 0.86, 1.0, 1.0)
        bg.inputs["Strength"].default_value = 0.30

    # soft floor for contact shadow
    floor_mesh = bpy.data.meshes.new("Fird_Floor_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=4.0)
    bm.to_mesh(floor_mesh)
    bm.free()
    floor = bpy.data.objects.new("Fird_Floor", floor_mesh)
    scene.collection.objects.link(floor)
    fm = bpy.data.materials.new("Fird_FloorMat")
    with suppress(AttributeError, TypeError, ValueError):
        fm.use_nodes = True
    fb = fm.node_tree.nodes.get("Principled BSDF")
    if fb:
        _set(fb, "Base Color", hex_to_rgba("#DAD5C8"))
        _set(fb, "Roughness", 0.9)
    floor_mesh.materials.append(fm)

    # 3-point lights (area lights = soft shadows)
    target = Vector((0.0, 0.0, 0.40))
    for name, loc, energy, size, color in (
        ("Fird_Key", (1.1, -1.6, 1.3), 32.0, 1.55, (1.0, 0.97, 0.92)),
        ("Fird_Fill", (-1.6, -1.2, 0.7), 11.0, 1.8, (0.90, 0.95, 1.0)),
        ("Fird_Rim", (-0.4, 1.6, 1.2), 47.0, 1.0, (1.0, 1.0, 1.0)),
    ):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        scene.collection.objects.link(lo)
        _aim(lo, target)

    # camera: front 3/4 view
    cam_data = bpy.data.cameras.new("Fird_Cam")
    cam_data.lens = 85
    cam = bpy.data.objects.new("Fird_Cam", cam_data)
    az, el, dist = radians(35), radians(8), 2.7
    cam.location = target + Vector((sin(az) * cos(el), -cos(az) * cos(el), sin(el))) * dist
    scene.collection.objects.link(cam)
    _aim(cam, target)
    scene.camera = cam

    bpy.context.view_layer.objects.active = avatar


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    head = arm.pose.bones.get("Head")
    if head is not None:
        for prop in FACE_PROPS:
            head[prop] = 0.0


def _add_driver(owner, prop, arm, path, index=-1, expr=None):
    fc = owner.driver_add(prop, index) if index >= 0 else owner.driver_add(prop)
    drv = fc.driver
    var = drv.variables.new()
    var.name = "v"
    var.type = "SINGLE_PROP"
    target = var.targets[0]
    target.id_type = "OBJECT"
    target.id = arm
    target.data_path = path
    if expr:
        drv.type = "SCRIPTED"
        drv.expression = expr
    else:
        drv.type = "SUM"
    while len(fc.modifiers) > 0:
        fc.modifiers.remove(fc.modifiers[0])
    return fc


# ---------------------------------------------------------------------------
# 5. animation library
# ---------------------------------------------------------------------------
def _fcurves(act):
    out = []
    try:
        out = list(act.fcurves)
    except AttributeError:
        out = []
    if out:
        return out
    with suppress(AttributeError, TypeError, ValueError):
        for layer in act.layers:
            for strip in layer.strips:
                for slot in act.slots:
                    cb = strip.channelbag(slot)
                    if cb is not None:
                        out.extend(cb.fcurves)
    return out


def _make_action(arm, binfo, name, length, loop, tracks, props=None):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    ad = arm.animation_data_create()
    ad.action = act
    reset_pose(arm)
    for bone, keys in tracks.items():
        pb = arm.pose.bones[bone]
        B = binfo[bone]
        Bi = B.inverted()
        w = [[abs(B[j][i]) for j in range(3)] for i in range(3)]
        prev = None
        for fr, loc, rot, scl in keys:
            pb.location = Bi @ Vector(loc)
            R = Euler(
                (math.radians(rot[0]), math.radians(rot[1]), math.radians(rot[2])), "XYZ"
            ).to_matrix()
            M = Bi @ R @ B
            e = M.to_euler("XYZ", prev) if prev is not None else M.to_euler("XYZ")
            pb.rotation_euler = e
            prev = e
            pb.scale = Vector(
                [sum(w[i][j] * scl[j] for j in range(3)) / sum(w[i]) for i in range(3)]
            )
            pb.keyframe_insert(data_path="location", frame=fr, group=bone)
            pb.keyframe_insert(data_path="rotation_euler", frame=fr, group=bone)
            pb.keyframe_insert(data_path="scale", frame=fr, group=bone)
    hp = arm.pose.bones["Head"]
    for pname, keys in dict(
        props or {}, pointer=[(1, int(name == "04_Point")), (length + 1, int(name == "04_Point"))]
    ).items():
        for fr, val in keys:
            hp[pname] = float(val)
            hp.keyframe_insert(data_path=f'["{pname}"]', frame=fr, group="Face")
    for fc in _fcurves(act):
        is_prop = fc.data_path.endswith('"]')
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            t = "AUTO_CLAMPED" if is_prop else "AUTO"
            kp.handle_left_type = t
            kp.handle_right_type = t
        if loop:
            fc.modifiers.new(type="CYCLES")
        fc.update()
    act["frame_count"] = int(length)
    act["loop"] = bool(loop)
    with suppress(AttributeError, TypeError, ValueError):
        act.use_frame_range = True
        act.frame_start = 1
        act.frame_end = length + (1 if loop else 0)
    with suppress(AttributeError, TypeError, ValueError):
        act.use_cyclic = bool(loop)
    ad.action = None
    reset_pose(arm)
    return act


def sstep(x, a, b):
    return smoothstep(a, b, x)


def _pulse(f, a, b, c, d):
    return sstep(f, a, b) * (1.0 - sstep(f, c, d))


def K(f, l=(0.0, 0.0, 0.0), r=(0.0, 0.0, 0.0), s=(1.0, 1.0, 1.0)):
    return (f, l, r, s)


def _mir(keys):
    return [(f, (-l[0], l[1], l[2]), (r[0], -r[1], -r[2]), s) for (f, l, r, s) in keys]


def create_acting_animations(arm):
    arm.animation_data_create()
    binfo = {b.name: b.matrix_local.to_3x3() for b in arm.data.bones}
    BL, HL, GL, GR, GU, MO, MH, MF = ["sk_" + n for n in SK_NAMES]
    names = []

    def add(name, length, loop, tracks, props=None):
        props = dict(props or {})
        if name.startswith("01"):
            props[BL] = [(1, 0), (25, 0), (27, 1), (30, 0), (78, 0), (81, 1), (84, 0), (97, 0)]
            props[GR] = [(1, 0), (9, 0), (12, 0.93), (23, 0.83), (26, 0), (97, 0)]
            props[GL] = [(1, 0), (52, 0), (55, 0.8), (72, 0.67), (75, 0), (97, 0)]
        if name.startswith("08"):
            props.pop(MF, None)
            props["ask"] = [(1, 0), (6, 1), (40, 1), (48, 0)]
            props[GL] = [(1, 0), (6, 1), (16, 1), (20, 0), (48, 0)]
            props[GR] = [(1, 0), (21, 0), (24, 1), (37, 0.8), (48, 0)]
        if name.startswith("10"):
            props["ask"] = [(1, 0), (9, 0.52), (32, 0.42), (43, 0), (48, 0)]

        def bend(vals):
            return [K(f, r=(x, y, z)) for f, x, y, z in vals]

        if name.startswith("02"):
            tracks["Arm.R"] = bend(
                [
                    (1, 0, 0, 0),
                    (5, -5, -6, 0),
                    (11, -15, 61, 0),
                    (20, -13, 54, 0),
                    (28, -15, 61, 0),
                    (36, -16, 55, 0),
                    (44, -5, 7, 0),
                    (48, 0, 0, 0),
                ]
            )
            tracks["Elbow.R"] = bend(
                [
                    (1, 0, 0, 0),
                    (7, -18, 8, 0),
                    (12, -14, 38, 0),
                    (16, -15, 13, 0),
                    (20, -14, 42, 0),
                    (24, -15, 12, 0),
                    (28, -14, 41, 0),
                    (32, -15, 15, 0),
                    (36, -14, 37, 0),
                    (42, -18, 20, 0),
                    (48, 0, 0, 0),
                ]
            )
            tracks["Wrist.R"] = bend(
                [(1, 0, 0, 0), (9, 0, -13, 0)]
                + [
                    (f, -7, y, 7)
                    for f, y in [
                        (13, 22),
                        (17, -24),
                        (21, 24),
                        (25, -22),
                        (29, 22),
                        (33, -21),
                        (37, 19),
                        (43, -8),
                    ]
                ]
                + [(48, 0, 0, 0)]
            )
        elif name.startswith("06"):
            tracks["Elbow.R"] = bend(
                [(f, x, 8, 25) for f, x in [(1, -42), (19, -48), (37, -42), (55, -47), (73, -42)]]
            )
            tracks["Wrist.R"] = bend([(1, -18, 0, 10), (37, -8, 0, 6), (73, -18, 0, 10)])
        elif name.startswith("04"):
            tracks["Elbow.R"] = bend([(1, -12, 20, 0), (25, -16, 23, 0), (49, -12, 20, 0)])
            tracks["Wrist.R"] = bend(
                [(1, 0, 0, 0), (13, 2, 5, 0), (25, 0, 0, 0), (37, 0, -4, 0), (49, 0, 0, 0)]
            )
        else:
            for side, sign in [("L", -1), ("R", 1)]:
                if name.startswith("07"):
                    vals = [
                        (1, 0),
                        (6, 18),
                        (13, 4),
                        (19, 25),
                        (29, 3),
                        (36, 24),
                        (47, 6),
                        (54, 15),
                        (60, 0),
                    ]
                else:
                    vals = [(1, 0), (length // 2, 9), (length + 1 if loop else length, 0)]
                tracks["Elbow." + side] = bend([(f, -v, sign * v * 0.24, 0) for f, v in vals])
                tracks["Wrist." + side] = bend([(f, 0, -sign * v * 0.56, 0) for f, v in vals])
        _make_action(arm, binfo, name, length, loop, tracks, props)
        names.append(name)

    sin, cos, pi = math.sin, math.cos, math.pi

    # 01 Idle (96f loop)
    T = {b: [] for b in ("Spine_Base", "Head", "Beanie_Pom", "Arm.L", "Arm.R", "Backpack")}
    for f in range(1, 98, 4):
        ph = 2 * pi * (f - 1) / 48.0
        sl = 2 * pi * (f - 1) / 96.0
        b = 0.5 - 0.5 * cos(ph)
        tug = _pulse(f, 55, 62, 68, 77)
        T["Spine_Base"].append(K(f, s=(1 - 0.012 * b, 1 - 0.012 * b, 1 + 0.03 * b)))
        T["Head"].append(K(f, r=(1.5 * sin(ph - 0.6), 2.0 * sin(sl), 3.0 * sin(sl))))
        T["Beanie_Pom"].append(K(f, r=(3 * sin(ph - 1.0), -6 * sin(sl + 0.5), 0)))
        T["Arm.L"].append(K(f, r=(-14 * tug, -(3 + 1.5 * b) - 38 * tug, 0)))
        T["Arm.R"].append(K(f, r=(0, 3 + 1.5 * b, 0)))
        T["Backpack"].append(K(f, r=(1.5 * sin(ph - 0.8), 0, 0)))
    add(
        "01_Idle",
        96,
        True,
        T,
        {
            BL: [(1, 0), (33, 0), (35, 1), (37, 0), (39, 1), (41, 0), (97, 0)],
            GL: [(1, 0), (46, 0), (52, 1), (60, 1), (66, 0), (97, 0)],
            GR: [(1, 0), (72, 0), (78, 1), (86, 1), (92, 0), (97, 0)],
        },
    )

    # 02 Greeting wave (48f)
    waveR = [
        K(1),
        K(8, r=(0, 65, 0)),
        K(11, r=(-12, 111, 0)),
        K(15, r=(-12, 78, 0)),
        K(19, r=(-12, 113, 0)),
        K(23, r=(-12, 78, 0)),
        K(27, r=(-12, 113, 0)),
        K(31, r=(-12, 78, 0)),
        K(35, r=(-12, 110, 0)),
        K(40, r=(0, 55, 0)),
        K(44, r=(0, 15, 0)),
        K(48),
    ]
    add(
        "02_Greeting_Wave",
        48,
        False,
        {
            "Root": [K(1), K(10, l=(0, 0, 0)), K(24), K(48)],
            "Spine_Mid": [K(1), K(10, r=(0, -5, 0)), K(40, r=(0, -5, 0)), K(48)],
            "Head": [K(1), K(10, r=(-5, -8, 0)), K(40, r=(-5, -8, 0)), K(48)],
            "Shoulder.R": [K(1), K(11, r=(0, 12, 0)), K(37, r=(0, 12, 0)), K(48)],
            "Arm.R": waveR,
            "Arm.L": [K(1), K(10, r=(0, -6, 0)), K(40, r=(0, -6, 0)), K(48)],
            "Beanie_Pom": [
                K(1),
                K(12, r=(0, 10, 0)),
                K(20, r=(0, -8, 0)),
                K(28, r=(0, 10, 0)),
                K(36, r=(0, -6, 0)),
                K(44, r=(0, 3, 0)),
                K(48),
            ],
        },
        {MH: [(1, 0), (7, 1), (40, 1), (48, 0)], BL: [(26, 0), (28, 1), (30, 0)]},
    )

    # 03 Walk loop (24f)
    names_w = (
        "Root",
        "Spine_Mid",
        "Head",
        "Leg.L",
        "Leg.R",
        "Foot.L",
        "Foot.R",
        "Arm.L",
        "Arm.R",
        "Backpack",
        "Beanie_Pom",
    )
    W = {n: [] for n in names_w}
    for f in range(1, 26, 3):
        ph = 2 * pi * (f - 1) / 24.0
        swL = max(0.0, -sin(ph))
        swR = max(0.0, sin(ph))
        W["Root"].append(K(f, l=(0.02 * sin(ph), 0, 0.018 * sin(ph) ** 2), r=(0, 5 * sin(ph), 0)))
        W["Spine_Mid"].append(K(f, r=(0, 0, 5 * cos(ph))))
        W["Head"].append(K(f, r=(0, -3 * sin(ph), -4 * cos(ph))))
        W["Leg.L"].append(K(f, l=(0, 0, 0.025 * swL), r=(-28 * cos(ph), 0, 0)))
        W["Leg.R"].append(K(f, l=(0, 0, 0.025 * swR), r=(28 * cos(ph), 0, 0)))
        W["Foot.L"].append(K(f, r=(14 * sin(ph), 0, 0)))
        W["Foot.R"].append(K(f, r=(-14 * sin(ph), 0, 0)))
        W["Arm.L"].append(K(f, r=(24 * cos(ph), -(6 + 4 * sin(2 * ph)), 0)))
        W["Arm.R"].append(K(f, r=(-24 * cos(ph), 6 + 4 * sin(2 * ph), 0)))
        W["Backpack"].append(
            K(f, l=(0, 0, 0.010 * sin(ph - 0.6) ** 2), r=(3 * sin(2 * ph - 0.8), 0, 0))
        )
        W["Beanie_Pom"].append(K(f, r=(8 * sin(2 * ph - 1.0), -8 * sin(ph - 0.5), 0)))
    add("03_Walk_Loop", 24, True, W)

    # 04 Point (48f holdable loop)
    def hold(base, amp):
        alt = (base[0] + amp, base[1], base[2])
        return [K(1, r=base), K(13, r=alt), K(25, r=base), K(37, r=alt), K(49, r=base)]

    add(
        "04_Point",
        48,
        True,
        {
            "Spine_Base": hold((6, -3, 0), 1.5),
            "Spine_Mid": hold((4, 0, -10), 0),
            "Head": hold((2, -4, -14), 1.0),
            "Arm.R": hold((-19, 48, -8), 3.0),
            "Arm.L": [K(1, r=(8, -8, 0)), K(49, r=(8, -8, 0))],
            "Beanie_Pom": [K(1), K(13, r=(-6, 4, 0)), K(25), K(37, r=(-6, 4, 0)), K(49)],
        },
        {GR: [(1, 0.85), (49, 0.85)], BL: [(1, 0), (28, 0), (30, 1), (32, 0), (49, 0)]},
    )

    # 05 Reach (60f): anticipation -> jump -> stretch -> landing
    reachL = [
        K(1),
        K(12, r=(40, -8, 0)),
        K(20, r=(-60, -70, 0)),
        K(28, r=(-20, -140, 0)),
        K(36, r=(-8, -170, 0)),
        K(44, r=(-8, -150, 0)),
        K(48, r=(30, -40, 0)),
        K(54, r=(5, -8, 0)),
        K(60),
    ]
    footK = [
        K(1),
        K(12),
        K(20, r=(20, 0, 0)),
        K(28, r=(32, 0, 0)),
        K(36, r=(36, 0, 0)),
        K(44, r=(20, 0, 0)),
        K(48, r=(-8, 0, 0)),
        K(54),
        K(60),
    ]
    add(
        "05_Reach",
        60,
        False,
        {
            "Root": [
                K(1),
                K(12, s=(1.12, 1.12, 0.84)),
                K(16, l=(0, 0, 0.02), s=(0.93, 0.93, 1.12)),
                K(20, l=(0, 0, 0.12), s=(0.92, 0.92, 1.14)),
                K(28, l=(0, 0, 0.18), s=(0.9, 0.9, 1.18)),
                K(36, l=(0, 0, 0.21), s=(0.88, 0.88, 1.22)),
                K(44, l=(0, 0, 0.09), s=(0.94, 0.94, 1.1)),
                K(48, s=(1.14, 1.14, 0.8)),
                K(54, l=(0, 0, 0.01), s=(0.98, 0.98, 1.03)),
                K(60),
            ],
            "Spine_Mid": [K(1), K(12, r=(8, 0, 0)), K(36, r=(-8, 0, 0)), K(48, r=(8, 0, 0)), K(60)],
            "Head": [
                K(1),
                K(12, r=(10, 0, 0)),
                K(20, r=(-6, 0, 0)),
                K(36, r=(-20, 0, 0)),
                K(44, r=(-10, 0, 0)),
                K(48, r=(12, 0, 0)),
                K(54, r=(-2, 0, 0)),
                K(60),
            ],
            "Arm.L": reachL,
            "Arm.R": _mir(reachL),
            "Foot.L": footK,
            "Foot.R": footK,
            "Beanie_Pom": [
                K(1),
                K(12, l=(0, 0, -0.01)),
                K(18, l=(0, 0, 0.02), r=(10, 0, 0)),
                K(28, l=(0, 0, 0.03), r=(-12, 0, 0)),
                K(38, r=(8, 0, 0)),
                K(46, r=(-10, 0, 0)),
                K(50, l=(0, 0, -0.015), r=(12, 0, 0)),
                K(56, r=(-4, 0, 0)),
                K(60),
            ],
            "Backpack": [
                K(1),
                K(12, r=(6, 0, 0)),
                K(22, r=(-8, 0, 0)),
                K(36, r=(-4, 0, 0)),
                K(48, r=(10, 0, 0)),
                K(56, r=(-3, 0, 0)),
                K(60),
            ],
        },
        {
            GU: [(1, 0), (18, 0), (26, 1), (44, 1), (50, 0), (60, 0)],
            MH: [(1, 0), (20, 0), (30, 1), (44, 1), (52, 0), (60, 0)],
        },
    )

    # 06 Thinking / analyzing (72f loop)
    add(
        "06_Thinking_Analyzing",
        72,
        True,
        {
            "Head": [
                K(1, r=(-3, 8, 6)),
                K(19, r=(-5, 11, 10)),
                K(37, r=(-3, 8, 6)),
                K(55, r=(-5, 11, 2)),
                K(73, r=(-3, 8, 6)),
            ],
            "Spine_Base": [K(1), K(19, r=(0, 2, 0)), K(37), K(55, r=(0, -2, 0)), K(73)],
            "Arm.R": [
                K(1, r=(-60, 0, 25)),
                K(19, r=(-65, 0, 24)),
                K(37, r=(-60, 0, 25)),
                K(55, r=(-65, 0, 24)),
                K(73, r=(-60, 0, 25)),
            ],
            "Arm.L": [K(1, r=(4, -6, 0)), K(73, r=(4, -6, 0))],
            "Beanie_Pom": [K(1), K(19, r=(0, 10, 0)), K(37), K(55, r=(0, -10, 0)), K(73)],
        },
        {
            GU: [(1, 0.9), (73, 0.9)],
            GL: [(1, 0), (10, 0), (19, 1), (30, 1), (37, 0), (73, 0)],
            GR: [(1, 0), (46, 0), (55, 1), (66, 1), (73, 0)],
            BL: [(1, 0), (43, 0), (45, 1), (47, 0), (73, 0)],
        },
    )

    # 07 Success celebration (60f)
    cheerR = [
        K(1),
        K(5, r=(25, 0, 0)),
        K(11, r=(-10, 107, 0)),
        K(17, r=(-10, 72, 0)),
        K(27, r=(-10, 111, 0)),
        K(34, r=(-8, 84, 0)),
        K(46, r=(-6, 101, 0)),
        K(52, r=(0, 72, 0)),
        K(60),
    ]
    add(
        "07_Success_Celebration",
        60,
        False,
        {
            "Root": [
                K(1),
                K(5, s=(1.08, 1.08, 0.88)),
                K(11, l=(0, 0, 0.12), s=(0.95, 0.95, 1.1)),
                K(17, s=(1.1, 1.1, 0.86)),
                K(20, s=(1.08, 1.08, 0.9)),
                K(27, l=(0, 0, 0.115), s=(0.94, 0.94, 1.12)),
                K(34, s=(1.12, 1.12, 0.84)),
                K(39, s=(1.05, 1.05, 0.93)),
                K(46, l=(0, 0, 0.04), s=(0.98, 0.98, 1.03)),
                K(52, s=(1.04, 1.04, 0.96)),
                K(60),
            ],
            "Spine_Mid": [
                K(1),
                K(11, r=(0, 0, 9)),
                K(17, r=(0, 0, -9)),
                K(27, r=(0, 0, 10)),
                K(34, r=(0, 0, -10)),
                K(40, r=(0, 0, 8)),
                K(46, r=(0, 0, -6)),
                K(52, r=(0, 0, 3)),
                K(60),
            ],
            "Head": [
                K(1),
                K(11, r=(-8, 6, 0)),
                K(17, r=(-4, -6, 0)),
                K(27, r=(-10, 8, 0)),
                K(34, r=(-6, -8, 0)),
                K(46, r=(-8, 4, 0)),
                K(60),
            ],
            "Arm.R": cheerR,
            "Arm.L": _mir(cheerR),
            "Beanie_Pom": [
                K(1),
                K(8, r=(0, 12, 0)),
                K(14, r=(0, -14, 0)),
                K(22, r=(0, 12, 0)),
                K(30, r=(0, -14, 0)),
                K(38, r=(0, 10, 0)),
                K(48, r=(0, -6, 0)),
                K(60),
            ],
        },
        {MH: [(1, 0), (8, 1), (52, 1), (60, 0)]},
    )

    # 08 Error reaction (48f)
    errR = [K(1), K(4, r=(0, 32, 0)), K(10, r=(0, 22, 0)), K(40, r=(0, 18, 0)), K(48)]
    add(
        "08_Error_Reaction",
        48,
        False,
        {
            "Root": [
                K(1),
                K(4, l=(0, 0.05, 0), s=(0.94, 0.94, 1.08)),
                K(9, l=(0, 0.03, 0), s=(1.04, 1.04, 0.97)),
                K(16, l=(0, 0.015, 0)),
                K(30, l=(0, 0.01, 0)),
                K(48),
            ],
            "Spine_Base": [
                K(1),
                K(4, r=(-5, 0, 0)),
                K(10, r=(-8, 0, 0)),
                K(30, r=(-5, 0, 0)),
                K(48),
            ],
            "Head": [
                K(1),
                K(4, r=(-6, 0, 0)),
                K(12, r=(2, 0, 18)),
                K(17, r=(2, 0, -18)),
                K(22, r=(2, 0, 14)),
                K(27, r=(2, 0, -14)),
                K(32, r=(2, 0, 8)),
                K(37, r=(4, 0, -5)),
                K(42, r=(8, 0, 0)),
                K(48),
            ],
            "Arm.R": errR,
            "Arm.L": _mir(errR),
            "Beanie_Pom": [
                K(1),
                K(5, r=(20, 0, 0)),
                K(10, r=(-10, 0, 0)),
                K(16, r=(8, 0, 0)),
                K(24, r=(-4, 0, 0)),
                K(48),
            ],
        },
        {MF: [(1, 0), (6, 1), (40, 1), (48, 0)]},
    )

    # 09 Sleep (96f) + bubble
    sleepR = [K(1), K(30, r=(8, 10, 0)), K(96, r=(8, 10, 0))]
    add(
        "09_Sleep",
        96,
        False,
        {
            "Spine_Base": [
                K(1),
                K(12, s=(0.985, 0.985, 1.04)),
                K(24, s=(1, 1, 0.99)),
                K(48, s=(0.985, 0.985, 1.03)),
                K(72, s=(1, 1, 0.99)),
                K(96, s=(0.985, 0.985, 1.03)),
            ],
            "Head": [
                K(1),
                K(12, r=(-4, 0, 0)),
                K(26, r=(4, 8, 3)),
                K(48, r=(2, 7, 3)),
                K(72, r=(5, 9, 3)),
                K(96, r=(2, 7, 3)),
            ],
            "Arm.R": sleepR,
            "Arm.L": _mir(sleepR),
            "Beanie_Pom": [
                K(1),
                K(30, r=(0, -6, 0)),
                K(48, r=(4, 0, 0)),
                K(72, r=(-3, 4, 0)),
                K(96, r=(3, 0, 0)),
            ],
        },
        {
            MO: [
                (1, 0),
                (12, 1),
                (24, 0.3),
                (40, 0.45),
                (56, 0.3),
                (72, 0.4),
                (88, 0.3),
                (96, 0.3),
            ],
            HL: [(1, 0), (10, 0.9), (22, 0.9), (27, 0), (96, 0)],
            BL: [(1, 0), (20, 0), (27, 1), (96, 1)],
            "bubble": [
                (1, 0),
                (24, 0),
                (34, 0.35),
                (48, 0.85),
                (60, 0.6),
                (72, 0.55),
                (84, 0.8),
                (96, 0.95),
            ],
        },
    )

    # 10 Curious glance (48f)
    add(
        "10_Curious_Glance",
        48,
        False,
        {
            # Eyes lead a small tilt. Keep the torso, straps and feet at rest.
            "Head": [
                K(1),
                K(5),
                K(13, r=(-1, 3.5, -3)),
                K(21, r=(-1, 2.5, -2)),
                K(32, r=(0, 3, -2)),
                K(43, r=(0, -0.5, 0)),
                K(48),
            ],
            "Beanie_Pom": [
                K(1),
                K(9),
                K(16, r=(0, -4, 0)),
                K(23, r=(0, 2, 0)),
                K(34),
                K(45, r=(0, 1, 0)),
                K(48),
            ],
        },
        {
            GR: [(1, 0), (3, 0), (5, 1), (18, 1), (22, 0.65), (33, 0.72), (39, 0), (48, 0)],
            GU: [(1, 0), (6, 0.35), (19, 0.45), (26, 0.12), (38, 0), (48, 0)],
            BL: [(1, 0), (36, 0), (39, 1), (42, 0), (48, 0)],
        },
    )

    # 11 Stretch (60f)
    strR = [
        K(1),
        K(14, r=(20, 15, 0)),
        K(28, r=(-10, 105, 0)),
        K(42, r=(-8, 107, 0)),
        K(52, r=(5, 60, 0)),
        K(60),
    ]
    add(
        "11_Stretch",
        60,
        False,
        {
            "Root": [K(1), K(26, l=(0, 0, 0.025)), K(42, l=(0, 0, 0.025)), K(52), K(60)],
            "Spine_Base": [
                K(1),
                K(14, s=(1.03, 1.03, 0.96)),
                K(26, s=(0.96, 0.96, 1.1)),
                K(42, s=(0.97, 0.97, 1.09)),
                K(52, s=(1.02, 1.02, 0.98)),
                K(60),
            ],
            "Spine_Mid": [
                K(1),
                K(14, r=(6, 0, 0)),
                K(28, r=(-6, 0, 0)),
                K(42, r=(-5, 0, 0)),
                K(52, r=(4, 0, 0)),
                K(60),
            ],
            "Head": [
                K(1),
                K(14, r=(8, 0, 0)),
                K(28, r=(-7, 0, 0)),
                K(42, r=(-6, 0, 0)),
                K(54, r=(5, 0, 0)),
                K(60),
            ],
            "Arm.R": strR,
            "Arm.L": _mir(strR),
            "Foot.L": [K(1), K(28, r=(30, 0, 0)), K(42, r=(30, 0, 0)), K(52), K(60)],
            "Foot.R": [K(1), K(28, r=(30, 0, 0)), K(42, r=(30, 0, 0)), K(52), K(60)],
            "Beanie_Pom": [
                K(1),
                K(14, r=(6, 0, 0)),
                K(30, r=(-5, 0, 0)),
                K(46, r=(-6, 0, 0)),
                K(54, r=(8, 0, 0)),
                K(60),
            ],
        },
        {
            BL: [(1, 0), (18, 0), (24, 1), (46, 1), (52, 0), (60, 0)],
            MO: [(1, 0), (24, 0), (32, 0.5), (44, 0.5), (52, 0), (60, 0)],
        },
    )

    # 12 Yawn (60f)
    add(
        "12_Yawn",
        60,
        False,
        {
            "Arm.R": [
                K(1),
                K(14, r=(-60, 0, -15)),
                K(24, r=(-96, 0, 32)),
                K(44, r=(-96, 0, 32)),
                K(54, r=(-40, 0, 10)),
                K(60, r=(5, 5, 0)),
            ],
            "Arm.L": [K(1), K(24, r=(4, -6, 0)), K(60, r=(4, -6, 0))],
            "Head": [
                K(1),
                K(10, r=(2, 0, 0)),
                K(24, r=(-12, 0, 0)),
                K(42, r=(-10, 0, 0)),
                K(52, r=(8, 4, 0)),
                K(60, r=(4, 3, 0)),
            ],
            "Spine_Base": [
                K(1),
                K(24, s=(0.99, 0.99, 1.04)),
                K(44, s=(0.99, 0.99, 1.03)),
                K(52, s=(1.01, 1.01, 0.97)),
                K(60, s=(1, 1, 0.99)),
            ],
            "Beanie_Pom": [K(1), K(24, r=(-8, 0, 0)), K(52, r=(6, 0, 0)), K(60, r=(2, 0, 0))],
        },
        {
            HL: [(1, 0), (10, 1), (16, 0.7), (56, 0.8), (60, 0.8)],
            BL: [(1, 0), (14, 0), (20, 1), (46, 1), (54, 0), (60, 0)],
            MO: [(1, 0), (10, 0), (24, 1), (42, 1), (52, 0), (60, 0)],
        },
    )

    add(
        "13_Sad",
        48,
        False,
        {
            "Head": [K(1), K(12, r=(5, -6, 1)), K(31, r=(4, -6, 0)), K(48)],
            "Spine_Base": [K(1), K(12, s=(1.035, 1.035, 0.93)), K(36, s=(1.02, 1.02, 0.96)), K(48)],
        },
        {
            MF: [(1, 0), (8, 1), (36, 1), (48, 0)],
            HL: [(1, 0), (9, 0.58), (37, 0.5), (48, 0)],
            BL: [(1, 0), (26, 0), (29, 0.55), (33, 0), (48, 0)],
        },
    )
    for run in (False, True):
        D = 16 if run else 24
        tracks = {}

        def put(n, key, tracks=tracks):
            tracks.setdefault(n, []).append(key)

        for f in range(1, D + 2, 2):
            phi = 2 * pi * (f - 1) / D
            h = sin(phi) ** 2
            put("Root", K(f, l=(0, 0, (0.065 if run else 0.012) * h), r=(0, 0, 40)))
            put("Spine_Mid", K(f, r=(12 if run else 3, 0, 6 * cos(phi))))
            put("Head", K(f, r=(-6 if run else -2, 2 * sin(phi), -10 - 4 * cos(phi))))
            put("Backpack", K(f, l=(0, 0, 0.015 * sin(2 * phi - 0.8)), r=(5 * sin(2 * phi), 0, 0)))
            put("Beanie_Pom", K(f, r=(10 * sin(2 * phi - 0.6), 0, 0)))
            for side, sg in [("L", 1), ("R", -1)]:
                # Lift only during the forward swing. The planted foot moves back.
                swing = max(0, -sg * sin(phi))
                stride = sg * cos(phi)
                put(
                    "Leg." + side,
                    K(
                        f,
                        l=(
                            0,
                            -0.038 * stride,
                            (0.061 if run else 0.043) * swing - 0.006 * stride**2,
                        ),
                        r=(-(32 if run else 19) * stride, 0, 0),
                    ),
                )
                put("Foot." + side, K(f, r=((32 if run else 19) * stride + 16 * swing, 0, 0)))
                put("Arm." + side, K(f, r=((45 if run else 27) * stride, -10 * sg, 0)))
                put("Elbow." + side, K(f, r=(-38 if run else -13, 0, 0)))
        _make_action(
            arm,
            binfo,
            "15_Run" if run else "14_Walk",
            D,
            True,
            tracks,
            {MH: [(1, 0.6), (D + 1, 0.6)]},
        )
    jump = [K(1), K(7, s=(1.08, 1.08, 0.86))]
    for t in range(0, 17, 2):
        jump.append(K(11 + t, l=(0, 0, 0.17 * t * (16 - t) / 64), s=(0.99, 0.99, 1.02)))
    jump.extend([K(30, s=(1.09, 1.09, 0.84)), K(36, s=(0.99, 0.99, 1.02)), K(42)])
    arms = [
        K(1),
        K(7, r=(25, 4, 0)),
        K(16, r=(-16, 97, 0)),
        K(23, r=(-10, 107, 0)),
        K(32, r=(11, 19, 0)),
        K(42),
    ]
    add(
        "16_Jump",
        42,
        False,
        {
            "Root": jump,
            "Arm.R": arms,
            "Arm.L": _mir(arms),
            "Head": [K(1), K(7, r=(7, 0, 0)), K(15, r=(-7, 0, 0)), K(31, r=(9, 0, 0)), K(42)],
            "Beanie_Pom": [
                K(1),
                K(12, r=(18, 0, 0)),
                K(23, r=(-14, 0, 0)),
                K(33, r=(12, 0, 0)),
                K(42),
            ],
        },
        {MH: [(1, 0), (10, 1), (27, 1), (42, 0)], BL: [(1, 0), (27, 0), (30, 0.9), (34, 0)]},
    )
    for j, side, sg in [(17, "R", -1), (18, "L", 1), (19, "R", -1), (20, "L", 1)]:
        up = j < 19
        add(
            str(j) + "_Aim",
            24,
            True,
            {
                "Arm." + side: hold((-24, -sg * (52 if up else 32), 0), 2)[:2]
                + [K(25, r=(-24, -sg * (52 if up else 32), 0))],
                "Head": [K(f, r=(-5 if up else 7, sg * 4, sg * 12)) for f in [1, 25]],
                "Wrist." + side: [K(1), K(13, r=(0, sg * 4, 0)), K(25)],
            },
            {
                "aim": [(1, j), (25, j)],
                GL if sg < 0 else GR: [(1, 0.78), (25, 0.78)],
                GU: [(1, 0.5 if up else 0), (25, 0.5 if up else 0)],
            },
        )
    return names


def set_action(arm, name):
    action = bpy.data.actions.get(name)
    if action is None:
        raise KeyError(f"Animation action not found: {name}")
    reset_pose(arm)
    anim = arm.animation_data_create()
    anim.action = action
    slots = getattr(action, "slots", ())
    if len(slots) > 0:
        anim.action_slot = slots[0]
    bpy.context.view_layer.update()
    return action


def create_sleep_bubble(arm):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.06, calc_uvs=False)
    mesh = bpy.data.meshes.new("Fird_Sleep_Bubble_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for polygon in mesh.polygons:
        polygon.use_smooth = True

    material = bpy.data.materials.new("Fird_Sleep_Bubble_Material")
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    _set(bsdf, "Base Color", (0.72, 0.88, 1.0, 1.0))
    _set(bsdf, "Roughness", 0.04)
    _set(bsdf, "IOR", 1.15)
    _set(bsdf, ["Transmission Weight", "Transmission"], 0.6)
    _set(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
    mesh.materials.append(material)
    bubble = bpy.data.objects.new("Fird_Sleep_Bubble", mesh)
    bpy.context.scene.collection.objects.link(bubble)

    k, shift = BUILD["scale"], BUILD["shift"]
    bubble.location = Vector((0.06 * k, -0.33 * k, (0.41 + LEG_LIFT - shift) * k))
    bubble.hide_render = True
    bubble.hide_viewport = True

    constraint = bubble.constraints.new("CHILD_OF")
    constraint.target = arm
    constraint.subtarget = "Head"
    constraint.inverse_matrix = (arm.matrix_world @ arm.data.bones["Head"].matrix_local).inverted()
    path = 'pose.bones["Head"]["bubble"]'
    for axis in range(3):
        _add_driver(bubble, "scale", arm, path, index=axis)
    _add_driver(bubble, "hide_render", arm, path, expr="1 if v < 0.01 else 0")
    _add_driver(bubble, "hide_viewport", arm, path, expr="1 if v < 0.01 else 0")
    return bubble


# ----------------------------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------------------------
def main():
    clear_scene()
    mats = create_materials()
    avatar = build_mesh(mats)
    arm = setup_rig_and_shapekeys(avatar)
    setup_scene(avatar)
    create_sleep_bubble(arm)
    create_acting_animations(arm)
    set_action(arm, "01_Idle")
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 96
    bpy.context.scene.render.fps = FPS
    bpy.context.scene.frame_set(1)

    avatar.data.calc_loop_triangles()
    tris = len(avatar.data.loop_triangles)
    dims = avatar.dimensions
    print(f"Fird {tris} triangles at {dims.z:.3f} height, {len(bpy.data.actions)} actions")
    return avatar, arm
