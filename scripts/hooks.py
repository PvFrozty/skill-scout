#!/usr/bin/env python3
"""Turn the scout's drift-check hook on or off for one project (Claude Code, Codex).

Usage:
  hooks.py status --project PATH
  hooks.py on  --project PATH --agent claude|codex [--dry-run]
  hooks.py off --project PATH --agent claude|codex

The hook is a PostToolUse entry on shell commands that runs `check.py --hook`. It writes only inside
the project:
  claude   .claude/settings.local.json   (per person, not committed)
  codex    .codex/hooks.json             (Codex runs it only in a trusted project, after you trust the hook)
Antigravity has no hooks; the installer's own check covers it. Other settings and hooks in those files
are kept; `off` removes only the scout's entry. A file that isn't valid JSON is left alone.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
CHECK = os.path.join(HERE, "check.py")
FILES = {"claude": os.path.join(".claude", "settings.local.json"), "codex": os.path.join(".codex", "hooks.json")}
MARK = "check.py\" --hook"


def entry():
    return {"matcher": "Bash", "hooks": [{"type": "command", "command": f"python3 \"{CHECK}\" --hook", "timeout": 30}]}


def is_ours(group):
    return any(MARK in (h.get("command") or "") for h in group.get("hooks", []))


def load(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path) as f:
            return json.load(f)
    except ValueError:
        sys.exit(f"refused: {path} is not valid JSON; fix it by hand first. Nothing was changed.")


def save(path, cfg):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")


def state(project, agent):
    path = os.path.join(project, FILES[agent])
    if not os.path.exists(path):
        return "off", path
    try:
        cfg = json.load(open(path))
    except ValueError:
        return "unreadable (not valid JSON)", path
    groups = (cfg.get("hooks") or {}).get("PostToolUse") or []
    ours = [g for g in groups if is_ours(g)]
    if not ours:
        return "off", path
    stale = [h["command"] for g in ours for h in g["hooks"] if MARK in h.get("command", "") and CHECK not in h["command"]]
    return ("on, but it points at another copy of the scout: " + stale[0]) if stale else "on", path


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=["status", "on", "off"], nargs="?", default="status")
    ap.add_argument("--project", default=".")
    ap.add_argument("--agent", choices=["claude", "codex", "antigravity"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    project = os.path.realpath(os.path.expanduser(a.project))
    home = os.path.realpath(os.path.expanduser("~"))
    if not os.path.isdir(project):
        sys.exit(f"no such folder: {project}")
    if project == home or any(project == os.path.join(home, d) or project.startswith(os.path.join(home, d) + os.sep)
                              for d in (".claude", ".agents", ".codex", ".gemini")):
        sys.exit("refused: give a project folder, not the home folder or a global agent folder")

    if a.action == "status":
        for agent in FILES:
            s, path = state(project, agent)
            print(f"  {agent:8} {s:6}  {os.path.relpath(path, project)}")
        print("  antigravity  no hook system: the installer's own check covers installs")
        return 0
    if not a.agent:
        sys.exit("pass --agent claude or --agent codex")
    if a.agent == "antigravity":
        print("Antigravity has no hooks to wire. install.py runs the check after every install and removal;"
              " run check.py by hand for anything else.")
        return 0

    path = os.path.join(project, FILES[a.agent])
    cfg = load(path)
    groups = cfg.setdefault("hooks", {}).setdefault("PostToolUse", [])
    kept = [g for g in groups if not is_ours(g)]
    if a.action == "on":
        kept.append(entry())
    cfg["hooks"]["PostToolUse"] = kept
    if not kept:
        del cfg["hooks"]["PostToolUse"]
        if not cfg["hooks"]:
            del cfg["hooks"]
    rel = os.path.relpath(path, project)
    if a.dry_run:
        print(f"DRY RUN would write {rel}:\n" + json.dumps(cfg, indent=2))
        return 0
    if a.action == "off" and not os.path.exists(path):
        print(f"already off: no {rel}")
        return 0
    if not cfg and a.action == "off":
        os.remove(path)  # nothing else was in it
    else:
        save(path, cfg)
    if a.action == "on":
        after = {"claude": "Claude Code loads it in the next session.",
                 "codex": "Codex runs project hooks only in a trusted project; review and trust it with /hooks."}[a.agent]
        print(f"hook on: {rel} runs check.py after scout install commands. {after}")
    else:
        print(f"hook off: removed the scout's entry from {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
