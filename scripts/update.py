#!/usr/bin/env python3
"""Update skill-scout itself to the latest version on GitHub.

Usage:
  update.py --check          # is there a newer version? (fetches, changes nothing)
  update.py                  # update to the latest (fast-forward only)
  update.py --stash          # put local edits aside first (git stash, recoverable), then update

Works on the folder this script lives in, following links, so one update reaches every agent that links
to the same copy. Needs git and network access. It never deletes local work:
  - local edits (for example a rebuilt index.json): refused, listed, unless --stash, which keeps them in
    `git stash list` so they can be brought back with `git stash pop`
  - local commits not on GitHub: refused; push them or rebase first
  - not a git checkout (copied or unzipped): says how to reinstall with git clone
This is not `refresh`: refresh rebuilds the skill database from its source repos; update fetches the
scout's own latest code, playbooks and published database.
"""
import argparse
import datetime as dt
import os
import subprocess
import sys

SCOUT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
REPO_URL = "https://github.com/PvFrozty/skill-scout"


def git(*args, check=True):
    r = subprocess.run(["git", "-C", SCOUT, *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip() or f"git {' '.join(args)} failed")
    return r.stdout.strip()


def describe(ref):
    return git("log", "-1", "--format=%h %cs %s", ref)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="report only; change nothing")
    ap.add_argument("--stash", action="store_true", help="stash local edits (recoverable) before updating")
    a = ap.parse_args()

    print(f"skill-scout at {SCOUT}")
    try:
        # git prints C:/x/y on Windows while realpath gives C:\x\y: normalise both before comparing.
        same = lambda p: os.path.normcase(os.path.realpath(p))
        if same(git("rev-parse", "--show-toplevel")) != same(SCOUT):
            raise RuntimeError("inside another repository")
    except (RuntimeError, FileNotFoundError):
        print("NOT A GIT CHECKOUT: this copy can't update itself. Reinstall it with git so it can:\n"
              f"  mv \"{SCOUT}\" \"{SCOUT}.old\" && git clone {REPO_URL} \"{SCOUT}\"\n"
              "then delete the .old folder once the new one works.")
        return 2

    try:
        branch = git("rev-parse", "--abbrev-ref", "HEAD")
        upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    except RuntimeError:
        print("NO UPSTREAM: this checkout doesn't track a GitHub branch. Run:\n"
              f"  git -C \"{SCOUT}\" branch --set-upstream-to=origin/main")
        return 2

    try:
        git("fetch", "--quiet")
    except RuntimeError as e:
        print(f"FETCH FAILED (network, sign-in, or a Mac Xcode licence: `sudo xcodebuild -license`): {e}")
        return 2

    behind = int(git("rev-list", "--count", f"HEAD..{upstream}"))
    ahead = int(git("rev-list", "--count", f"{upstream}..HEAD"))
    dirty = [l for l in git("status", "--porcelain").splitlines() if l.strip()]
    print(f"installed: {describe('HEAD')}")
    print(f"latest:    {describe(upstream)}   ({upstream})")

    if behind == 0:
        print("UP TO DATE." + (f" (You have {ahead} local commit(s) not on GitHub.)" if ahead else ""))
        return 0
    print(f"\n{behind} new commit(s):")
    print("\n".join("  " + l for l in git("log", "--format=%h %cs %s", f"HEAD..{upstream}").splitlines()))
    if a.check:
        print("\nUPDATE AVAILABLE: run update.py to get it.")
        return 0

    if ahead:
        print(f"\nREFUSED: this copy has {ahead} local commit(s) that aren't on GitHub, so it can't simply move "
              f"forward. Push them (git -C \"{SCOUT}\" push) or rebase onto {upstream}, then update again.")
        return 1
    if dirty and not a.stash:
        print("\nREFUSED: these files have local edits, and updating could overwrite them:")
        print("\n".join("  " + l for l in dirty[:20]) + ("\n  ..." if len(dirty) > 20 else ""))
        print("Keep them by committing (if you maintain your own copy), or run update.py --stash to put them "
              "aside; `git stash pop` brings them back.")
        return 1
    if dirty:
        label = f"skill-scout update {dt.datetime.now():%Y-%m-%d %H:%M}"
        git("stash", "push", "--include-untracked", "-m", label)
        print(f"\nStashed local edits as '{label}' (git -C \"{SCOUT}\" stash list).")

    before = git("rev-parse", "--short", "HEAD")
    try:
        git("merge", "--ff-only", "--quiet", upstream)
    except RuntimeError as e:
        print(f"UPDATE FAILED, nothing changed: {e}")
        return 1
    print(f"\nUPDATED {before} -> {describe('HEAD')}")
    changed = git("diff", "--stat", f"{before}..HEAD")
    if changed:
        print(changed)
    print("\nThe agent reads the new SKILL.md from its next session: Claude Code, start a new session; "
          "Codex picks it up by itself (restart if not); Antigravity CLI, run /skills reload.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
