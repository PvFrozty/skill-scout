---
repo: StarKnightt/world-taste
slot: web-3d
checked: 2026-12-28
---
# StarKnightt/world-taste

Good for: making a three.js world, level or landscape look like a real place, with screenshots to prove it.

## Before you start

- **It is a skill, not a library.** It guides the agent and brings a small starter kit. You still need three.js.
- **The starter kit needs WebGPU** and stops with an error without it. For a game that must run on older phones and browsers, use the skill's WebGL recipes (`references/systems.md`) and leave the kit out.
- **Effects:** `pmndrs/postprocessing` is WebGL only, so don't mix it with the kit.
- **Photos have their own licences.** The sample photos in the skill, and the ones it downloads into `refs/`, are for looking at. Never ship them; some are CC BY-SA.
- It goes online only for Wikimedia Commons photos. The scout's scan found nothing to warn about (2026-12-28).
- Licence: MIT for the code. No tagged releases yet.

## Set up

1. The scout copies the skill: `install.py --slot web-3d --companion StarKnightt/world-taste`.
2. For the browser check, in the project:
   ```bash
   npm install --save-dev playwright
   npx playwright install chromium
   ```
3. Existing game: ask the agent to add the skill's camera hook, with 4 to 6 fixed cameras.
4. New world: ask it to run `new-world.mjs FOLDER`, which copies the valley template and the kit.

## First prompt

```
Use world-taste on my game at LOCAL ADDRESS. Change nothing yet.
Offer me three art directions that fit it, and recommend one.
Then run the browser check and list the five biggest problems, with the screenshot for each.
```

## Good to know

- Ask for two fix rounds per system at most. The skill sets that limit itself, because polishing loops use a lot of tokens.
- Frame rates from a computer without a graphics card mean nothing. Test speed on a real phone.
