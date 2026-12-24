# check: does the lockfile match what's installed?

Load when the installer's check reports drift, when the hook reports drift, or when the user asks whether the project's skills are in order.

## Run it

```bash
python3 $SCOUT/scripts/check.py --project <PROJECT>             # both .claude and .agents
python3 $SCOUT/scripts/check.py --project <PROJECT> --updates   # also: skills whose own files changed on GitHub
python3 $SCOUT/scripts/check.py --project <PROJECT> --json
```

Exit code 0: in step. 1: drift found. The installer runs it after every install and removal.

## What it reports, and the fix

| Finding | Meaning | Fix |
|---|---|---|
| `missing` | the lockfile lists a skill whose folder is gone | reinstall it, or `--remove` it so the lockfile agrees |
| `untracked` | a folder has `.scout-source` but the lockfile doesn't list it | an older scout or a hand copy: `--remove` it, or reinstall it so it's recorded |
| `commit` | the folder came from a different commit than the lockfile says | someone replaced it by hand: reinstall to record it properly |
| `no-skill-md` | the folder has no SKILL.md, so the agent can't load it | reinstall |
| `slot-skill` | a filled slot names a skill that isn't installed | reinstall the slot, or remove it |
| `mcp` | the lockfile records an MCP server that `.mcp.json` doesn't have (Claude Code) | re-add it, or remove the slot |
| `update` (with `--updates`) | files in the skill's own folder changed on GitHub since it was installed | offer to replace it (below) |
| `unchecked` (with `--updates`) | GitHub couldn't be read, so this is not a "no" | say so; try again with network access |

## Updates

`--updates` asks GitHub directly and needs only `git`. A repo that moved on without touching the skill isn't reported. The result is remembered, so `context.py` shows it in later sessions without network.

To replace a skill, with the user's yes: `install.py --remove <name>`, then install it again (a slot: remove and install the slot, with the same `--optional` skills). The new files are safety-scanned again. If the line says **YOU EDITED**, show the user those files first: replacing the skill deletes their edits.

## Drift

Report drift to the user in plain words and propose the fix. Don't repair it as a side effect of another task, and don't delete anything without their yes.

## The hook (optional)

See [hooks.md](hooks.md) to have the check run by itself after the agent runs an install command.
