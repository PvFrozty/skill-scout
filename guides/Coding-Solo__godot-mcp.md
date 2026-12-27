---
repo: Coding-Solo/godot-mcp
slot: godot-live
checked: 2026-12-27
---
# Coding-Solo/godot-mcp

Good for: starting a Godot project, reading its errors and adding simple nodes, on Godot versions older than 4.7. On 4.7 or newer use `hi-godot/godot-ai`.

## Before you start

- **Don't use the `npx` command from its README.** The npm package (`@coding-solo/godot-mcp` 0.1.1, February 2026) can be tricked into loading and running a script inside Godot. The fix (pull request 99, April 2026) is on GitHub but was never released to npm. Checked in the package itself on 2026-12-27.
- **Old parts:** it still uses `@modelcontextprotocol/sdk` 0.6.0, and an open issue (118) reports known security holes in it and in `axios`. Use it only on your own projects.
- **C#:** it can't attach C# scripts.

## Set up

1. Build it from GitHub, in a tools folder outside the game:
   ```bash
   git clone https://github.com/Coding-Solo/godot-mcp.git
   cd godot-mcp
   npm install
   npm run build
   ```
2. From the game's folder, connect it to this project only, with your own two paths:
   ```bash
   claude mcp add godot --scope project -e GODOT_PATH="PATH TO GODOT" -- node "PATH TO godot-mcp/build/index.js"
   ```

## First prompt

```
Run the project for 30 seconds, read the debug output, and group the errors by cause. Change nothing yet.
```
