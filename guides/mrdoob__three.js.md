---
repo: mrdoob/three.js
slot: web-3d
checked: 2026-12-27
---
# mrdoob/three.js

Good for: browser games, product scenes, and motion that you render to video.

## Before you start

- **Version:** pin the version. three.js changes things in every release, and add-on libraries follow later. On 2026-12-27 the newest is 0.188.0, but `postprocessing` accepts only versions below 0.188. Use 0.187.0 if the scene will need effects.
- **React project:** use React Three Fiber instead (`guide.py pmndrs/react-three-fiber`).

## Set up

1. In an existing web project, install it. For a new one, make it first:
   ```bash
   npm create vite@latest my-scene -- --template vanilla
   cd my-scene
   npm install three@0.187.0
   npm run dev
   ```
2. Commit the lockfile, so everyone gets the same version.

## First prompt

```
Build a 10-second looping product shot of PRODUCT in three.js.
Every frame must depend only on the time value, so it can be rendered to video later.
Show me stills at 0, 3, 6 and 9 seconds before you add any effects.
```

## Good to know

- Tell the agent the target: "60 frames a second on a mid-range phone" or "render offline, take your time".
- The repo has an `llms.txt` with documentation written for agents.
