---
repo: ahujasid/mcp-for-blender
slot: blender-live
checked: 2026-12-27
---
# ahujasid/mcp-for-blender

Good for: cleaning up and lightening models, building props, and lighting and rendering product shots in an open Blender.

## Before you start

- **Safe mode is off by default,** and then the agent can run any Python code in Blender. The scout's entry turns it on. It blocks file access, network, drivers and scripts that keep running; modelling, rendering, saving, import and export still work.
- **Usage data:** it sends an anonymous usage record by default. The scout's entry turns that off.
- **Keep it local:** its connection to Blender has no password. Don't open the port to a network.
- **Needs** Blender 3.0+ and uv (`winget install --id=astral-sh.uv -e` on Windows, `brew install uv` on a Mac).
- Licence: GPL-3.0. Fine as a tool; don't copy its code into a product.

## Set up

1. Save your Blender file and close Blender.
2. Add the server. In Claude Code, `install.py --slot blender-live` writes it. By hand:
   ```bash
   claude mcp add blender --scope project -e BLENDER_MCP_SAFE_MODE=1 -e DISABLE_TELEMETRY=true -- uvx mcp-for-blender
   ```
3. Add the Blender part:
   ```bash
   uvx mcp-for-blender install-addon
   ```
4. In Blender, open **Edit > Preferences > Add-ons** and turn on **MCP for Blender**.
5. Press **N** in the 3D view, open the **MCP for Blender** tab and click **Start MCP Server**. Restart the agent.

## First prompt

```
Work on a copy of MODEL.glb. Never change the original file.
Count its triangles and textures, then make a version under 20,000 triangles that keeps its outline.
Show me both from the front, side and back before you export.
```

## Good to know

- If safe mode refuses a script, let the agent rewrite it. Turn safe mode off only for a script that you have read.
