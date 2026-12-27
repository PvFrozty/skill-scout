---
repo: BabylonJS/Babylon.js
slot: web-3d
checked: 2026-12-27
---
# BabylonJS/Babylon.js

Good for: a project that already uses Babylon.js, or a team that wants physics, GUI and an inspector from one engine.

## Before you start

- **Rival engine:** don't add it to a project that uses three.js or PlayCanvas.
- **Package choice:** use the `@babylonjs/...` packages. The older `babylonjs` package runs a script when it is installed (checked 2026-12-27, 9.40.0).

## Set up

1. Try an idea first in the online Playground (playground.babylonjs.com). It needs no install.
2. In the project:
   ```bash
   npm install @babylonjs/core @babylonjs/loaders
   ```

## First prompt

```
Load MODEL.glb in Babylon.js with an orbiting camera and one shadow-casting light.
Import only the modules it needs, and show me the bundle size.
```
