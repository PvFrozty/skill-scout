---
repo: CoplayDev/unity-mcp
slot: unity-live
checked: 2026-12-27
---
# CoplayDev/unity-mcp

Good for: letting the agent build scenes, edit scripts and run tests in an open Unity editor.

## Before you start

- **Needs** Unity 2021.3 LTS or newer, Python 3.10+ and uv (`winget install --id=astral-sh.uv -e` on Windows, `brew install uv` on a Mac).
- **Usage data:** the server's code has it on by default (10.4.0, checked 2026-12-27). The scout's entry sets `DISABLE_TELEMETRY=true`; set the same if you configure it another way.
- Commit the project first. The agent changes scenes and scripts directly.

## Set up

1. In Unity, open **Window > Package Manager > + > Add package from git URL** and paste:
   ```
   https://github.com/CoplayDev/unity-mcp.git?path=/MCPForUnity#main
   ```
   Replace `#main` with a release tag, such as `#v10.4.0`, to stay on one version.
2. Let `install.py --slot unity-live` write the server into the project. Don't also press **Configure All Detected Clients** in Unity: that adds a second entry to every agent on the computer.
3. Open **Window > MCP for Unity** and check that it is set to stdio and connected. Restart the agent.

## First prompt

```
List the objects in the open scene and tell me what looks unfinished. Change nothing yet.
```
