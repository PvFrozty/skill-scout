---
repo: EL4CTEO/rust-blender-mcp
slot: blender-live
checked: 2026-12-28
---
# EL4CTEO/rust-blender-mcp

Good for: modelling, materials, UVs, baking, animation, rendering and export in an open Blender, with each change as one undo step.

## Before you start

- **It is new:** first release 2026-12-03, now 0.7.0, one maintainer. Work on a copy of your file.
- **It loads a prebuilt native file into Blender.** The npm package carries no signed proof that it was built from the public code. For code you can read first, use `ahujasid/mcp-for-blender` or build this one with cargo.
- **Scripts are guarded, not locked in.** By default a script can't open files, start programs or use the network, but its own code says this is no sandbox. Never use `--exec full`.
- **Usage data:** none found in its code (0.7.0). It goes online for Poly Haven, Sketchfab and Poly Pizza models.
- **Needs** Blender 4.2+ and Node.js 18+. One Blender server at a time: remove `mcp-for-blender` first.
- Licence: Apache-2.0.

## Set up

1. Save your Blender file and close Blender.
2. Add the server. In Claude Code, `install.py --slot blender-live` writes it. By hand:
   ```bash
   claude mcp add blender --scope project -e BMCP_EXEC=guarded -- npx -y @el4cteo/rust-blender-mcp@0.7.0
   ```
3. Add the Blender part. It also prints a `claude mcp add --scope user` line: skip that, step 2 did it.
   ```bash
   npx -y @el4cteo/rust-blender-mcp@0.7.0 install
   ```
4. Open Blender, press **N** in the 3D view and open the **MCP** tab. It should say **Waiting for your AI app**. Restart the agent.
5. Check everything: `npx -y @el4cteo/rust-blender-mcp@0.7.0 doctor`.

## First prompt

```
Work on a copy of MODEL.glb. Never change the original file.
Import it, run the game check, and list the problems: triangles, normals, UVs, loose parts.
Fix them, show me front, side and back, then export a new GLB under 20,000 triangles.
```

## Good to know

- Keep the same version in steps 2, 3 and 5. To update, close Blender and run step 3 again with the new number.
- On Windows, if the server won't start through `npx`, use the full path to the program that step 3 prints.
- Its speed claims (up to 30 times faster) are the maker's own tests against mcp-for-blender 2.4.1.
