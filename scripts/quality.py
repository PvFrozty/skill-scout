#!/usr/bin/env python3
"""Score each skill 0-100 on its own files, so a thin skill in a famous repo doesn't ride on the stars.

Usage:
  quality.py --skill OWNER/REPO:path     # one skill's score, part by part
  quality.py --repo OWNER/REPO           # re-score one repo's skills (git, temporary clone)
  quality.py --all                       # re-score the whole catalogue (a few minutes)
  quality.py --worst 20                  # the lowest-scoring skills

Scores go to quality.json, apart from index.json. build_index.py re-scores a repo when it rebuilds it.

Parts:
  when     20  the description says what it does and when to use it
  depth    25  enough instructions to work from (400-3,500 words is full marks; very long loses a little)
  concrete 25  code, steps, examples, and checks or common mistakes
  support  10  references, scripts, templates or assets beside it
  links    10  the files it points to exist
  safety   10  the recorded safety scan of its own folder
It measures how well a skill is put together, not whether its advice is right: read close calls side by side.
Standard library only.
"""
import argparse
import datetime as dt
import json
import os
import posixpath
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gitread  # noqa: E402

FILE = os.path.join(ROOT, "quality.json")
INDEX = os.path.join(ROOT, "index.json")
FULL = {"when": 20, "depth": 25, "concrete": 25, "support": 10, "links": 10, "safety": 10}


def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"about": "Per-skill scores, made by scripts/quality.py. Parts: " + ", ".join(f"{k} {v}" for k, v in FULL.items()),
                "repos": {}, "skills": {}}


def scores():
    return {k: v["score"] for k, v in load()["skills"].items()}


def split(text):
    """(description, body). Reads folded and plain YAML descriptions without a YAML library."""
    text = text.replace("\r\n", "\n").lstrip("\ufeff")
    m = re.match(r"^---\s*\n(.*?)\n---[ \t]*(?:\n|$)(.*)", text, re.S)
    if not m:
        return "", text
    d = re.search(r"(?ms)^description:[ \t]*(.*?)(?=^[A-Za-z0-9_-]+:|\Z)", m.group(1))
    desc = re.sub(r"\s+", " ", d.group(1)).strip().lstrip(">|-+").strip().strip("'\"") if d else ""
    return desc, m.group(2)


def word_count(text):
    cjk = len(re.findall(r"[\u3040-\u30ff\u4e00-\u9fff]", text))
    return len(re.findall(r"[A-Za-z0-9][\w'’-]*", text)) + cjk // 2


def broken_links(body, files):
    """Markdown links and `references/x.md` style paths inside the folder that aren't there."""
    prose = re.sub(r"(?ms)^```.*?^```", "", body)
    named = set(re.findall(r"\]\((?!https?:|mailto:|#|/|<)([^)\s#]+)", prose))
    named |= set(re.findall(r"`((?:\./)?(?:references|scripts|assets|templates)/[\w./-]+\.\w+)`", prose))
    dirs = {posixpath.dirname(f) for f in files}
    dirs |= {d[:i] for d in dirs for i in range(len(d)) if d[i] == "/"}
    out = []
    for n in sorted(named):
        p = posixpath.normpath(n)
        if p.startswith("..") or re.search(r"[<>{}*$]", p) or "." not in posixpath.basename(p) and p not in dirs:
            continue      # outside the folder, a placeholder, or not a file path
        if p not in files and p not in dirs:
            out.append(n)
    return out


def score_text(text, files, safety="clean"):
    """files: every path in the skill's folder, relative to it. Returns {score, parts, broken?}."""
    desc, body = split(text)
    n, low = word_count(body), body.lower()
    when = (7 if len(desc) >= 60 or word_count(desc) >= 15 else 3 if desc else 0)
    when += 8 if re.search(r"\b(use (this |it )?(skill )?(when|for|to|if|after|before|whenever|at)|when (the user|you|asked|working|building|creating)|"
                           r"triggers?|whenever)\b|当|适用|使用|用于", desc, re.I) else 0
    when += 5 if len(desc) >= 140 or word_count(desc) >= 35 else 2 if len(desc) >= 90 else 0

    depth = 2 if n < 60 else 8 if n < 150 else 14 if n < 250 else 20 if n < 400 else 25 if n <= 3500 else 21 if n <= 6000 else 15
    refs = [f for f in files if f.lower().endswith(".md") and f != "SKILL.md"]
    if n >= 60 and refs:
        depth = min(25, depth + 5)     # a short SKILL.md that loads detail when needed

    concrete = 8 if re.search(r"(?m)^\s*```", body) else 4 if len(re.findall(r"`[^`\n]+`", body)) >= 5 else 0
    concrete += 7 if len(re.findall(r"(?m)^\s*(?:\d+[.)]|- \[[ x]\])\s", body)) >= 3 \
        or len(re.findall(r"(?mi)^#+\s*(?:step|phase|\d+)", body)) >= 2 else 0
    concrete += 5 if re.search(r"\bexamples?\b|e\.g\.|for instance|示例|例如", low) or re.search(r"(?m)^\s*\|.*\|\s*$", body) else 0
    concrete += 5 if re.search(r"\b(verify|validate|check(list|s)?|test(s|ing)?|pitfalls?|common (mistakes|issues|errors)|"
                               r"troubleshoot\w*|avoid|never|don['’]t|do not)\b|检查|避免", low) else 0

    has = lambda d: any(f.startswith(d + "/") for f in files)
    support = min(10, 5 * bool(refs) + 4 * has("scripts") + 3 * (has("assets") or has("templates")) + 3 * has("examples"))
    broken = broken_links(body, set(files))
    parts = {"when": when, "depth": depth, "concrete": concrete, "support": support,
             "links": max(0, 10 - 4 * len(broken)), "safety": {"clean": 10, "caution": 7, "risk": 0}.get(safety, 5)}
    out = {"score": sum(parts.values()), "parts": parts}
    if broken:
        out["broken"] = broken[:5]
    return out


def score_repo_skills(repo, skills, safety=None):
    """Clone once, score each indexed skill at the repo's latest commit. Returns (commit, {id: result}, [ids gone])."""
    import scan
    with tempfile.TemporaryDirectory() as tmp:
        d = gitread.clone(repo, os.path.join(tmp, "r"))
        sha = gitread.git("rev-parse", "HEAD", cwd=d).strip()
        every = gitread.tree(d, "HEAD")
        want = {s["id"]: "SKILL.md" if s["path"] == "." else f"{s['path']}/SKILL.md" for s in skills}
        gone = [i for i, f in want.items() if f not in every]
        here = {i: f for i, f in want.items() if f in every}
        out = {}
        if here:
            # Patterns go through stdin: a big repo's list is longer than a Windows command line allows.
            import subprocess
            pat = "".join("/" + re.sub(r"([\\*?\[\]!#])", r"\\\1", f) + "\n" for f in here.values())
            subprocess.run(["git", "sparse-checkout", "set", "--no-cone", "--stdin"], cwd=d, input=pat, text=True,
                           encoding="utf-8", check=True, capture_output=True, env=gitread.ENV)
            gitread.git("checkout", "--quiet", cwd=d)
        for s in skills:
            if s["id"] not in here:
                continue
            pre = "" if s["path"] == "." else s["path"].rstrip("/") + "/"
            with open(os.path.join(d, *here[s["id"]].split("/")), encoding="utf-8", errors="replace") as f:
                text = f.read()
            view = scan.applies(safety, [s["path"]])
            out[s["id"]] = score_text(text, [f[len(pre):] for f in every if f.startswith(pre)], view["level"] if view else None)
        return sha[:7], out, gone


def update(repos, idx, quiet=False):
    """Re-score these repos into quality.json. Returns the repos that failed."""
    data, failed = load(), []

    def work(repo):
        try:
            return repo, score_repo_skills(repo, [s for s in idx["skills"] if s["repo"] == repo],
                                           (idx["repos"].get(repo) or {}).get("safety")), None
        except Exception as e:  # one unreadable repo must not lose the others
            return repo, None, str(e)

    with ThreadPoolExecutor(6) as ex:
        for repo, res, err in ex.map(work, repos):
            if err:
                failed.append(repo)
                print(f"  {repo}: NOT SCORED ({err})")
                continue
            sha, got, gone = res
            data["skills"] = {k: v for k, v in data["skills"].items() if k.rsplit(":", 1)[0] != repo}
            data["skills"].update(got)
            data["repos"][repo] = {"commit": sha, "scored": dt.date.today().isoformat(), **({"gone": gone} if gone else {})}
            if not quiet:
                vals = sorted(v["score"] for v in got.values())
                print(f"  {repo}: {len(got)} scored" + (f", middle {vals[len(vals) // 2]}, {vals[0]}-{vals[-1]}" if vals else "")
                      + (f", {len(gone)} no longer in the repo" if gone else ""))
    data["repos"] = {r: v for r, v in data["repos"].items() if r in idx["repos"]}
    data["skills"] = dict(sorted(((k, v) for k, v in data["skills"].items() if k.rsplit(":", 1)[0] in idx["repos"]),
                                 key=lambda x: x[0].lower()))
    write(data)
    return failed


def write(data):
    """One skill per line: readable diffs without a huge file."""
    j = lambda x: json.dumps(x, ensure_ascii=False)
    block = lambda d: ",\n".join(f"  {j(k)}: {j(v)}" for k, v in d.items())
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{{\n \"about\": {j(data['about'])},\n \"repos\": {{\n{block(data['repos'])}\n }},\n"
                f" \"skills\": {{\n{block(data['skills'])}\n }}\n}}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skill")
    ap.add_argument("--repo")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--worst", type=int)
    a = ap.parse_args()
    if a.skill:
        hit = next(((k, v) for k, v in load()["skills"].items() if k.lower() == a.skill.lower()), None)
        if not hit:
            sys.exit(f"no score for {a.skill}. Score its repo with: quality.py --repo {a.skill.split(':')[0]}")
        print(f"{hit[0]}: {hit[1]['score']}/100")
        for k, v in hit[1]["parts"].items():
            print(f"  {k:9} {v:>2} of {FULL[k]}")
        if hit[1].get("broken"):
            print("  points to files that aren't there: " + ", ".join(hit[1]["broken"]))
        return 0
    if a.worst:
        for k, v in sorted(load()["skills"].items(), key=lambda x: x[1]["score"])[:a.worst]:
            print(f"{v['score']:>3}  {k}")
        return 0
    with open(INDEX, encoding="utf-8") as f:
        idx = json.load(f)
    repos = sorted(idx["repos"]) if a.all else [r for r in idx["repos"] if a.repo and r.lower() == a.repo.lower()]
    if not repos:
        ap.error("give --skill, --repo (one in the catalogue), --all or --worst N")
    failed = update(repos, idx)
    print(f"quality.json: {len(load()['skills'])} skills scored" + (f"; {len(failed)} repo(s) failed: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
