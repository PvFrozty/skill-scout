#!/usr/bin/env python3
"""Build index.json, the skill database, straight from GitHub. No lasting local clones.

Usage:
  build_index.py                 # rebuild every repo in sources.json
  build_index.py --add OWNER/REPO [--area "what it covers"]   # add a source and rebuild it
  build_index.py --only OWNER/REPO                            # rebuild one repo
  build_index.py --no-scan ...                                # skip the safety scan (not recommended)

For each source repo: shallow, blob-less clone into a temp folder, check out only SKILL.md files,
read their frontmatter, list sibling scripts/assets/templates from the git tree, score the repo with
evaluate.py, tag each skill with a job (slot) when it does a slot's job, run the safety scan (scan.py) and
record its findings on the repo, score each skill into quality.json (quality.py), then delete the temp folder. A repo the scan flags RISK is shown loudly.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from evaluate import score_repo  # noqa: E402
import quality  # noqa: E402
import scan  # noqa: E402

SOURCES = os.path.join(ROOT, "sources.json")
INDEX = os.path.join(ROOT, "index.json")
SLOTS = json.load(open(os.path.join(ROOT, "slots.json")))
MAX_DESC = 300

# Keyword rules: a skill whose name+description matches does that slot's job.
# Checked in order; first match wins. Manual tags in sources.json override these.
JOB_RULES = [
    ("blender-knowledge", r"\bblender\b|\bbpy\b"),
    ("vector-animation", r"\blottie\b"),
    ("reference-rebuild", r"(reference|source) (video|clip|motion).{0,60}(rebuild|recreat|replicat)|motion2code|video-to-superprompt"),
    ("video-review", r"\bwatch(es|ing)? (a |any )?video|frames? and audio from"),
    ("page-capture", r"screen-?record|full-page (capture|screenshot)|record (its|the|a) (own )?page|chrome devtools"),
    ("captions", r"timed captions|captions? (from|for) (a |the )?(voice|audio|video|speech)|subtitles|transcribe (the |a )?(audio|voice|speech)|whisper|字幕"),
    ("video-composition", r"\bmp4\b|render(s|ing)? (a |the )?video|video (as|in|from) code|remotion|hyperframes|\breel\b|showreel|视频"),
    ("web-motion", r"\bgsap\b|scrolltrigger"),
]


def frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    fields, key = {}, None
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if kv:
            key = kv.group(1)
            fields[key] = kv.group(2).strip()
        elif key and line.startswith((" ", "\t")):
            fields[key] += " " + line.strip()
    return {k: v.strip().strip("'\"").lstrip(">|").strip() for k, v in fields.items()}


# Repos that ARE a slot's pick or a losing alternate: every skill in them does that slot's job (hard).
SLOT_REPOS = {}
for _s in SLOTS["slots"]:
    for _r in [_s["pick"]["repo"]] + [x["repo"] for x in _s.get("alternates", [])]:
        SLOT_REPOS[_r.lower()] = _s["id"]
# Repos that are a slot's COMPANION: a different job in the same area, never a rival of the pick.
COMPANION_REPOS = {c["repo"].lower(): _s["id"] for _s in SLOTS["slots"] for c in _s.get("companions", [])}


def job_for(repo, key, name, desc, manual):
    """Return (job, maybe_job). job is hard: one repo per slot is enforced.
    maybe_job is a keyword hint: the skill might do that slot's job; a human decides."""
    if key in manual:
        return manual[key], None
    if repo.lower() in SLOT_REPOS:
        return SLOT_REPOS[repo.lower()], None
    text = f"{name} {desc}".lower()
    for slot, rx in JOB_RULES:
        if re.search(rx, text):
            return None, slot
    return None, None


def index_repo(repo, manual):
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "r")
        git = lambda *c: subprocess.run(["git", *c], cwd=d, check=True, capture_output=True, text=True).stdout
        subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--no-checkout", "--quiet",
                        f"https://github.com/{repo}.git", d], check=True, capture_output=True, text=True)
        files = git("ls-tree", "-r", "--name-only", "HEAD").splitlines()
        skill_files = [f for f in files if f.endswith("/SKILL.md") or f == "SKILL.md"]
        skill_files = [f for f in skill_files if not re.search(r"(^|/)(fixtures?|tests?|examples?)/", f)]
        if not skill_files:
            return [], git("rev-parse", "--short", "HEAD").strip()
        git("sparse-checkout", "set", "--no-cone", *[f"/{f}" for f in skill_files])
        git("checkout", "--quiet")
        sha = git("rev-parse", "--short", "HEAD").strip()
        dirs = {f.rsplit("/", 1)[0] if "/" in f else "." for f in skill_files}
        out = []
        for f in sorted(skill_files):
            path = f.rsplit("/", 1)[0] if "/" in f else "."
            fm = frontmatter(open(os.path.join(d, f), encoding="utf-8", errors="replace").read())
            name = fm.get("name") or os.path.basename(path if path != "." else repo.split("/")[1])
            desc = re.sub(r"\s+", " ", fm.get("description", "(no description)"))
            if len(desc) > MAX_DESC:
                desc = desc[:MAX_DESC].rsplit(" ", 1)[0] + "..."
            prefix = "" if path == "." else path + "/"
            extras = sorted({e for e in ("scripts", "assets", "templates", "references")
                             if any(x.startswith(f"{prefix}{e}/") for x in files)})
            # a parent folder that holds other skills is a bundle, not a skill to copy on its own
            nested = any(o != path and o.startswith(prefix) for o in dirs) if path != "." else len(dirs) > 1
            key = f"{repo}:{path}"
            job, maybe = job_for(repo, key, name, desc, manual)
            row = {"id": key, "repo": repo, "path": path, "name": name, "description": desc,
                   "extras": extras, "bundle": nested, "job": job, "maybe_job": maybe}
            if repo.lower() in COMPANION_REPOS and key not in manual:
                row.update(job=None, maybe_job=None, companion_of=COMPANION_REPOS[repo.lower()])
            out.append(row)
        # a repo that ships the same skill twice (skills/x and plugins/p/skills/x) keeps the shortest path
        seen, deduped = {}, []
        for s in sorted(out, key=lambda s: (s["path"].count("/"), s["path"])):
            if s["name"] in seen and not s["bundle"]:
                continue
            seen[s["name"]] = s
            deduped.append(s)
        return sorted(deduped, key=lambda s: s["path"]), sha


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--add")
    ap.add_argument("--area", default="")
    ap.add_argument("--only")
    ap.add_argument("--no-scan", action="store_true")
    a = ap.parse_args()

    src = json.load(open(SOURCES))
    if a.add:
        if not any(r["repo"].lower() == a.add.lower() for r in src["repos"]):
            src["repos"].append({"repo": a.add, "area": a.area})
            json.dump(src, open(SOURCES, "w"), indent=2, ensure_ascii=False)
        a.only = a.add
    idx = json.load(open(INDEX)) if os.path.exists(INDEX) else {"repos": {}, "skills": []}
    manual = src.get("jobs", {}).get("map", {})
    todo = [r["repo"] for r in src["repos"] if not a.only or r["repo"].lower() == a.only.lower()]

    for repo in todo:
        try:
            skills, sha = index_repo(repo, manual)
            skills = [s for s in skills if s["id"] not in src.get("exclude", {}).get("ids", [])]
        except subprocess.CalledProcessError as e:
            print(f"  {repo}: FAILED ({(e.stderr or '').strip()[:120]})")
            continue
        sc = score_repo(repo)
        old = idx["repos"].get(repo) or {}
        idx["repos"][repo] = {"commit": sha, "score": sc.get("score"), "stars": sc.get("stars"),
                              "pushed": sc.get("pushed"), "license": sc.get("license"),
                              "indexed": dt.date.today().isoformat(), "count": len(skills)}
        if a.no_scan:
            if old.get("safety"):
                idx["repos"][repo]["safety"] = old["safety"]
        else:
            try:
                idx["repos"][repo]["safety"] = safety = scan.scan_repo(repo)
                counts = ", ".join(f"{k} {v}" for k, v in sorted(safety["counts"].items())) or "nothing found"
                print(f"  {repo}: safety {safety['level'].upper()} ({counts})")
                if safety["level"] == "risk":
                    print("  !! RISK: read these before anyone installs from this repo:")
                    for line in scan.describe(scan.applies(safety, ["."]), repo)[1:]:
                        print("  " + line)
            except subprocess.CalledProcessError as e:
                print(f"  {repo}: safety scan FAILED ({(e.stderr or '').strip()[:120]})")
        idx["skills"] = [s for s in idx["skills"] if s["repo"] != repo] + skills
        hard = sum(1 for s in skills if s["job"])
        soft = sum(1 for s in skills if s["maybe_job"])
        print(f"  {repo}: {len(skills)} skills ({hard} slot job, {soft} possible overlap), repo score {sc.get('score')}")

    idx["skills"].sort(key=lambda s: s["id"].lower())
    idx["built"] = dt.date.today().isoformat()
    json.dump(idx, open(INDEX, "w"), indent=1, ensure_ascii=False)
    quality.update([r for r in todo if r in idx["repos"]], idx)
    print(f"index.json: {len(idx['skills'])} skills from {len(idx['repos'])} repos")


if __name__ == "__main__":
    main()
