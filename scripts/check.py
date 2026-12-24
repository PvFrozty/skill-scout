#!/usr/bin/env python3
"""Check that a project's scout lockfile matches the skills actually installed. Changes nothing.

Usage:
  check.py --project PATH              # both .claude and .agents; exit 0 in step, 1 drift
  check.py --project PATH --updates    # also ask GitHub whether each installed skill's own files changed
  check.py --project PATH --json
  check.py --hook                      # as a Claude Code or Codex PostToolUse hook (JSON on stdin)

Finds: missing (in the lockfile, folder gone), untracked (folder with .scout-source the lockfile doesn't
list), commit (folder from another commit than recorded), no-skill-md, slot-skill (a filled slot names a
skill that isn't there), mcp (recorded server missing from .mcp.json). With --updates
(updates.py, needs git and network): update, and unchecked when GitHub couldn't be read.

As a hook it runs only after a shell command that calls the scout's install.py, finds the project from
that command's --project (or the hook's cwd), and returns one line to the agent through
hookSpecificOutput.additionalContext, which Claude Code and Codex both read. Exit code is always 0.
"""
import argparse
import json
import os
import shlex
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import state  # noqa: E402

BASES = (".claude", ".agents")


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def source_of(folder):
    """`.scout-source` holds 'OWNER/REPO:path @ sha'."""
    try:
        text = open(os.path.join(folder, ".scout-source")).read().strip()
    except OSError:
        return None
    ref, _, sha = text.partition(" @ ")
    return {"ref": ref, "repo": ref.split(":")[0], "commit": sha.strip() or None}


def installed(project):
    """Every skill folder the scout copied: [{name, base, id, repo, path, commit, folder}]."""
    out = []
    for base in BASES:
        root = os.path.join(project, base, "skills")
        for n in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            src = source_of(os.path.join(root, n))
            if src and ":" in src["ref"]:
                out.append({"name": n, "base": base, "id": src["ref"], "repo": src["repo"], "path": src["ref"].split(":", 1)[1],
                            "commit": src["commit"], "folder": os.path.join(root, n)})
    return out


def live_updates(projects):
    """{project: {"checked": date, "findings": [...]}} from GitHub, remembered so context.py can show it offline."""
    import updates
    skills = {p: installed(p) for p in projects}
    got = updates.check([((p, s["base"], s["name"]), s["repo"], s["path"], s["commit"], s["folder"])
                         for p, ss in skills.items() for s in ss])
    out = {}
    for p, ss in skills.items():
        found = []
        for s in ss:
            r = got[(p, s["base"], s["name"])]
            if r["status"] != "current":
                found.append({"kind": "unchecked" if r["status"] == "unchecked" else "update",
                              "where": f"{s['base']}/skills/{s['name']}", "detail": f"{s['repo']}: {updates.describe(r)}", "id": s["id"], "commit": s["commit"]})
        out[p] = {"checked": state.today(), "findings": found}
        if ss:
            state.remember(p, out[p])
    return out


def last_updates(project):
    """The remembered update check, without skills removed or replaced since. None if never checked."""
    last = (state.projects().get(project) or {}).get("updates")
    if not last:
        return None
    now = {(f"{s['base']}/skills/{s['name']}", s["commit"]) for s in installed(project)}
    return {**last, "findings": [f for f in last["findings"] if (f["where"], f.get("commit")) in now]}


def check_base(project, base):
    found = []
    root = os.path.join(project, base, "skills")
    lock_path = os.path.join(project, base, "scout-stack.json")
    lock = load(lock_path) if os.path.exists(lock_path) else None
    if os.path.exists(lock_path) and lock is None:
        return [{"kind": "lockfile", "where": f"{base}/scout-stack.json", "detail": "not valid JSON"}], 0
    lock = lock or {"slots": {}, "skills": {}}
    on_disk = {}
    if os.path.isdir(root):
        for n in sorted(os.listdir(root)):
            d = os.path.join(root, n)
            if os.path.isdir(d):
                on_disk[n] = d

    # every skill the lockfile knows: single skills plus the skills each slot copied
    expected = {}
    for name, e in (lock.get("skills") or {}).items():
        expected[name] = {"repo": e.get("repo"), "commit": e.get("commit"), "from": "skill", "installed": e.get("installed")}
    for sid, e in (lock.get("slots") or {}).items():
        for name in e.get("skills") or []:
            expected.setdefault(name, {"repo": e.get("repo"), "commit": e.get("commit"), "from": f"slot {sid}",
                                       "installed": e.get("installed")})
            if name not in on_disk:
                found.append({"kind": "slot-skill", "where": f"{base}/skills/{name}",
                              "detail": f"slot {sid} ({e.get('repo')}) lists it, but the folder is gone"})
        if e.get("mcp") and not e.get("mcp_manual") and base == ".claude":
            cfg = load(os.path.join(project, ".mcp.json")) or {}
            if e["mcp"] not in (cfg.get("mcpServers") or {}):
                found.append({"kind": "mcp", "where": ".mcp.json",
                              "detail": f"slot {sid} recorded MCP server '{e['mcp']}', but .mcp.json doesn't have it"})

    for name, e in expected.items():
        d = on_disk.get(name)
        if not d:
            if e["from"] == "skill":
                found.append({"kind": "missing", "where": f"{base}/skills/{name}",
                              "detail": f"in the lockfile ({e['repo']}), but the folder is gone"})
            continue
        if not os.path.exists(os.path.join(d, "SKILL.md")):
            found.append({"kind": "no-skill-md", "where": f"{base}/skills/{name}", "detail": "no SKILL.md, so the agent can't load it"})
        src = source_of(d)
        if src and e.get("commit") and src["commit"] and src["commit"] != e["commit"]:
            found.append({"kind": "commit", "where": f"{base}/skills/{name}",
                          "detail": f"folder is from {src['commit']}, the lockfile says {e['commit']}"})

    for name, d in on_disk.items():
        if name not in expected and source_of(d):
            found.append({"kind": "untracked", "where": f"{base}/skills/{name}",
                          "detail": f"copied by the scout ({source_of(d)['ref']}) but not in {base}/scout-stack.json"})
    return found, len(expected)


def run(project, updates=False):
    findings, counted, bases = [], 0, []
    for base in BASES:
        if os.path.isdir(os.path.join(project, base, "skills")) or os.path.exists(os.path.join(project, base, "scout-stack.json")):
            bases.append(base)
            f, n = check_base(project, base)
            findings += f
            counted += n
    if updates:
        findings += live_updates([project])[project]["findings"]
    return {"project": project, "checked": bases, "skills": counted, "findings": findings,
            "updates_checked": bool(updates),
            "drift": any(x["kind"] not in ("update", "unchecked") for x in findings)}


def summary(r):
    if not r["checked"]:
        return "skill-scout check: no .claude/skills or .agents/skills in this project yet."
    drift = [x for x in r["findings"] if x["kind"] not in ("update", "unchecked")]
    unread = [x for x in r["findings"] if x["kind"] == "unchecked"]
    upd = [x for x in r["findings"] if x["kind"] == "update"]
    if not drift:
        line = f"skill-scout check: lockfile matches the {r['skills']} installed skill(s) in {', '.join(r['checked'])}."
    else:
        line = (f"skill-scout check: DRIFT in {r['project']}: "
                + "; ".join(f"{x['kind']} {x['where']}: {x['detail']}" for x in drift)
                + ". See reference/check.md for the fix; don't delete anything without the user's yes.")
    if upd:
        line += "\nUPDATES AVAILABLE:\n" + "\n".join(f"  {x['where']}  {x['detail']}" for x in upd)
    if unread:
        line += "\nCOULDN'T CHECK (so an update may be missing here):\n" + "\n".join(f"  {x['where']}  {x['detail']}" for x in unread)
    if r.get("updates_checked") and not upd and not unread:
        line += "\nNo updates: none of these skills' own files have changed on GitHub."
    return line


# ---------- hook mode ----------
def project_from_command(command, cwd):
    try:
        parts = shlex.split(command)
    except ValueError:
        parts = command.split()
    for i, p in enumerate(parts):
        if p == "--project" and i + 1 < len(parts):
            return os.path.realpath(os.path.join(cwd, os.path.expanduser(parts[i + 1])))
        if p.startswith("--project="):
            return os.path.realpath(os.path.join(cwd, os.path.expanduser(p.split("=", 1)[1])))
    return os.path.realpath(cwd)


def hook():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    tool_input = data.get("tool_input") or {}
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if isinstance(command, list):
        command = " ".join(command)
    if not command or "--dry-run" in command:
        return 0
    cwd = data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    project = project_from_command(command, cwd)
    if not os.path.isdir(project):
        return 0
    named = "install.py" in command and ("skill-scout" in command or "SCOUT" in command)
    # A command that hides the path in a shell variable ($I --slot ...) still counts if it just wrote a lockfile.
    fresh = any(time.time() - os.path.getmtime(p) < 120 for p in
                (os.path.join(project, b, "scout-stack.json") for b in BASES) if os.path.exists(p))
    if not (named or (fresh and ("--slot" in command or "--skill" in command or "--remove" in command))):
        return 0
    print(json.dumps({"hookSpecificOutput": {"hookEventName": data.get("hook_event_name") or "PostToolUse",
                                             "additionalContext": summary(run(project))}}))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--project", default=".")
    ap.add_argument("--updates", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--hook", action="store_true", help="read a PostToolUse event on stdin (Claude Code, Codex)")
    a = ap.parse_args()
    if a.hook:
        return hook()
    project = os.path.realpath(os.path.expanduser(a.project))
    if not os.path.isdir(project):
        sys.exit(f"no such folder: {project}")
    r = run(project, a.updates)
    if installed(project):
        state.remember(project)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print(summary(r))
    return 1 if r["drift"] else 0


if __name__ == "__main__":
    sys.exit(main())
