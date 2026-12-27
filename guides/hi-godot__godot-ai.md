---
repo: hi-godot/godot-ai
slot: godot-live
checked: 2026-12-27
---
# hi-godot/godot-ai

Good for: building scenes, editing scripts, running the game and reading its errors in an open Godot editor.

## Before you start

- **Needs Godot 4.7 or newer in the 4.x line**, and uv (`winget install --id=astral-sh.uv -e` on Windows, `brew install uv` on a Mac).
- **It can run project code** in the editor with your account's permissions. Connect only an agent you trust, and commit your work first.
- **Usage data is on by default** (tool names, errors, timing; no code or file paths). Turn it off in step 4.
- **It writes to your personal agent settings by default.** Step 3 keeps it in the project.
- The scout's scan of the repo shows one RISK line: a help message in a developer script that prints an install command. The plugin itself doesn't run it (4.6.6, scanned 2026-12-27).

## Set up

1. In Godot, open the **Asset Store** tab and install **Godot AI**. Check that `addons/godot_ai/plugin.cfg` exists.
2. Enable it under **Project > Project Settings > Plugins**.
3. In **Editor Settings > Plugins**, set `godot_ai/mcp_client_scope` to `project`. Start Godot from the project folder.
4. In the **Godot AI** dock, open **Clients & Tools > Settings** and turn off **Telemetry**.
5. In the same place, click **Configure** next to your agent. Restart the agent and approve the new server.

## First prompt

```
Which Godot project is open? Show me the scene tree.
Then run the project for 30 seconds, read the errors, and group them by cause. Change nothing yet.
```

## Good to know

- To update, use the **Update** button in the dock. Never unpack a new version over the old one.
- C#: it can write `.cs` files. Attaching them needs the .NET editor, and you build separately to see compiler errors.
