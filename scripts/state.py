#!/usr/bin/env python3
"""What the scout remembers on this computer: which projects use it, and "did it help?" notes.

Kept in ~/.skill-scout/ (or $SKILL_SCOUT_HOME), outside the scout's git folder and outside every project,
so it is never committed, published or lost in an update. Nothing here is sent anywhere.
  projects.json   {path: {"seen": date, "updates": the last update check}}
  notes.json      [{"skill", "name", "project", "verdict", "note", "date"}]
"""
import datetime as dt
import json
import os
import sys
import tempfile


def home():
    return os.path.expanduser(os.environ.get("SKILL_SCOUT_HOME") or os.path.join("~", ".skill-scout"))


def load(name, empty):
    p = os.path.join(home(), name)
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return empty
    except (OSError, ValueError) as e:
        print(f"warning: can't read {p}: {e}", file=sys.stderr)
        return empty
    return data if isinstance(data, type(empty)) else empty


def save(name, data):
    """Write through a temporary file, so an interrupted write can't damage the old one."""
    p = os.path.join(home(), name)
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                json.load(f)
        except ValueError:
            raise OSError(f"{p} is not valid JSON; fix or move it first, nothing was written")
    os.makedirs(home(), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=home(), prefix=name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, p)
    except OSError:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def today():
    return dt.date.today().isoformat()


# ---------- projects ----------
def projects():
    return load("projects.json", {})


def remember(project, updates=None):
    """Note that a project uses the scout. Never stops the caller: a sandbox may not allow the write."""
    try:
        data = projects()
        entry = data.setdefault(os.path.realpath(project), {})
        entry["seen"] = today()
        if updates is not None:
            entry["updates"] = updates
        save("projects.json", data)
        return True
    except OSError as e:
        print(f"note: couldn't record this project in {home()}: {e}", file=sys.stderr)
        return False


def forget(project):
    data = projects()
    path = project if project in data else os.path.realpath(os.path.expanduser(project))
    if path not in data:
        return False
    del data[path]
    save("projects.json", data)
    return True


# ---------- notes ----------
def notes():
    return load("notes.json", [])


def notes_by_skill():
    out = {}
    for n in notes():
        out.setdefault(n.get("skill"), []).append(n)
    return out
