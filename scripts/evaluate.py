#!/usr/bin/env python3
"""Score GitHub repos for a motion-graphics project and pick the top one.

Usage:
  evaluate.py OWNER/REPO [OWNER/REPO ...]          # score and rank
  evaluate.py --json OWNER/REPO ...                 # machine-readable
  evaluate.py --slot video-composition              # score a catalog slot's winner + alternates

Needs the GitHub CLI (`gh`) signed in. Standard library only.

Score (0-100), same weights for every repo so two candidates are comparable:
  popularity  30  log10(stars+1)/5, capped (100k stars = full marks)
  activity    25  days since last push: <=30:25  <=90:18  <=180:10  <=365:4  else 0
  agent-fit   20  ships SKILL.md:20  Claude plugin / MCP server:15  plain library:5
  license     15  permissive:15  copyleft (GPL/AGPL/LGPL):8  missing/custom:3
  releases    10  release in last 365 days:10  any release:5  none:0 (skill repos without releases get 5)
Disqualified: archived, disabled, or a fork.
Results within CLOSE_CALL points are a close call: pick on project fit and write the reason down.
"""
import argparse
import datetime as dt
import json
import math
import os
import subprocess
import sys

CLOSE_CALL = 5
PERMISSIVE = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0", "0BSD", "Unlicense", "Zlib"}
COPYLEFT_PREFIX = ("GPL", "AGPL", "LGPL")
HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(HERE, "..", "slots.json")


def gh_json(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def days_since(iso):
    if not iso:
        return 10**6
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (dt.datetime.now(dt.timezone.utc) - t).days


def is_user_skill(path):
    """A SKILL.md shipped for users: at the root, skills/<name>/, or plugins/<p>/skills/<name>/.
    Contributor-only skills (.agents/, .claude/, fixtures, registries) do not count."""
    parts = path.split("/")
    if parts[-1] != "SKILL.md":
        return False
    if len(parts) == 1:
        return True
    if len(parts) == 3 and parts[0] == "skills":
        return True
    return len(parts) == 5 and parts[0] == "plugins" and parts[2] == "skills"


def agent_fit(full_name, default_branch, meta):
    tree = gh_json(f"repos/{full_name}/git/trees/{default_branch}?recursive=1") or {}
    paths = [t.get("path", "") for t in tree.get("tree", [])]
    skills = sorted({p.rsplit("/", 1)[0] if "/" in p else "." for p in paths if is_user_skill(p)})
    plugin = any(p.endswith(".claude-plugin/plugin.json") for p in paths)
    topics = meta.get("topics") or []
    is_mcp = "mcp" in full_name.lower() or "mcp" in topics or "mcp-server" in topics
    if skills:
        return 20, "skills", skills
    if plugin or is_mcp:
        return 15, "mcp" if is_mcp else "plugin", []
    return 5, "library", []


def score_repo(name):
    meta = gh_json(f"repos/{name}")
    if not meta:
        return {"repo": name, "error": "not found or no access", "score": -1}
    out = {
        "repo": meta["full_name"],
        "stars": meta["stargazers_count"],
        "pushed": meta["pushed_at"][:10],
        "license": (meta.get("license") or {}).get("spdx_id") or "none",
        "description": (meta.get("description") or "")[:100],
    }
    if meta.get("archived") or meta.get("disabled") or meta.get("fork"):
        out.update(score=0, disqualified="archived/disabled/fork")
        return out

    pop = min(30.0, 30 * math.log10(meta["stargazers_count"] + 1) / 5)
    d = days_since(meta["pushed_at"])
    act = 25 if d <= 30 else 18 if d <= 90 else 10 if d <= 180 else 4 if d <= 365 else 0
    lic_id = out["license"]
    lic = 15 if lic_id in PERMISSIVE else 8 if lic_id.startswith(COPYLEFT_PREFIX) else 3
    fit, kind, skills = agent_fit(meta["full_name"], meta["default_branch"], meta)
    rel = gh_json(f"repos/{name}/releases/latest")
    if rel and rel.get("published_at"):
        relpts = 10 if days_since(rel["published_at"]) <= 365 else 5
    else:
        relpts = 5 if kind == "skills" else 0  # skill packs rarely tag releases

    out.update(
        kind=kind,
        skills=skills,
        parts={"popularity": round(pop, 1), "activity": act, "agent_fit": fit, "license": lic, "releases": relpts},
        score=round(pop + act + fit + lic + relpts, 1),
    )
    return out


def verdict(rows):
    ok = [r for r in rows if r.get("score", -1) > 0]
    if not ok:
        return "No usable candidate."
    ok.sort(key=lambda r: r["score"], reverse=True)
    top = ok[0]
    if len(ok) == 1:
        return f"Only candidate: {top['repo']} ({top['score']})."
    gap = top["score"] - ok[1]["score"]
    if gap < CLOSE_CALL:
        return (f"CLOSE CALL: {top['repo']} {top['score']} vs {ok[1]['repo']} {ok[1]['score']} "
                f"(gap {gap:.1f} < {CLOSE_CALL}). Choose on project fit and record the reason.")
    return f"TOP: {top['repo']} ({top['score']}), {gap:.1f} points ahead of {ok[1]['repo']}. Use only the top one."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repos", nargs="*")
    ap.add_argument("--slot", help="score a catalog slot's winner and alternates")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    repos = list(a.repos)
    if a.slot:
        cat = json.load(open(CATALOG))
        slot = next((s for s in cat["slots"] if s["id"] == a.slot), None)
        if not slot:
            sys.exit(f"unknown slot {a.slot}; slots: {', '.join(s['id'] for s in cat['slots'])}")
        repos = [slot["pick"]["repo"]] + [x["repo"] for x in slot.get("alternates", [])] + repos
    if not repos:
        ap.error("give repos or --slot")

    rows = sorted((score_repo(r) for r in repos), key=lambda r: r.get("score", -1), reverse=True)
    if a.json:
        print(json.dumps({"rows": rows, "verdict": verdict(rows)}, indent=2))
        return
    print(f"{'score':>6}  {'stars':>7}  {'pushed':10}  {'license':12}  {'kind':8}  repo")
    for r in rows:
        if "error" in r:
            print(f"{'-':>6}  {'-':>7}  {'-':10}  {'-':12}  {'-':8}  {r['repo']}  ({r['error']})")
            continue
        print(f"{r['score']:>6}  {r['stars']:>7}  {r['pushed']:10}  {r['license']:12}  "
              f"{r.get('kind', '-'):8}  {r['repo']}" + (f"  [{r['disqualified']}]" if r.get("disqualified") else ""))
    print("\n" + verdict(rows))


if __name__ == "__main__":
    main()
