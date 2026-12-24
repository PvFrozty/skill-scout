#!/usr/bin/env python3
"""Did a skill help? One short note per skill and project, kept on this computer, used by later searches.

Usage:
  notes.py --project PATH --skill animate --verdict helped --note "fixed the menu timing"
  notes.py                               # every note
  notes.py --project PATH                # one project's notes, and installed skills without one
  notes.py --project PATH --skill animate --remove

--verdict: helped, mixed or no. --skill: the installed folder's name, or the full OWNER/REPO:path id.
A new note for the same skill and project replaces the old one. Notes stay after a skill is removed.
They live in ~/.skill-scout/notes.json, never in the project or on GitHub. In search.py a note moves a
skill up or down a little (at most +25% or -30%) and is shown next to it.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402
import state  # noqa: E402

VERDICTS = ("helped", "mixed", "no")


def pending(project):
    """Installed skills that have no note from this project."""
    done = {n["skill"] for n in state.notes() if n.get("project") == project}
    return [s for s in check.installed(project) if s["id"] not in done]


def resolve(project, skill, notes):
    """The installed name or full id -> (id, name)."""
    for s in check.installed(project):
        if skill.lower() in (s["name"].lower(), s["id"].lower()):
            return s["id"], s["name"]
    for n in notes:      # already removed from the project, but noted before
        if n["project"] == project and skill.lower() in (n["name"].lower(), n["skill"].lower()):
            return n["skill"], n["name"]
    idx = check.load(os.path.join(os.path.dirname(HERE), "index.json")) or {"skills": []}
    hit = next((s for s in idx["skills"] if s["id"].lower() == skill.lower()), None)
    if hit:
        return hit["id"], hit["name"]
    names = ", ".join(s["name"] for s in check.installed(project)) or "none"
    sys.exit(f"no skill '{skill}' in this project (scout skills here: {names}). For a removed skill give its full OWNER/REPO:path id.")


def line(n):
    return f"{n['date']}  {n['verdict']:6}  {n['name']}  in {os.path.basename(n['project'])}" + (f": {n['note']}" if n.get("note") else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--project")
    ap.add_argument("--skill")
    ap.add_argument("--verdict", choices=VERDICTS)
    ap.add_argument("--note", default="")
    ap.add_argument("--remove", action="store_true")
    a = ap.parse_args()
    project = os.path.realpath(os.path.expanduser(a.project)) if a.project else None
    if project and not os.path.isdir(project) and not a.remove:
        sys.exit(f"no such folder: {project}")
    notes = state.notes()

    if a.verdict or a.remove:
        if not (project and a.skill):
            ap.error("give --project and --skill")
        sid, name = resolve(project, a.skill, notes)
        kept = [n for n in notes if not (n["skill"] == sid and n["project"] == project)]
        if a.remove and len(kept) == len(notes):
            sys.exit(f"no note on {name} from this project")
        if not a.remove:
            kept.append({"skill": sid, "name": name, "project": project, "verdict": a.verdict,
                         "note": " ".join(a.note.split())[:300], "date": state.today()})
        try:
            state.save("notes.json", kept)
        except OSError as e:
            sys.exit(f"not saved: {e}")
        print("removed the note" if a.remove else "saved: " + line(kept[-1]))
        return 0

    if a.skill or a.note:
        ap.error("to save a note give --verdict helped, mixed or no")
    shown = [n for n in notes if not project or n["project"] == project]
    print("\n".join(line(n) for n in shown) or "no notes yet")
    if project:
        left = pending(project)
        if left:
            print("no note yet: " + ", ".join(s["name"] for s in left))
    return 0


if __name__ == "__main__":
    sys.exit(main())
