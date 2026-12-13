# hooks: run the check automatically (Claude Code and Codex)

Load when the user asks to turn the scout's hook on, off, or for its status.

The hook runs `check.py` after the agent runs a shell command that calls the scout's `install.py`, and puts a one-line result in front of the agent: an ack when the lockfile matches, the drift when it doesn't. It never changes anything. It catches drift from hand edits too, as long as an install command runs afterwards; for everything else run the check by hand.

## Commands

```bash
python3 $SCOUT/scripts/hooks.py status --project <PROJECT>
python3 $SCOUT/scripts/hooks.py on  --project <PROJECT> --agent claude   # or codex
python3 $SCOUT/scripts/hooks.py off --project <PROJECT> --agent claude   # or codex
```

Turning it on writes to the project only, and needs the user's yes first:

| Agent | File | Notes |
|---|---|---|
| Claude Code | `.claude/settings.local.json` | per-person, not committed; the agent loads it in the next session |
| Codex | `.codex/hooks.json` | Codex runs project hooks only in a trusted project, and asks you to trust new hooks (review them with `/hooks`) |
| Antigravity | none | no hook system to wire; the installer's own check covers installs |

The hook entry names this machine's path to `check.py`, so it's per-machine: on another computer, run `hooks.py on` there. Other settings and hooks in those files are kept; `off` removes only the scout's entry.

## Flow

1. No action given: run `status` and pass its output through.
2. `on`: ask first, then run it, report the file it wrote, and say the agent must reload its settings (Claude Code: next session; Codex: trust the hook) before it runs.
3. `off`: run it and confirm in one line.
