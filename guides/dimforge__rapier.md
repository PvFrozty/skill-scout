---
repo: dimforge/rapier
slot: game-physics
checked: 2026-12-27
---
# dimforge/rapier

Good for: collisions, vehicles, ropes and ragdolls in a browser or Rust game.

## Before you start

- **One physics engine per game.** Godot, Unity and Unreal have their own, so don't add it there. For a new browser game the pick is `jrouwe/JoltPhysics.js`; use Rapier when the project or its skills already do.
- **Right repo:** the JavaScript code moved into `dimforge/rapier`. The old `dimforge/rapier.js` repo is archived. The npm packages keep their names (0.21.0, checked 2026-12-27).

## Set up

1. Install the version that works in any bundler:
   ```bash
   npm install @dimforge/rapier3d-compat
   ```
   2D games: `@dimforge/rapier2d-compat`. Rust: `cargo add rapier3d`.
2. Load it before use: `await RAPIER.init()`.
3. Step the world at a fixed rate (1/60 second) and blend positions between steps when drawing.

## First prompt

```
Add Rapier physics with a fixed 60 steps a second. Drop 50 crates on a slope,
and draw the collision shapes so I can check that they match the models.
```

## Good to know

- `world.debugRender()` gives the lines to draw for the collision shapes.
- Use simple shapes (boxes, capsules, convex hulls). A detailed mesh as a moving collider is slow and unstable.
