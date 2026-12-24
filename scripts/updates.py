#!/usr/bin/env python3
"""Has a skill's own folder changed on GitHub since it was installed? Reads only; used by check.py --updates.

A repo moving on doesn't mean your skill changed, so this compares the skill's own files between the commit
it was installed from and the repo's latest one. It asks GitHub, not the saved catalogue, and needs only git.
Each result has a status:
  current     nothing in the skill's folder changed (its repo may have)
  update      files changed, were added or were removed
  gone        the folder was moved or removed in the repo
  unchecked   GitHub couldn't be read: not the same as "no update"
"edited" lists files changed on this computer since the install: replacing the skill would lose those edits.
"""
import hashlib
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gitread  # noqa: E402


def blob_ids(data):
    """git's id for this content, as it is and with Windows line endings undone."""
    return {hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest() for d in (data, data.replace(b"\r\n", b"\n"))}


def local_files(folder):
    out = {}
    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules")]
        for f in files:
            rel = os.path.relpath(os.path.join(base, f), folder).replace(os.sep, "/")
            if rel not in (".scout-source", ".DS_Store"):
                out[rel] = os.path.join(base, f)
    return out


def bytes_of(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return b""


def same(local, blob, rel, d):
    data = bytes_of(local)
    if blob in blob_ids(data):
        return True
    if rel != "SKILL.md":
        return False
    # The installer rewrites the first name: line, so SKILL.md is compared without it.
    strip = lambda t: re.sub(r"(?m)^name:.*$", "", t.replace("\r\n", "\n"), count=1).strip()
    return strip(gitread.git("cat-file", "blob", blob, cwd=d)) == strip(data.decode("utf-8", errors="replace"))


def compare(d, path, commit, folder):
    try:
        old_ref = gitread.git("rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}", cwd=d).strip() if commit else None
    except gitread.GitError:
        old_ref = None          # history was rewritten, or the commit was never recorded
    new, local = gitread.tree(d, "HEAD", path), local_files(folder)
    old = gitread.tree(d, old_ref, path) if old_ref else None
    if path == ".":
        # A top-level skill is installed without the rest of its repo: compare only what was copied.
        tops = {f.split("/")[0] for f in local}
        new = {f: b for f, b in new.items() if f.split("/")[0] in tops}
        old = old and {f: b for f, b in old.items() if f.split("/")[0] in tops}
    out = {"since": commit if old is not None else None}
    if old is None:
        edited, changed = [], sorted(f for f in new if f in local and not same(local[f], new[f], f, d))
        added, removed = sorted(set(new) - set(local)), []
        out["note"] = "its install commit isn't in the repo any more, so your copy was compared with the latest one"
    else:
        edited = sorted(f for f in old if f in local and not same(local[f], old[f], f, d))
        changed = sorted(f for f in new if f in old and new[f] != old[f])
        added, removed = sorted(set(new) - set(old)), sorted(set(old) - set(new))
    if "SKILL.md" not in new:
        return {**out, "status": "gone", "edited": edited}
    status = "update" if changed or added or removed else "current"
    return {**out, "status": status, "changed": changed, "added": added, "removed": removed, "edited": edited}


def check_repo(repo, items):
    """items: [(key, path, commit, folder)] from one repo. Returns {key: result}."""
    try:
        latest = gitread.head(repo)
        if all(c and len(c) >= 7 and latest.startswith(c) for _, _, c, _ in items):
            return {k: {"status": "current", "latest": latest[:7]} for k, *_ in items}
        with tempfile.TemporaryDirectory() as tmp:
            d = gitread.clone(repo, os.path.join(tmp, "r"), history=True)
            head = gitread.git("log", "-1", "--format=%H %cs", "HEAD", cwd=d).split()
            out = {}
            for key, path, commit, folder in items:
                try:
                    r = compare(d, path, commit, folder)
                except gitread.GitError as e:
                    r = {"status": "unchecked", "error": str(e)}
                out[key] = {**r, "latest": head[0][:7], "latest_date": head[1]}
            return out
    except (gitread.GitError, OSError) as e:
        return {k: {"status": "unchecked", "error": str(e)} for k, *_ in items}


def check(items):
    """items: [(key, repo, path, commit, folder)]. Each repo is read once, however many projects use it."""
    by_repo = {}
    for key, repo, path, commit, folder in items:
        by_repo.setdefault(repo, []).append((key, path, commit, folder))
    out = {}
    with ThreadPoolExecutor(6) as ex:
        for res in ex.map(lambda kv: check_repo(*kv), by_repo.items()):
            out.update(res)
    return out


def describe(r):
    """One line for a person."""
    if r["status"] == "gone":
        line = f"moved or removed in its repo (latest {r['latest']}, {r['latest_date']})"
    elif r["status"] == "unchecked":
        return f"couldn't be checked: {r['error']}"
    else:
        bits = [f"{len(r[k])} file{'s' if len(r[k]) > 1 else ''} {k}" for k in ("changed", "added", "removed") if r.get(k)]
        first = (r.get("changed") or r.get("added") or r.get("removed") or [""])
        lead = "SKILL.md" if "SKILL.md" in first else first[0]
        line = (f"{', '.join(bits)} (e.g. {lead})" + (f", since {r['since']}" if r.get("since") else "")
                + f"; latest {r['latest']}, {r['latest_date']}")
    if r.get("note"):
        line += f"; {r['note']}"
    if r.get("edited"):
        line += f"; YOU EDITED {', '.join(r['edited'][:3])}: replacing it would lose that"
    return line
