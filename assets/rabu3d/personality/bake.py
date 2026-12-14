"""From repository root run blender -b --factory-startup -P assets/rabu3d/personality/bake.py -- --full then python assets/rabu3d/personality/pack.py."""

import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector

if not bpy.app.background or "--factory-startup" not in sys.argv:
    raise RuntimeError("Run Blender with -b --factory-startup in a disposable scene")
base = Path(__file__).resolve().parent
d = base.parents[2] / ".tmp/acting"
d.mkdir(parents=True, exist_ok=True)
m = runpy.run_path(str(base / "character.py"))
v, a = m["main"]()
for act in bpy.data.actions:
    m["set_action"](a, act.name)
    paths = {fc.data_path for fc in m["_fcurves"](act)}
    assert paths
    m["reset_pose"](a)
    for bone in a.pose.bones:
        channels = ["location", "rotation_euler", "scale"]
        if bone.name == "Head":
            channels.extend('["' + p + '"]' for p in m["FACE_PROPS"])
        for chan in channels:
            if bone.path_from_id(chan) not in paths:
                bone.keyframe_insert(data_path=chan, frame=1, group=bone.name)
m["set_action"](a, "01_Idle")
bpy.context.scene.frame_set(1)

s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 4
s.cycles.max_bounces = 2
s.cycles.use_denoising = True
s.render.use_persistent_data = True
s.render.resolution_x = s.render.resolution_y = 224
s.render.resolution_percentage = 100
s.render.film_transparent = True
s.render.image_settings.color_mode = "RGBA"
bpy.data.objects["Fird_Floor"].hide_render = True
c = s.camera
c.data.type = "ORTHO"
c.data.ortho_scale = 1.28
c.location = Vector((-0.36, -3, 0.84))
m["_aim"](c, Vector((0, 0, 0.517)))


def pose(i, f):
    m["set_action"](a, next(x.name for x in bpy.data.actions if x.name.startswith(f"{i:02d}_")))
    s.frame_set(f)


def render(name):
    s.render.filepath = str(d / (name + ".png"))
    bpy.ops.render.render(write_still=True)


bpy.context.preferences.filepaths.save_version = 0
pose(4, 1)
bpy.context.view_layer.update()
bone = a.pose.bones["Wrist.R"]
origin = bone.tail.copy()
tip = origin + Vector((-0.048, 0, 0.205))
print(origin, tip)
for name, pos, col in [("Shaft", origin, (0.94, 0.48, 0.08, 1)), ("Tip", tip, (1, 0.08, 0.025, 1))]:
    if name == "Shaft":
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.012, depth=(tip - origin).length, location=(tip + origin) / 2
        )
        bpy.context.object.rotation_euler = (tip - origin).to_track_quat("Z", "Y").to_euler()
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.026, location=pos)
    obj = bpy.context.object
    obj.name = "Pointer " + name
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = col
    obj.data.materials.append(mat)
    con = obj.constraints.new("CHILD_OF")
    con.target = a
    con.subtarget = "Wrist.R"
    con.inverse_matrix = (a.matrix_world @ bone.matrix).inverted()
    for prop in ["hide_render", "hide_viewport"]:
        m["_add_driver"](obj, prop, a, 'pose.bones["Head"]["pointer"]', expr="v < 0.5")
pose(4, 1)
for i in range(17, 21):
    pose(i, 1)
    bpy.context.view_layer.update()
    sg = -1 if i % 2 else 1
    wrist = a.pose.bones["Wrist.R" if sg < 0 else "Wrist.L"]
    start = wrist.tail.copy()
    delta = Vector((sg * 0.094, 0, 0.189 if i < 19 else -0.189))
    for key in ("Shaft", "Tip"):
        model = bpy.data.objects["Pointer " + key]
        prop = bpy.data.objects.new(key + str(i), model.data)
        s.collection.objects.link(prop)
        prop.location = start + delta * (0.5 if key == "Shaft" else 1)
        if key == "Shaft":
            prop.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
        con = prop.constraints.new("CHILD_OF")
        con.target = a
        con.subtarget = wrist.name
        con.inverse_matrix = (a.matrix_world @ wrist.matrix).inverted()
        for attr in ("hide_render", "hide_viewport"):
            m["_add_driver"](prop, attr, a, 'pose.bones["Head"]["aim"]', expr="v != " + str(i))
# Correct the sole height on the evaluated mesh. Keep the flight phase of the run.
for action_id in (14, 15):
    pose(action_id, 1)
    root = a.pose.bones["Root"]
    local_up = root.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, 1))
    feet = m["BUILD"]["part_index"]["FOOT_L"] + m["BUILD"]["part_index"]["FOOT_R"]
    offsets = []
    import math

    period = int(a.animation_data.action["frame_count"])
    for f in range(1, period + 2, 2):
        s.frame_set(f)
        evaluated = v.evaluated_get(bpy.context.evaluated_depsgraph_get())
        floor = min(evaluated.data.vertices[index].co.z for index in feet)
        lift = 0.058 * math.sin(2 * math.pi * (f - 1) / period) ** 2 if action_id == 15 else 0
        offsets.append((f, root.location.copy() + local_up * (lift - floor)))
    for f, loc in offsets:
        root.location = loc
        root.keyframe_insert(data_path="location", frame=f, group="Root")
pose(1, 1)
s.frame_end = 96
s.render.resolution_x = s.render.resolution_y = 176
s.cycles.samples = 3
s.render.filepath = "//renders/"
out = d.parents[1] / "docs/fird-soft/Personality"
out.mkdir(parents=True, exist_ok=True)
if "--full" not in sys.argv:
    for i, f in [
        (1, 13),
        (13, 17),
        (8, 23),
        (10, 15),
        (14, 7),
        (15, 5),
        (16, 19),
        (17, 1),
        (20, 1),
        (11, 33),
        (12, 29),
    ]:
        pose(i, f)
        render("test" + str(i))
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Fird.blend"))
    for i in [1, 10, 8, 13, 14, 15, 16, 17, 18, 19, 20, 11, 12, 9, 2, 6, 7]:
        if "--curious" in sys.argv and i != 10:
            continue
        if "--legs" in sys.argv and i not in (14, 15):
            continue
        pose(i, 1)
        act = a.animation_data.action
        for f in range(1, act["frame_count"] + 1, 2 if i not in [17, 18, 19, 20, 9] else 4):
            s.frame_set(f)
            render(f"a{i:02d}_{f:03d}")
