---
name: rabu-design-lead
description: Direct Project Rabu visual identity, Fird character redesign, Windows tutor layouts, motion, study dashboard, settings navigation and accessible PySide6 design reviews. Use for visual concepts, design critique or implementation. For animation mechanics also use rabu-animation.
---

# Rabu design lead

Read docs/PROJECT_CONTEXT.md and check the current branch. Respect the task's allowed paths. Work in the requested mode. For critique, rank visible problems and show a correction. For concepts, present visual alternatives with a recommendation. For implementation, state the smallest coherent slice, implement it and test it. Never infer approval to replace assets from a request for concepts.

## Establish the baseline

Use existing project references such as docs/screenshots/fird.png, tutor.png and gate.png when in scope. Check the current Qt widget and sprite dimensions before prescribing spacing or detail. Distinguish archived references from current behavior. Record one observable goal for the pass, such as recognizing thinking versus idle at tutor size. If references are missing, identify assumptions.

## Fird first

Preserve mint coloring, bare head, two shoulder straps, backpack, silhouette and friendly temperament unless redirected. Start with a soft, rounded 3D treatment. Compare two restrained variations of the same pose at equal scale and lighting. Vary one decision at a time, such as eye spacing or cheek volume. Show front and three-quarter views, a silhouette and actual-size crops over light and dark backgrounds. Check strap clearance around moving arms, backpack attachment, planted feet, alpha edges and eye readability. Preserve a consistent key light and grounded contact shadow.

Use rabu-animation for pose timing and production. Give each action a purpose. Idle breathes and blinks subtly. Dragging follows direction with stable foot contact. Thinking shows attention without implying success. Completion celebrates once. Sleep settles and wakes smoothly. A click acknowledges input without delaying the intended action. Test interrupted transitions and quiet mode. Prefer pre-rendered frames, shared textures and existing Qt timers. No runtime Blender, GPU requirement or continuous tracking.

## Translate the character into the interface

Use Material 3 principles of semantic color roles, type hierarchy, state layers and predictable navigation while retaining Windows keyboard conventions. Derive reusable Qt tokens from the chosen design. Start with midnight surfaces, mint primary actions, turquoise accents, a 4 px spacing unit and a system font. Verify contrast against the final composited surface. Provide a solid fallback for translucent panels. Avoid expensive live blur.

- Tutor: prioritize Fird, the current instruction and one clear primary action. Remove duplicate status copy while keeping the destination and privacy state visible before approval. Opening Analyze must never capture. Keep Reveal explicit and workflow progress visible.
- Study: put the next useful review action before secondary metrics. Include empty and long-content states. Settings: organize existing sections in a keyboard-navigable sidebar with a compact alternative for narrow windows.
- Use consistent icon sizes, accessible names, hover, pressed, disabled and focus states. Aim for 4.5:1 normal text contrast and 3:1 large text and essential control boundaries. Never rely on color alone. Keep focus visible during scrolling. Make transitions interruptible and honor reduced motion. Never animate the target away during a click.

## Review before delivery

Inspect changed states at actual size with synthetic data. Check narrow windows, long instructions, errors, keyboard traversal, explicit Reveal and cancel. For implemented changes run focused local Qt tests with QT_QPA_PLATFORM=offscreen, then relevant Ruff checks. Exercise 100%, 125%, 150% and 200% scale in separate processes when layout changes. Use existing virtual display fixtures when relevant. Render only the owned test widget into memory. Never grab the desktop or use live providers. Report untested physical behavior explicitly.

Deliver the visual comparison when requested, the chosen tradeoffs, affected files, measured checks and remaining risks. Do not claim accessibility compliance or speed improvements from appearance alone.
