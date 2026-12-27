#!/usr/bin/env python3
"""Show how to set up a repo: what to check first, the steps, and a first prompt to paste.

Usage:
  guide.py web-3d-effects              # the guide for a slot's pick, and the slot's other guides
  guide.py Alchemist0823/three.quarks  # one repo
  guide.py --list                      # every guide, its slot and when it was last checked
  guide.py --old 60                    # guides last checked more than 60 days ago

Guides are guides/<owner>__<repo>.md, one per repo in slots.json that needs more than one install line.
Their versions and warnings were true on the "checked" date: check those again at the repo before relying
on them. install.py prints a repo's guide when it installs or previews it. No network; changes nothing.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(ROOT, "guides")
OLD_DAYS = 60


def file_for(repo):
    return repo.replace("/", "__") + ".md"


def load(repo):
    """{"repo", "slot", "checked", "body", "file"} or None. The repo's case doesn't matter."""
    want = file_for(repo).lower()
    name = next((n for n in (os.listdir(FOLDER) if os.path.isdir(FOLDER) else []) if n.lower() == want), None)
    if not name:
        return None
    with open(os.path.join(FOLDER, name), encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        return None
    head = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)
    return {"repo": head.get("repo", repo), "slot": head.get("slot"), "checked": head.get("checked"),
            "body": m.group(2).strip(), "file": "guides/" + name}


def every():
    names = sorted(os.listdir(FOLDER), key=str.lower) if os.path.isdir(FOLDER) else []
    return [g for g in (load(n[:-3].replace("__", "/", 1)) for n in names if n.endswith(".md")) if g]


def age(g):
    """Days since the guide was checked. None if its date can't be read."""
    try:
        return (dt.date.today() - dt.date.fromisoformat(g["checked"])).days
    except (TypeError, ValueError):
        return None


def freshness(g):
    days = age(g)
    if days is None:
        return "no check date: check its versions and warnings at the repo first"
    note = f"checked {g['checked']}"
    return note + (f", {days} days ago: check its versions and warnings at the repo first" if days > OLD_DAYS else "")


def repos_in(slot):
    return [slot["pick"]["repo"]] + [x["repo"] for k in ("companions", "alternates") for x in slot.get(k, [])]


def show(g):
    print(f"SET-UP GUIDE  {g['repo']}  ({freshness(g)}; {g['file']})\n{g['body']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", nargs="?", help="a slot id or OWNER/REPO")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--old", type=int, metavar="DAYS")
    a = ap.parse_args()
    if a.list or a.old is not None:
        rows = [g for g in every() if a.old is None or age(g) is None or age(g) > a.old]
        for g in rows:
            print(f"{g['repo']:34} {g['slot'] or '-':18} checked {g['checked']}")
        print(f"{len(rows)} guide(s)")
        return 0
    if not a.what:
        ap.error("give a slot id, OWNER/REPO, --list or --old DAYS")
    with open(os.path.join(ROOT, "slots.json"), encoding="utf-8") as f:
        slot = next((s for s in json.load(f)["slots"] if s["id"] == a.what), None)
    if not slot:
        g = load(a.what)
        if not g:
            sys.exit(f"no guide for {a.what}. guide.py --list shows them all; otherwise follow the repo's own README.")
        show(g)
        return 0
    guides = [g for g in map(load, repos_in(slot)) if g]
    pick = slot["pick"]["repo"]
    if guides and guides[0]["repo"] == pick:
        show(guides.pop(0))
    else:
        print(f"{slot['id']}: the pick is {pick}. It has no guide" +
              (f". Install line: {slot['pick']['library']}" if slot["pick"].get("library") else "; install.py --slot with --dry-run shows its steps."))
    if guides:
        print("\nOTHER GUIDES IN THIS SLOT (only when an override fits, or for a companion)")
        for g in guides:
            why = next((o["if"] for o in slot.get("overrides", []) if o["use"] == g["repo"]),
                       next((c["job"] for c in slot.get("companions", []) if c["repo"] == g["repo"]), "a losing alternate: needs --reason"))
            print(f"  guide.py {g['repo']}   {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
