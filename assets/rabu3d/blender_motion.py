"""Run in Blender background mode. Bake only the three motion strips to build/poses."""

import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from acting import pose_at


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(HERE / "rabu2.glb"))
    scene = bpy.context.scene
    for obj in scene.objects:
        obj.animation_data_clear()
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.color = (0.8, 0.83, 0.88)
    bpy.ops.object.camera_add(location=(2.27, -4.455, 0.453))
    camera = bpy.context.object
    camera.rotation_euler = (
        (Vector((0, 0, 0.453)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.235
    camera.data.shift_x = 0.025
    scene.camera = camera
    for pos, power, size in [((-1.1, -2, 3), 135, 2.6), ((1, 1, 2), 44, 2), ((1, -2, 0.1), 55, 3)]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        light = bpy.context.object
        light.rotation_euler = (
            (Vector((0, 0, 0.4)) - light.location).to_track_quat("-Z", "Y").to_euler()
        )
        light.data.energy = power
        light.data.size = size
    return scene


def pointer():
    bpy.ops.object.empty_add()
    grip = bpy.context.object
    grip.name = "Teaching pointer"
    for name, z, radius, length, color in [
        ("Handle", -0.014, 0.021, 0.159, (0.012, 0.076, 0.12, 1)),
        ("Brass collar", 0.075, 0.022, 0.035, (1, 0.48, 0.07, 1)),
        ("Maple shaft", 0.234, 0.013, 0.30, (0.82, 0.38, 0.105, 1)),
        ("Tip", 0.39, 0.034, 0, (1, 0.65, 0.1, 1)),
    ]:
        if length:
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=length)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=radius)
        obj = bpy.context.object
        obj.parent = grip
        obj.location.z = z
        obj.name = name
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = color
        if name == "Tip":
            bsdf.inputs["Emission Color"].default_value = color
            bsdf.inputs["Emission Strength"].default_value = 0.7
        mat.diffuse_color = color
        obj.data.materials.append(mat)
    return grip


def animate(scene):
    obj = scene.objects
    rest = {
        o.name: o.matrix_local.copy() for o in scene.objects if o.parent and o.parent.name == "Rabu"
    }
    stick = pointer()
    frames = []
    for action, count in [("point", 12), ("reach", 24), ("stand", 12)]:
        for i in range(count + 1):
            p = pose_at(action, i / count)
            frame = len(frames) + 1
            arm_angle = radians(17 + 132 * p.arm)
            for name, m in rest.items():
                item = obj[name]
                item.matrix_local = m
                if name.startswith("Foot"):
                    item.location.z += p.height + 0.036 * p.tuck
                    item.rotation_quaternion = (cos(0.12 * p.tuck), -sin(0.12 * p.tuck), 0, 0)
                elif name.startswith(
                    (
                        "Pack",
                        "Zip",
                        "Front",
                        "Flap",
                        "Buckle",
                        "Button",
                        "Side",
                        "Trim",
                        "Snap",
                        "Slider",
                        "Handle",
                        "Strap",
                    )
                ):
                    item.location.z += p.height + 0.43 * (p.stretch - 1) + p.backpack
                else:
                    item.location.z = item.location.z * p.stretch + p.height
                    if name.startswith("Blink"):
                        item.location.x += 0.025 * p.gaze
                        item.location.z += 0.023 * p.gaze
                        item.location.y += 0.008 * p.gaze * (1 if name.endswith("R") else -1)
                        item.scale.z *= p.eyelid
                    if name == "Arm R":
                        a = arm_angle
                        item.location.x = 0.36 + 0.098 * sin(a) + 0.045 * p.tuck
                        item.location.z = (
                            (0.444 - 0.098 * cos(a)) * p.stretch + p.height + 0.045 * p.tuck
                        )
                        item.location.y -= 0.106 * sin(p.arm * 1.9)
                        item.scale.z *= 1 + 0.23 * p.tuck
                        item.rotation_quaternion = (cos(a / 2), 0, -sin(a / 2), 0)
                    elif name == "Arm L":
                        item.location.z += 0.045 * p.tuck
                    else:
                        item.scale.z *= p.stretch
                        item.scale.x /= p.stretch**0.5
                        item.location.x /= p.stretch**0.5
                if not name.startswith("Foot"):
                    item.location.x += p.sway
                for key in ("location", "rotation_quaternion", "scale"):
                    item.keyframe_insert(data_path=key, frame=frame)
            hand = obj["Arm R"]
            stick.location = hand.location + Vector((0.054, -0.032, -0.014 * cos(arm_angle)))
            stick.rotation_euler.y = radians(p.angle)
            stick.scale = (max(0.0001, p.stick),) * 3
            for key in ("location", "rotation_euler", "scale"):
                stick.keyframe_insert(data_path=key, frame=frame)
            frames.append((action, i))
    for frame, label in (
        (1, "Point"),
        (13, "Hold"),
        (14, "Reach"),
        (20, "Takeoff"),
        (26, "Apex"),
        (32, "Contact"),
        (39, "Stand"),
    ):
        scene.timeline_markers.new(label, frame=frame)
    scene.frame_end = len(frames)
    scene.render.fps = 24
    return frames


def bake_expressions(scene, output):
    """Render the original face and bag poses under the same lights as the gestures."""
    rest = {o.name: o.matrix_local.copy() for o in scene.objects if o.parent}
    poses = (
        "idle",
        "blink",
        "wave",
        "reach",
        "think",
        "sleep",
        "happy",
        "error",
        "point",
        "grip",
        "settle",
        "tug",
        "half",
        "ponder",
        "swing",
        "salute",
        "extend",
        "squint",
        "left",
        "right",
        "up",
        "down",
        "stretch",
        "tall",
        "drowsy",
        "yawn",
    )
    pink = bpy.data.materials.new("Flustered")
    pink.use_nodes = True
    pink.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (
        1,
        0.31,
        0.38,
        1,
    )
    for i, pose in enumerate(poses):
        lift = {"grip": 0.015, "settle": 0.04, "tug": 0.075}.get(pose, 0)
        for name, m in rest.items():
            obj = scene.objects[name]
            obj.matrix_local = m
            obj.hide_render = False
            if pose in ("left", "right", "up", "down") and name.startswith("Blink"):
                shift = {"left": -0.032, "right": 0.032}.get(pose, 0)
                obj.location.x += shift
                obj.location.y += shift * (0.36 if name.endswith("R") else -0.36)
                obj.location.z += {"up": 0.033, "down": -0.029}.get(pose, 0)
            if (
                pose in ("stretch", "tall")
                and obj.parent.name == "Rabu"
                and not name.startswith("Foot")
            ):
                f = 1 if pose == "tall" else 0.48
                obj.location.z += 0.052 * f * obj.location.z
                if name.startswith("Body"):
                    obj.scale.z *= 1 + 0.052 * f
                    obj.scale.x *= 1 - 0.025 * f
                if name.startswith("Arm"):
                    side = 1 if name.endswith("R") else -1
                    a = radians(18 + 148 * f)
                    obj.location = (side * (0.339 + 0.047 * sin(a)), -0.15, 0.46 - 0.124 * cos(a))
                    obj.rotation_quaternion = (cos(a / 2), 0, -side * sin(a / 2), 0)
                if name.startswith("Blink"):
                    obj.scale.z *= 1 - 0.8 * f
            if pose in ("drowsy", "yawn"):
                if name.startswith("Blink"):
                    obj.scale.z *= 0.12 if pose == "yawn" else 0.45
                if name == "Smile":
                    obj.scale.x *= 0.76
                    obj.scale.z *= 1.65 if pose == "yawn" else 1.1
                if name == "Tongue":
                    obj.hide_render = True
                if name == "Arm R":
                    obj.location = (0.115 if pose == "yawn" else 0.22, -0.33, 0.356)
                    obj.rotation_quaternion = (0.85, 0, 0.527, 0)
            if name.startswith(
                (
                    "Pack",
                    "Zip",
                    "Front",
                    "Flap",
                    "Buckle",
                    "Button",
                    "Side",
                    "Trim",
                    "Snap",
                    "Slider",
                    "Handle",
                    "Strap",
                )
            ):
                obj.location.z += lift * (0.55 if name.startswith("Strap") else 1)
            if name.startswith("Blink"):
                if pose in ("blink", "happy", "sleep", "tug"):
                    obj.scale.z = 0.14
                if pose == "half" or (pose == "squint" and name.endswith("R")):
                    obj.scale.z = 0.5
                if pose in ("think", "ponder"):
                    obj.location.z += 0.03 if name.endswith("R") else 0.012
                    obj.location.x += -0.016 if pose == "ponder" else 0.006
            if name.startswith(("Spark", "Glint")) and pose in ("blink", "happy", "sleep", "tug"):
                obj.hide_render = True
            if pose in ("sleep", "think", "ponder", "error"):
                if name == "Tongue":
                    obj.hide_render = True
                if name == "Smile":
                    obj.scale.x *= 0.6
                    obj.scale.z *= 0.35 if pose == "sleep" else 0.85
            if name.startswith("Arm"):
                side = 1 if name.endswith("R") else -1
                if lift:
                    x, z, y, degrees = {
                        "grip": (0.34, 0.39, 0.205, 34),
                        "tug": (0.3, 0.49, 0.255, 53),
                        "settle": (0.316, 0.436, 0.24, 44),
                    }[pose]
                    obj.location = (x * side, -y, z)
                    a = radians(degrees * side)
                    obj.rotation_quaternion = (cos(a / 2), 0, sin(a / 2), 0)
                elif (
                    side == 1 and pose in ("wave", "reach", "point", "swing", "salute", "extend")
                ) or pose == "happy":
                    a = radians(
                        {
                            "wave": 153,
                            "reach": 115,
                            "point": 85,
                            "swing": 132,
                            "salute": 176,
                            "extend": 58,
                            "happy": 136,
                        }[pose]
                        * side
                    )
                    obj.location = (0.36 * side + 0.096 * sin(a), -0.16, 0.444 - 0.096 * cos(a))
                    obj.rotation_quaternion = (cos(a / 2), 0, -sin(a / 2), 0)
                elif side == 1 and pose in ("think", "ponder"):
                    obj.location = (0.21, -0.295, 0.35) if pose == "think" else (0.19, -0.312, 0.37)
                    a = radians(55 if pose == "think" else 65)
                    obj.rotation_quaternion = (cos(a / 2), 0, -sin(a / 2), 0)
            if name.startswith(("Body", "Foot", "Arm")):
                obj.material_slots[0].link = "OBJECT" if pose == "error" else "DATA"
                if pose == "error":
                    obj.material_slots[0].material = pink
        scene.render.filepath = str(
            output / (f"face-{i:02}.png" if i < 18 else f"acting-{i - 18:02}.png")
        )
        bpy.ops.render.render(write_still=True)


def bake_walk(scene, output):
    from math import tau

    parts = [(o, o.location.copy()) for o in scene.objects if o.parent and o.parent.name == "Rabu"]
    for i in range(12):
        phase = tau * i / 12
        for obj, origin in parts:
            name = obj.name
            obj.location = origin.copy()
            side = 1 if name.endswith("R") else -1
            stride = side * sin(phase)
            if name.startswith("Foot"):
                obj.location.x += 0.073 * stride
                obj.location.z += 0.065 * max(0, side * cos(phase)) ** 2
            else:
                obj.location.z += 0.012 * (1 + cos(2 * phase))
                if name.startswith("Arm"):
                    obj.location.x -= 0.043 * stride
                    obj.location.y += 0.072 * stride
                    obj.location.z += 0.028 * stride**2
                if name.startswith(("Pack", "Strap", "Pocket", "Buckle")):
                    obj.location.z += 0.013 * cos(2 * phase - 0.9)
                if name.startswith("Blink"):
                    obj.location.x += 0.014
        scene.render.filepath = str(output / f"walk-{i:02}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    scene = setup()
    output = HERE.parents[1] / "build/poses"
    output.mkdir(exist_ok=True, parents=True)
    if "--expressions" in sys.argv:
        bake_expressions(scene, output)
        sys.exit(0)
    if "--walk" in sys.argv:
        bake_walk(scene, output)
        sys.exit(0)
    frames = animate(scene)
    scene.frame_set(13)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "acting.blend"), compress=True)
    order = sorted(enumerate(frames, 1), key=lambda pair: pair[0] not in (13, 26, 39))
    for number, (action, i) in order:
        if action == "stand" and i == 12:
            continue
        if "--proof" in sys.argv and number not in (13, 26, 39):
            continue
        scene.frame_set(number)
        scene.render.filepath = str(output / f"{action}-{i:02}.png")
        bpy.ops.render.render(write_still=True)
