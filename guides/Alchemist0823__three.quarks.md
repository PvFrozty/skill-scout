---
repo: Alchemist0823/three.quarks
slot: game-particles
checked: 2026-12-27
---
# Alchemist0823/three.quarks

Good for: sparks, smoke, magic, explosions and weapon trails in a three.js scene.

## Before you start

- **Version:** 0.18.0 needs three.js 0.182 or newer. It installs with 0.187.0 (tried 2026-12-27).
- **Speed:** the graphics card draws the particles, but the processor moves them. Very large effects will slow down, above all on phones.

## Set up

1. Install it:
   ```bash
   npm install three.quarks
   ```
   React Three Fiber: also `npm install quarks.r3f`.
2. Design the effect in the visual editor at quarks.art/create and export it as JSON into the project.
3. Load the file with `QuarksLoader`, add it to one `BatchedRenderer` with `QuarksUtil.addToBatchRenderer`, and call the renderer's `update(delta)` in the game loop.

## First prompt

```
Load effects/hit.json with three.quarks. Use one BatchedRenderer for the whole game.
Play the effect where a hit lands and remove it when it ends.
Then trigger 20 at once and tell me the frame rate.
```

## Good to know

- For repeated effects, clone a loaded one and use `QuarksUtil.setAutoDestroy`.
- With `WebGPURenderer`, import from `three.quarks/webgpu`.
