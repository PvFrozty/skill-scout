---
repo: nanocle/Charakuru
slot: vrm-avatar
checked: 2026-12-28
---
# nanocle/Charakuru

Good for: one full-body picture of a character turned into a VRM 1.0 avatar with bones, swaying hair and clothes, and face expressions. You check each of the seven steps in a local app.

## Before you start

- **Its own licence, not open source.** Free for personal and paid work, and the characters you make are yours to sell and ship. You may not share the kit, host it for others, build it into a product, or take its bundled assets out.
- **Bigger businesses need a written agreement first:** revenue of JPY 100 million or more in the last full year, or that much in total investment and business loans. Companies under one owner count together.
- **Expect to pay Tripo.** Tripo's own credit list keeps models made from several views for paid plans, and Smart UV (which the kit uses) for Pro and above. The head and body models alone come to 70 to 200 credits by that list, before textures, UVs and redos.
- **Free-plan models aren't fully yours.** Tripo's help page says it owns them and wants a credit line; paid-plan models are yours when set to private. Check this before you use your own character.
- **The kit's code is only in the release zip.** The scout has not scanned it: read its `AGENTS.md` and `scripts/` first. It has your agent run Blender and, for pictures, your Chrome.
- **Needs** Windows or macOS, Node.js 22+, Blender 5.2+, the VRM Add-on for Blender, and Claude Code or Codex. With Claude Code also the Claude in Chrome extension, unless you supply the pictures yourself. No Blender MCP server.

## Set up

1. Download `charakuru-<version>` from https://github.com/nanocle/Charakuru/releases (not "Source code", which holds only documents). Unzip it to a short path outside your game and outside OneDrive, iCloud or Dropbox.
2. Install Node.js and Blender, then the VRM add-on from Blender's extensions.
3. In a terminal inside the kit folder, add Tripo, then start `claude`, type `/mcp` and sign in. Without `--scope user` it stays with that folder:
   ```bash
   claude mcp add --transport http tripo https://msapi.tripo3d.ai/mcp
   ```
4. Run `npm start` and open http://127.0.0.1:8766/app/. Choose Claude or Codex, and how pictures are made.
5. Press **New**, add your picture, and paste each request that the app gives you into the agent, with the kit folder open.

## First prompt

```
Read AGENTS.md in this folder and docs/setup-claude.md on the Charakuru GitHub page.
Check Node.js, Blender, the VRM add-on and Tripo. Tell me what is missing, and install nothing yet.
Before any step that spends Tripo credits, tell me what it will make and wait for my yes.
```

## Good to know

- **In a game:** three.js loads VRM with `@pixiv/three-vrm`. Godot 4 imports it with the `V-Sekai/godot-vrm` addon, which can't read VRMA motion files yet.
- **You still bring the motions.** The export is the character with bones and expressions, not walk or attack clips.
- **About 100,000 polygons each.** Fine for a hero or a cutscene, heavy for crowds and phones: make a lighter copy.
- `docs/getting-started.md` still describes version 1 (Codex and Blender MCP). Follow `docs/setup-claude.md` or `docs/setup-codex.md`.
