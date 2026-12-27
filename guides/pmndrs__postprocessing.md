---
repo: pmndrs/postprocessing
slot: web-3d-effects
checked: 2026-12-27
---
# pmndrs/postprocessing

Good for: bloom, depth of field, god rays, outlines, colour grading and tone mapping over a three.js scene.

## Before you start

- **Pin three.js to 0.187.** `postprocessing` 6.39.6 accepts three.js 0.168 up to, but not including, 0.188, and 0.188.0 came out on 2026-12-21. A plain `npm install three postprocessing` stops with a version conflict (tried 2026-12-27). Don't get past it with `--force`. Check whether a newer version accepts 0.188: `npm view postprocessing peerDependencies`.
- **WebGL only.** For `WebGPURenderer`, use three.js's own TSL effects.
- **Not in the package:** volumetric fog and soft shadows.

## Set up

1. Install the pair that works together:
   ```bash
   npm install three@0.187.0 postprocessing@6.39.6
   ```
   React Three Fiber: also `npm install @react-three/postprocessing`.
2. Create the renderer with `antialias: false, stencil: false, depth: false`. The composer does that work.
3. Leave the renderer's `toneMapping` at `NoToneMapping`, give the `EffectComposer` a `HalfFloatType` frame buffer, and put `ToneMappingEffect` last.
4. Put the effects in one `EffectPass`, so they are merged into one draw.

## First prompt

```
Add the postprocessing library with bloom, depth of field and ACES tone mapping in one effect pass.
Show the same frame with effects off and on, and tell me the frame rate for both.
```

## Good to know

- Get the plain scene right first. Effects hide weak light; they don't fix it.
- Bloom should come from bright materials (a threshold near 1), not from the whole picture.
