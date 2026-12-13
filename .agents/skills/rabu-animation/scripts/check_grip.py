import bpy

scene = bpy.context.scene
for frame in range(1, 14):
    scene.frame_set(frame)
    hand = scene.objects["Arm R"]
    grip = scene.objects["Teaching pointer"]
    local = hand.matrix_world.inverted() @ grip.matrix_world.translation
    assert local.length < 1, (frame, local)
for frame in range(39, 52):
    scene.frame_set(frame)
    for foot in ["Foot L", "Foot R"]:
        assert abs(scene.objects[foot].location.z - 0.12) < 0.0001
print("Hand grip verified for 13 frames and planted feet for 13 samples")
