---
repo: pmndrs/drei
slot: web-3d
checked: 2026-12-27
---
# pmndrs/drei

Good for: ready-made parts for React Three Fiber, such as orbit controls, model loading, environment light, contact shadows and 3D text.

## Before you start

- **Needs React Three Fiber.** The current version (10.7.9) needs React 19 and Fiber 9. Fiber 8 projects need Drei 9.

## Set up

1. Install it beside React Three Fiber:
   ```bash
   npm install @react-three/drei
   ```
2. Import only the parts you use, so the page stays small.

## First prompt

```
Use Drei for the viewer: OrbitControls with limits, useGLTF for MODEL.glb, Environment for the light,
and ContactShadows under the model. Tell me the page size before and after.
```

## Good to know

- Some helpers download files from a public CDN by default (environment presets, the Draco decoder). For a client site, host those files yourself.
