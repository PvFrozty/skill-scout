# toolchain: which slots a project needs

Load when proposing slots for a project. `context.py` already lists the slots its signals point to; this is for judging the rest.

Go through `slots.json`. For each slot mark **needed / not needed / already covered**, using its `when`, and check its `overrides` (an alternate is right only when its `if` is true for this project).

## Typical bundles

- **Video explainer / launch film:** video-composition, web-motion, video-review, captions (+ beat-sync for music).
- **Animated website:** web-motion, page-capture (+ web-3d with web-3d-effects, vector-animation).
- **Product demo / PR video of a real app:** screen-demo, video-review.
- **3D mascot / product film:** blender-knowledge, video-composition, video-review (+ blender-live only if someone works in the Blender UI; ai-auto-rigging only for many characters and a strong NVIDIA card; vrm-avatar if the mascot must be a live avatar with a moving face and only a picture exists).
- **VFX / composited shots:** compositing (After Effects only if .aep is the deliverable), video-review.
- **Many AI-generated shots on a budget:** local-ai-generation, only if the machine can run it; otherwise the connected cloud generators.
- **Godot, Unity or Unreal game:** most game slots are built into the engine (Jolt physics in Godot 4.4+, FastNoiseLite, navigation, particles). Look for gaps the engine leaves: mesh-optimization for mobile, blender-knowledge for an asset pipeline, game-terrain only for editor-built open worlds, pixel-art for Aseprite work, godot-live or unity-live only if someone works in the open editor with the agent.
- **Browser game (Three.js and similar):** web-3d, game-physics (the JavaScript override), game-pathfinding, mesh-optimization, page-capture (the override for playing the game), game-multiplayer if online. For looks and sound: web-3d-effects, game-particles (the three.js override), web-audio.
- **New game, no engine yet:** game-engine, or web-3d if it must run in the browser.

## Already covered

A slot is covered when the lockfile fills it, when the project already uses the pick (a dependency, an engine feature switched on), or when a skill the agent always has does the job (in Claude Code, for example, `impeccable`, `hyperframes`, `media-use`). Record it as covered and don't install a rival.
