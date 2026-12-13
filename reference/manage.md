# list and remove: what's installed in a project

Load when the user asks what the scout installed, or to remove a slot or skill.

## List

```bash
python3 $SCOUT/scripts/install.py --project <PROJECT> --agent <agent> --list
```

Shows every slot (FILLED with its repo, or open with its pick) and every single skill with its reason. Folders with a `.scout-source` that the lockfile doesn't know are listed as enabled by an older scout.

## Remove

```bash
python3 $SCOUT/scripts/install.py --project <PROJECT> --agent <agent> --remove web-motion   # a slot
python3 $SCOUT/scripts/install.py --project <PROJECT> --agent <agent> --remove animate      # a single skill
```

Removing deletes the skill folders and the lockfile entry, and the `.mcp.json` entry in Claude Code. Libraries, plugins and hand-added MCP entries (Codex, Antigravity) are printed for the user to undo. Confirm with the user before removing: the folders are deleted, not moved to the trash. The installer runs the drift check afterwards.
