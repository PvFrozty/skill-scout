---
repo: staryone/motlab
slot: video-composition
checked: 2026-12-28
---
# staryone/motlab

Good for: ads, explainers and footage edits written as canvas scenes, with a local viewer where you pin notes to frames.

## Before you start

- **HyperFrames is the slot's pick.** Use motlab when you want its viewer and frame notes, or the project already uses it. Never build one video in both.
- **Needs** Node.js 24+, Chrome (or Edge or Brave) and ffmpeg with ffprobe. Python 3 is optional, for the sound and check scripts.
- **Skip `motlab setup` and `npm install -g`.** They copy the skills into your personal agent folder and add a command for the whole computer. The steps below stay in the project.
- **It goes online** for some tools: Google Fonts, Openverse and incompetech sounds, and models downloaded once by `depth`, `matte` and `sfx`. No usage data found in its code (1.1.0).
- The scout's scan of the repo is marked RISK for its installer and machine check, which print commands for you to run. The three skill folders are not.
- Licence: MIT or Apache-2.0, your choice. Sounds and fonts it finds keep their own licences: keep the credit lines.

## Set up

1. Install the engine in the project:
   ```bash
   npm install --save-dev @motlab/cli
   npx motlab doctor
   ```
2. The scout copies the main skill: `install.py --slot video-composition --use staryone/motlab`. Add `--optional skills/motlab-styles` for ready-made looks or `skills/motlab-assets` for icon and character kits.
3. Tell the agent to type `npx motlab` wherever the skill says `motlab`.
4. Open the sample: `npx motlab new my-video`, then `npx motlab edit my-video`. End the viewer with `npx motlab stop`.

## First prompt

```
Use motlab (run it as npx motlab) to make a 20 second portrait promo for PRODUCT.
The logo, screenshots and music are in REFERENCE FOLDER. Use only those.
Send me the shot list first, then build the scenes and open the viewer for my notes.
```

## Good to know

- The agent doesn't render. You press **Export** in the viewer (720p to 4K), or run `npx motlab render my-video`.
- "2 to 4 times as fast as Remotion and HyperFrames" is the maker's own test of one scene on one laptop.
