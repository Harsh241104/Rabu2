---
name: rabu-animation
description: Design, bake, review and test animation for Fird, the Rabu desktop mascot. Use for character acting, breathing, blinking, eye direction, facial expressions, squash and stretch, foot contact, jumping, reaching, pointing props, backpack follow-through, seamless loops, Blender authoring and PySide6 animation performance.
---

# Rabu animation

Read docs/PROJECT_CONTEXT.md and the current branch state first. Trace the requested gesture from the tutor or floating pet into src/rabu/features/fird/floating.py. The web prototype is archived. Work on character motion only unless asked for other changes.

## Plan the acting

- Describe the intention, first readable silhouette, contact frame, follow-through and final hold. Observe the sprite at actual pet and tutor sizes against light and dark backgrounds.
- Start standing poses at the soles. Keep both feet on the baseline through breathing. Let shoulders rise a little, delay the pack and ease down. Schedule occasional asymmetric blinks and gaze changes with deterministic timing. Respect the existing sleep deadline.
- Lead gestures with the eyes. Move the whole eye and its highlights together, compress around the eyelid pivot and check the closed silhouette. Use an eased acceleration and deceleration for intentional gestures.
- For reaching, load the legs, stretch at push-off, travel on a parabolic arc, touch the goal near the apex, compress on contact and settle. Use a ground shadow that softens in flight. Keep feet and prop tips inside the frame. Preserve apparent volume by widening on compression.
- For pointing, attach the teaching stick to a hand-local grip. Rotate the wrist and shaft together. Check the grip from the first visible frame to the hold. Keep the tip legible at 88 pixels. Preserve the guidance state and existing target overlay.
- Let backpack weight trail the body with a small damped rebound. Keep straps attached. Avoid sliding the entire character to suggest movement of a single joint.

## Bake and integrate

Use assets/rabu3d for authoring. Keep the mint silhouette, teal pack, bright eyes and transparent edges. Use Blender in background mode with factory settings for authoring when available. Work on a disposable scene, use an orthographic camera and transparent RGBA, and keep authoring dependencies outside the desktop package. Inspect one frame before a full bake. Keep the old atlas until the replacement passes contact and clipping checks.

Reuse existing frames for holds. Sample a periodic curve on [0,1) and check the last-to-first transition. Use short active sequences, a slower resting cadence and no hidden redraws. Stop timers on hide, respect quiet mode, and never retrigger audio on a loop. Preserve the single snore and continuous visible sleep bubbles. Never read screenshots, monitor other apps or contact a provider for animation checks.

## Review

From the repository root, run the skill's scripts/contact_sheet.py with the project Python and an output PNG path. Inspect the action at production scale, especially foot contact, hand alignment and the final held pose. Use the standalone --preview-emotions entry point to check timing. Test interruptions, quiet mode, visibility and state recovery. Run the focused Qt tests, full pytest, Ruff format check and lint. Record asset size and any unverified motion. Keep improvements scoped to the requested performance.

## Rebuild this branch

From the repository root, run Blender with factory settings and the script below. The first pass saves the editable scene to build/poses/acting.blend and renders point, reach and stand. The second pass renders the matching expressions. Use --proof after the first command's -- separator to inspect just the hold, apex and standing contact before a full bake.

```powershell
$blender = 'C:/Program Files/Blender Foundation/blender.exe'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -t 3 -P assets/rabu3d/blender_motion.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -t 3 -P assets/rabu3d/blender_motion.py -- --expressions
& $blender -b --factory-startup --disable-autoexec build/poses/acting.blend --python-exit-code 1 -P .agents/skills/rabu-animation/scripts/check_grip.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -t 3 -P assets/rabu3d/blender_motion.py -- --walk
python assets/rabu3d/render_sprite.py
.venv/Scripts/python .agents/skills/rabu-animation/scripts/contact_sheet.py build/poses/check.png
.venv/Scripts/python -m rabu.desktop_entry --preview-emotions
```

The packer needs NumPy and Pillow only on the authoring machine. In assets/rabu3d/acting.py tune pose_at for the jump and pointing curves. Keep frame indices synchronized between the packer and Mascot. Review the standing loop at normal speed and check the transition into the 90-second sleep state. Fird cycles from a bag tug to curiosity, stretching and yawning with deterministic timing in demo mode. Check the four gaze directions inside the pet. Preserve the gold pointer accent and the transparent shadow when changing the indexed palette. Inspect the walk loop in both directions by dragging the pet. One foot should remain planted throughout. Pause mid-drag to check the return to breathing. A separate low-rate timer handles breathing with occasional short blinks.
