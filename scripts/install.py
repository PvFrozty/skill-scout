#!/usr/bin/env python3
"""Install into ONE project folder. Never writes to ~/.claude, ~/.agents, ~/.codex or ~/.gemini.

Usage:
  install.py --project PATH --list
  install.py --project PATH --slot web-motion [--optional skills/gsap-react ...] [--dry-run]
  install.py --project PATH --slot web-motion --use motiondivision/motion [--reason "..."]
  install.py --project PATH --skill "emilkowalski/skills:skills/animate" [--as NAME] [--reason "..."]
  install.py --project PATH --remove web-motion        # a slot
  install.py --project PATH --remove animate           # a single skill
  install.py --project PATH --agent codex ...          # for OpenAI Codex or Google Antigravity

--agent picks the folder the project's agent reads (default: claude):
  claude                  .claude/skills/   MCP servers written to .mcp.json
  codex, antigravity      .agents/skills/   MCP servers printed for you to add (not written)

Writes, all inside PATH (<dir> is .claude or .agents):
  <dir>/skills/<name>/             copied skill folders (+ .scout-source with repo@commit)
  .mcp.json                        MCP server entries (claude only)
  <dir>/scout-stack.json           lockfile: slots filled and single skills, with scores and reasons
After every install or removal it runs check.py and prints whether the lockfile matches the folders.
Libraries and plugins: the command is printed and recorded, not run.

One repo per job is enforced:
  - a filled slot refuses a second repo; using a slot's losing repo needs a catalog override or --reason
  - a single skill whose repo belongs to a slot counts as that slot
  - a single skill that MAY do a filled slot's job needs --reason saying why it is a different job
  - a single skill similar to one already installed from another repo needs --reason
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SLOTS_DOC = json.load(open(os.path.join(ROOT, "slots.json")))
SLOTS = {s["id"]: s for s in SLOTS_DOC["slots"]}
IDX = json.load(open(os.path.join(ROOT, "index.json")))
BY_ID = {s["id"].lower(): s for s in IDX["skills"]}
ALWAYS_ON = {"animate", "impeccable", "design-critique", "hyperframes", "media-use", "skill-scout"}
SIMILAR = 0.16
AGENTS = {"claude": ".claude", "codex": ".agents", "antigravity": ".agents"}
AGENT = "claude"
BASE = ".claude"  # set from --agent in main()


def skills_root(project):
    return os.path.join(project, BASE, "skills")


# ---------- lockfile ----------
def lock_path(p):
    return os.path.join(p, BASE, "scout-stack.json")


def load_lock(p):
    lp = lock_path(p)
    if os.path.exists(lp):
        return json.load(open(lp))
    lock = {"rule": SLOTS_DOC["rule"], "slots": {}, "skills": {}}
    old = os.path.join(p, ".claude", "motion-stack.json")  # lockfile of the earlier motion-scout
    if os.path.exists(old):
        lock["slots"] = json.load(open(old)).get("slots", {})
    return lock


def save_lock(p, lock):
    os.makedirs(os.path.join(p, BASE), exist_ok=True)
    with open(lock_path(p), "w") as f:
        json.dump(lock, f, indent=2)
    old = os.path.join(p, ".claude", "motion-stack.json")
    if os.path.exists(old):
        os.remove(old)


# ---------- fetching ----------
ROOT_STANDARD = ("references", "scripts", "assets", "templates")
ROOT_SKIP = ("node_modules",)


def root_skill_files(dest, run):
    """What to check out for a skill whose SKILL.md is at the top of its repo.

    Not the whole repo (it can be a library monorepo), but SKILL.md, licence files, the standard
    folders, and every other top-level folder that SKILL.md or references/*.md names as a path
    ("tools/x.py", "./starters/"): those are folders the skill's own instructions use."""
    tops = run("git", "ls-tree", "--name-only", "HEAD").stdout.split("\n")
    dirs = set(run("git", "ls-tree", "-d", "--name-only", "HEAD").stdout.split("\n")) - {""}
    run("git", "sparse-checkout", "set", "--no-cone", "/SKILL.md", "/references/")
    run("git", "checkout", "--quiet")
    docs = ["SKILL.md"]
    ref = os.path.join(dest, "references")
    if os.path.isdir(ref):
        docs += [os.path.join("references", n) for n in sorted(os.listdir(ref)) if n.endswith(".md")]
    text = "\n".join(open(os.path.join(dest, f), encoding="utf-8", errors="replace").read() for f in docs)
    named = {d for d in dirs if not d.startswith(".") and d not in ROOT_SKIP
             and re.search(r"(?<![\w.-])(?:\./)?" + re.escape(d) + "/", text)}
    licences = [t for t in tops if re.match(r"(LICEN[CS]E|COPYING|NOTICE)", t, re.I)]
    keep = sorted(set(ROOT_STANDARD) | named)
    return ["/SKILL.md"] + [f"/{t}" for t in licences] + [f"/{d}/" for d in keep]


def fetch(repo, paths, dest):
    url = f"https://github.com/{repo}.git"
    run = lambda *c: subprocess.run(c, cwd=dest, check=True, capture_output=True, text=True)
    subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--no-checkout", "--quiet", url, dest],
                   check=True, capture_output=True, text=True)
    if paths == ["."]:
        run("git", "sparse-checkout", "set", "--no-cone", *root_skill_files(dest, run))
    else:
        run("git", "sparse-checkout", "set", *paths)
    run("git", "checkout", "--quiet")
    return run("git", "rev-parse", "--short", "HEAD").stdout.strip()


def target_name(project, repo, path, want):
    base = want or (repo.split("/")[1] if path == "." else os.path.basename(path.rstrip("/")))
    root = skills_root(project)
    if not want and (base in ALWAYS_ON or os.path.exists(os.path.join(root, base))):
        base = f"{repo.split('/')[0].lower()}-{base}"
    if os.path.exists(os.path.join(root, base)):
        sys.exit(f"refused: {BASE}/skills/{base} already exists. Remove it or pass --as NAME.")
    return base


def copy_skills(project, repo, paths, names, dry):
    if dry:
        return None
    root = skills_root(project)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "r")
        sha = fetch(repo, paths, src)
        os.makedirs(root, exist_ok=True)
        for p, name in zip(paths, names):
            s = os.path.join(src, p)
            if not os.path.exists(os.path.join(s, "SKILL.md")):
                sys.exit(f"refused: {repo}/{p} has no SKILL.md")
            d = os.path.join(root, name)
            shutil.copytree(s, d, ignore=shutil.ignore_patterns(".git"))
            md = os.path.join(d, "SKILL.md")
            text = open(md, encoding="utf-8").read()
            text = re.sub(r"(?m)^name:.*$", f"name: {name}", text, count=1)
            open(md, "w", encoding="utf-8").write(text)
            open(os.path.join(d, ".scout-source"), "w").write(f"{repo}:{p} @ {sha}\n")
    return sha


def mcp_snippet(name, server):
    """The entry to add by hand in Codex (config.toml) or Antigravity (mcp_config.json)."""
    if AGENT == "codex":
        lines = [f"[mcp_servers.{name}]", f"command = {json.dumps(server.get('command', ''))}",
                 f"args = {json.dumps(server.get('args', []))}"]
        if server.get("env"):
            lines.append("env = { " + ", ".join(f"{k} = {json.dumps(v)}" for k, v in server["env"].items()) + " }")
        return "add to ~/.codex/config.toml:\n    " + "\n    ".join(lines)
    return ("add in Antigravity's MCP settings (mcp_config.json):\n    "
            + json.dumps({"mcpServers": {name: server}}))


def write_mcp(project, spec, dry):
    if AGENT != "claude":
        server = json.loads(json.dumps(spec["server"]).replace("{project}", os.path.abspath(project).replace("\\", "/")))
        return mcp_snippet(spec["name"], server)
    p = os.path.join(project, ".mcp.json")
    cfg = json.load(open(p)) if os.path.exists(p) else {"mcpServers": {}}
    if spec["name"] in cfg.setdefault("mcpServers", {}):
        sys.exit(f"refused: .mcp.json already has a server named {spec['name']}")
    server = json.loads(json.dumps(spec["server"]).replace("{project}", os.path.abspath(project).replace("\\", "/")))
    cfg["mcpServers"][spec["name"]] = server
    if not dry:
        with open(p, "w") as f:
            json.dump(cfg, f, indent=2)
    return None


# ---------- slot install ----------
def do_slot(a, lock):
    slot = SLOTS.get(a.slot) or sys.exit(f"unknown slot; slots: {', '.join(SLOTS)}")
    key = a.slot
    if a.slot in lock["slots"]:
        filled = lock["slots"][a.slot]["repo"]
        pair = next((o for o in slot.get("overrides", []) if a.use and o["use"].lower() == a.use.lower()
                     and o.get("alongside", "").lower() == filled.lower()), None)
        if not pair:
            sys.exit(f"refused: slot {a.slot} is already filled by {filled}. "
                     f"One repo per job. --remove {a.slot} first to replace it.")
        if not a.reason:
            cases = "; ".join(o["if"] for o in slot["overrides"] if o.get("alongside", "").lower() == filled.lower())
            sys.exit(f"refused: {a.use} next to {filled} is allowed only when one of these is true: {cases} "
                     f"Pass --reason naming which one, and which output each repo owns.")
        key = f"{a.slot}+{a.use}"
        if key in lock["slots"]:
            sys.exit(f"refused: {a.use} is already installed next to {filled}.")
    pick = slot["pick"]
    override = None
    if a.use and a.use.lower() != pick["repo"].lower():
        override = next((o for o in slot.get("overrides", []) if o["use"].lower() == a.use.lower()), None)
        if not override and not a.reason:
            sys.exit(f"refused: {a.use} is not the evaluated top pick for {a.slot} ({pick['repo']}). "
                     f"Pass --reason with the specific need.")
        alt = next((x for x in slot.get("alternates", []) if x["repo"].lower() == a.use.lower()), {})
        pick = {"repo": a.use, "score": alt.get("score"), "kind": "unlisted" if not alt.get("install") else alt["install"]["type"],
                "install": alt.get("install")}
    reason = a.reason or (override and f"override: {override['if']} {override['reason']}") or pick.get("why")

    entry = {"repo": pick["repo"], "score": pick.get("score"), "reason": reason, "installed": dt.date.today().isoformat()}
    inst = pick.get("install") or {}
    kind = inst.get("type") or pick.get("kind")
    say = []
    if inst.get("skills"):
        paths = list(inst["skills"]) + list(a.optional)
        names = [target_name(a.project, pick["repo"], p, inst.get("as") if p == "." else None) for p in paths]
        entry.update(commit=copy_skills(a.project, pick["repo"], paths, names, a.dry_run), skills=names)
        say.append(f"skills -> {BASE}/skills/{{{', '.join(names)}}}")
    if kind == "mcp":
        manual = write_mcp(a.project, inst, a.dry_run)
        entry["mcp"] = inst["name"]
        if manual:
            entry["mcp_manual"] = True
            say.append(f"MCP server '{inst['name']}': RUN YOURSELF, {manual}")
        else:
            say.append(f"MCP server '{inst['name']}' -> .mcp.json")
        if inst.get("post"):
            say.append(f"RUN YOURSELF: {inst['post']}")
    if kind == "plugin":
        entry["commands"] = inst["commands"]
        say += [f"RUN YOURSELF: {c}" for c in inst["commands"]]
    if pick.get("library"):
        entry["library"] = pick["library"]
        say.append(f"RUN YOURSELF in the project: {pick['library']}")
    if kind == "unlisted":
        say.append(f"{pick['repo']} is not in the catalog: install it by hand; this records the choice")
    report(a, f"slot {a.slot}: {pick['repo']}", say, reason)
    if not a.dry_run:
        lock["slots"][key] = entry


# ---------- single skill install ----------
sys.path.insert(0, HERE)
from search import similarity  # noqa: E402


def do_skill(a, lock):
    s = BY_ID.get(a.skill.lower()) or sys.exit(
        f"not in index.json: {a.skill}. Use search.py, or build_index.py --add OWNER/REPO.")
    if s["bundle"]:
        sys.exit(f"refused: {s['id']} holds other skills; install the ones inside it.")
    problems = []
    if s["job"]:
        slot = SLOTS[s["job"]]
        filled = lock["slots"].get(s["job"])
        if filled and filled["repo"].lower() != s["repo"].lower():
            sys.exit(f"refused: {s['id']} does the job of slot {s['job']}, already filled by {filled['repo']}.")
        if not filled and s["repo"].lower() != slot["pick"]["repo"].lower():
            problems.append(f"its repo lost slot {s['job']} to {slot['pick']['repo']}")
    elif s["maybe_job"] and s["maybe_job"] in lock["slots"]:
        problems.append(f"it may do the job of slot {s['maybe_job']}, filled by {lock['slots'][s['maybe_job']]['repo']}")
    for name, e in lock["skills"].items():
        other = BY_ID.get(e["id"].lower())
        if other and e["repo"].lower() != s["repo"].lower():
            if similarity(s, other) >= SIMILAR:
                problems.append(f"it looks like the same job as installed skill '{name}' ({e['repo']})")
    if problems and not a.reason:
        sys.exit("refused: " + "; ".join(problems) +
                 ". Pass --reason explaining why it is a different job or a specific need.")

    name = target_name(a.project, s["repo"], s["path"], a.as_name)
    sha = copy_skills(a.project, s["repo"], [s["path"]], [name], a.dry_run)
    reason = a.reason or "fits the task"
    say = [f"skill -> {BASE}/skills/{name}"]
    if s["extras"]:
        say.append(f"has {', '.join(s['extras'])}: read them before use")
    report(a, f"skill {s['id']}", say, reason)
    if not a.dry_run:
        today = dt.date.today().isoformat()
        lock["skills"][name] = {"id": s["id"], "repo": s["repo"], "commit": sha, "job": s["job"] or s["maybe_job"],
                                "repo_score": (IDX["repos"].get(s["repo"]) or {}).get("score"),
                                "reason": reason, "installed": today}
        if s["job"] and s["job"] not in lock["slots"]:
            lock["slots"][s["job"]] = {"repo": s["repo"], "reason": f"via single skill {name}: {reason}",
                                       "skills": [name], "installed": today}


# ---------- remove / list ----------
def do_remove(a, lock):
    root = skills_root(a.project)
    if a.remove in lock["slots"]:
        e = lock["slots"].pop(a.remove)
        names = e.get("skills", [])
        if e.get("mcp") and e.get("mcp_manual"):
            print(f"note: remove MCP server {e['mcp']} from your agent's MCP settings yourself")
        elif e.get("mcp"):
            p = os.path.join(a.project, ".mcp.json")
            cfg = json.load(open(p))
            cfg.get("mcpServers", {}).pop(e["mcp"], None)
            with open(p, "w") as f:
                json.dump(cfg, f, indent=2)
            print(f"removed MCP server {e['mcp']}")
        if e.get("library") or e.get("commands"):
            print(f"note: undo yourself: {e.get('library') or e.get('commands')}")
    elif a.remove in lock["skills"]:
        names = [a.remove]
        for sid, e in list(lock["slots"].items()):
            if e.get("skills") == names:
                lock["slots"].pop(sid)
    elif os.path.exists(os.path.join(root, a.remove, ".scout-source")):
        names = [a.remove]  # enabled by the older skill-scout
    else:
        sys.exit(f"{a.remove}: not a filled slot or a scout-installed skill")
    for n in names:
        d = os.path.join(root, n)
        if os.path.isdir(d):
            shutil.rmtree(d)
            print(f"removed {BASE}/skills/{n}")
        lock["skills"].pop(n, None)


def do_list(a, lock):
    print("SLOTS")
    for sid, s in SLOTS.items():
        e = lock["slots"].get(sid)
        print(f"  {sid:22} " + (f"FILLED  {e['repo']}" if e else f"open    (pick: {s['pick']['repo']})"))
    print("SINGLE SKILLS")
    for n, e in lock["skills"].items():
        print(f"  {n:30} {e['id']}  ({e['reason']})")
    root = skills_root(a.project)
    legacy = [n for n in (sorted(os.listdir(root)) if os.path.isdir(root) else [])
              if os.path.exists(os.path.join(root, n, ".scout-source")) and n not in lock["skills"]
              and not any(n in e.get("skills", []) for e in lock["slots"].values())]
    if legacy:
        print("ENABLED BY THE OLDER SKILL-SCOUT (not in lockfile): " + ", ".join(legacy))


def report(a, head, lines, reason):
    print(("DRY RUN " if a.dry_run else "") + head)
    for x in lines:
        print("  " + x)
    print(f"  reason: {reason}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--slot")
    ap.add_argument("--use")
    ap.add_argument("--skill")
    ap.add_argument("--as", dest="as_name")
    ap.add_argument("--reason")
    ap.add_argument("--optional", nargs="*", default=[])
    ap.add_argument("--remove")
    ap.add_argument("--list", "--plan", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--agent", choices=sorted(AGENTS), default="claude",
                    help="which agent the project uses: claude (.claude/skills) or codex/antigravity (.agents/skills)")
    a = ap.parse_args()
    global AGENT, BASE
    AGENT, BASE = a.agent, AGENTS[a.agent]
    a.project = os.path.realpath(os.path.expanduser(a.project))
    home = os.path.realpath(os.path.expanduser("~"))
    globals_ = [os.path.join(home, d) for d in (".claude", ".agents", ".codex", ".gemini")]
    if a.project == home or any(a.project == g or a.project.startswith(g + os.sep) for g in globals_):
        sys.exit("refused: give a project folder, not the home folder or anything inside "
                 "~/.claude, ~/.agents, ~/.codex or ~/.gemini")
    if not os.path.isdir(a.project):
        sys.exit(f"no such folder: {a.project}")
    lock = load_lock(a.project)
    if a.list:
        return do_list(a, lock)
    if a.remove:
        do_remove(a, lock)
    elif a.slot:
        do_slot(a, lock)
    elif a.skill:
        do_skill(a, lock)
    else:
        ap.error("use --list, --slot, --skill or --remove")
    if not a.dry_run:
        save_lock(a.project, lock)
        print(f"  lockfile: {lock_path(a.project)}")
        import check  # the post-install check: does the lockfile match what's on disk?
        print("  " + check.summary(check.run(a.project)))


if __name__ == "__main__":
    main()
