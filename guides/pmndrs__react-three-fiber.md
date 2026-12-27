---
repo: pmndrs/react-three-fiber
slot: web-3d
checked: 2026-12-27
---
# pmndrs/react-three-fiber

Good for: a 3D scene inside a React site or app, like a product viewer.

## Before you start

- **React version:** version 9 needs React 19 (it accepts 19.0 to 19.3). A React 18 project needs `@react-three/fiber@8`.
- **three.js version:** pin 0.187.0 if you will add effects, because `postprocessing` does not accept 0.188 yet (checked 2026-12-27).

## Set up

1. Check the React version in `package.json`.
2. Install both:
   ```bash
   npm install three@0.187.0 @react-three/fiber
   ```
3. Add the helpers when you need cameras, controls or model loading: `guide.py pmndrs/drei`.

## First prompt

```
Add a product viewer page. Load MODEL.glb with orbit controls and soft shadows.
Keep it smooth on a mid-range phone, and load the 3D code only on this page.
```

## Good to know

- It is three.js underneath, so three.js skills and guides still apply.
- Don't set React state inside the frame loop: change the object through a ref.
