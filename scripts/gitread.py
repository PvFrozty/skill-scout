#!/usr/bin/env python3
"""Small helpers for reading public GitHub repos with plain git into temporary folders. No gh needed."""
import os
import subprocess

TIMEOUT = 240
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")


class GitError(Exception):
    pass


def git(*args, cwd=None):
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, encoding="utf-8", errors="replace",
                           timeout=TIMEOUT, env=ENV)
    except FileNotFoundError:
        raise GitError("git is not installed")
    except subprocess.TimeoutExpired:
        raise GitError(f"git {args[0]} took longer than {TIMEOUT} seconds")
    if r.returncode:
        lines = [l for l in (r.stderr or r.stdout).strip().splitlines() if l.strip()]
        raise GitError(lines[-1][:200] if lines else f"git {args[0]} failed")
    return r.stdout


def url(repo):
    return f"https://github.com/{repo}.git"


def head(repo):
    """The full commit id of the repo's default branch, without downloading anything."""
    out = git("ls-remote", url(repo), "HEAD").split()
    if not out:
        raise GitError("the repo has no HEAD")
    return out[0]


def clone(repo, dest, history=False):
    """No checkout. history=False: latest commit only. history=True: every commit, files fetched when asked for."""
    how = ["--filter=tree:0"] if history else ["--depth", "1", "--filter=blob:none"]
    git("clone", *how, "--no-checkout", "--quiet", url(repo), dest)
    return dest


def tree(d, ref, path="."):
    """{path inside the skill folder: blob id} at a commit. Links and submodules are left out."""
    args = ["ls-tree", "-r", "-z", ref]
    if path != ".":
        args += ["--", path.rstrip("/") + "/"]
    out, pre = {}, "" if path == "." else path.rstrip("/") + "/"
    for line in git(*args, cwd=d).split("\0"):
        if not line:
            continue
        meta, name = line.split("\t", 1)
        mode, kind, blob = meta.split()
        if kind == "blob" and mode != "120000":
            out[name[len(pre):]] = blob
    return out
