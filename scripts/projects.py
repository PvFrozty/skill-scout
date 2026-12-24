#!/usr/bin/env python3
"""Every project that uses the scout, in one view: skills, slots, drift, updates and notes.

Usage:
  projects.py                       # all known projects (no network)
  projects.py --find ~/Projects     # look in a folder for projects with scout skills, and remember them
  projects.py --updates             # also ask GitHub whether any installed skill changed
  projects.py --forget PATH         # drop a project from the list (its files are not touched)
  projects.py --json

Projects are remembered in ~/.skill-scout/projects.json when install.py, check.py or context.py runs in them.
Exit code: 0 all in step, 1 something needs attention. It never changes anything inside a project.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402
import state  # noqa: E402

MAX_DEPTH = 6
SKIP = {"node_modules", "Library", "Temp", "obj", "build", "dist", "target", "venv", "__pycache__", "Pods", "Applications"}


def uses_scout(d):
    for base in check.BASES:
        if any(os.path.exists(os.path.join(d, base, f)) for f in ("scout-stack.json", "motion-stack.json")):
            return True
        root = os.path.join(d, base, "skills")
        try:
            if any(os.path.exists(os.path.join(root, n, ".scout-source")) for n in os.listdir(root)):
                return True
        except OSError:
            pass
    return False


def find(top):
    top = os.path.realpath(os.path.expanduser(top))
    if not os.path.isdir(top):
        sys.exit(f"no such folder: {top}")
    home, out = os.path.realpath(os.path.expanduser("~")), []
    for d, dirs, _ in os.walk(top):
        if d != home and uses_scout(d):
            out.append(d)
        deep = d[len(top):].count(os.sep) >= MAX_DEPTH
        dirs[:] = [] if deep else sorted(x for x in dirs if not x.startswith(".") and x not in SKIP)
    return out


def others(project):
    """Skill folders the scout didn't install."""
    out = []
    for base in check.BASES:
        root = os.path.join(project, base, "skills")
        if os.path.isdir(root):
            out += [n for n in sorted(os.listdir(root)) if os.path.isdir(os.path.join(root, n))
                    and not os.path.exists(os.path.join(root, n, ".scout-source"))]
    return out


def view(updates=False):
    known, rows = state.projects(), []
    live = check.live_updates([p for p in known if os.path.isdir(p)]) if updates else {}
    notes = state.notes()
    for path in sorted(known, key=lambda p: os.path.basename(p).lower()):
        row = {"project": path, "name": os.path.basename(path), "seen": known[path].get("seen")}
        if not os.path.isdir(path):
            rows.append({**row, "missing": True})
            continue
        r = check.run(path)
        slots = {sid: e.get("repo") for base in check.BASES
                 for sid, e in ((check.load(os.path.join(path, base, "scout-stack.json")) or {}).get("slots") or {}).items()}
        row.update(skills=sorted({s["name"] for s in check.installed(path)}), slots=slots, other_skills=others(path),
                   drift=r["findings"], updates=live.get(path) if updates else check.last_updates(path),
                   notes=[n for n in notes if n.get("project") == path])
        rows.append(row)
    return rows


def show(rows):
    if not rows:
        print("No projects known yet. Look for them with: projects.py --find <the folder your projects are in>")
        return
    shared = {}
    for r in rows:
        for s in r.get("skills", []):
            shared.setdefault(s, []).append(r["name"])
    for r in rows:
        print(f"\n{r['name']}   {r['project']}")
        if r.get("missing"):
            print("  FOLDER NOT FOUND: moved, deleted or on another disk. projects.py --forget PATH drops it")
            continue
        print(f"  skills   {len(r['skills'])}: {', '.join(r['skills']) or 'none'}")
        if r["other_skills"]:
            print(f"  others   {len(r['other_skills'])} not from the scout: {', '.join(r['other_skills'][:8])}" + (" ..." if len(r["other_skills"]) > 8 else ""))
        if r["slots"]:
            print("  slots    " + ", ".join(f"{s} = {repo}" for s, repo in r["slots"].items()))
        for f in r["drift"]:
            print(f"  DRIFT    {f['kind']} {f['where']}: {f['detail']}")
        u = r["updates"]
        if not u:
            print("  updates  never checked (projects.py --updates)")
        else:
            for f in u["findings"]:
                print(f"  {'UPDATE  ' if f['kind'] == 'update' else 'UNKNOWN '} {f['where']}: {f['detail']}")
            if not u["findings"]:
                print(f"  updates  none (checked {u['checked']})")
            elif not any(f["kind"] == "update" for f in u["findings"]):
                print(f"  updates  none found, but the lines above couldn't be checked ({u['checked']})")
        for n in r["notes"]:
            print(f"  note     {n['name']}: {n['verdict']}" + (f", {n['note']}" if n.get("note") else ""))
    many = {s: p for s, p in shared.items() if len(p) > 1}
    if many:
        print("\nIN SEVERAL PROJECTS  " + "; ".join(f"{s} ({', '.join(p)})" for s, p in sorted(many.items())))
    here = [r for r in rows if not r.get("missing")]
    count = lambda kind: sum(1 for r in here for f in (r["updates"] or {}).get("findings", []) if f["kind"] == kind)
    print(f"\n{len(rows)} project(s), {sum(len(r['skills']) for r in here)} scout skill(s), {sum(len(r['drift']) for r in here)} drift, "
          f"{count('update')} update(s), {count('unchecked')} couldn't be checked")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--find", nargs="+", metavar="DIR")
    ap.add_argument("--updates", action="store_true")
    ap.add_argument("--forget", metavar="PATH")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.forget:
        ok = state.forget(a.forget)
        print(f"forgot {a.forget}; its files are untouched" if ok else f"not in the list: {a.forget}")
        return 0 if ok else 1
    for top in a.find or []:
        hits = find(top)
        for d in hits:
            state.remember(d)
        if not a.json:
            print(f"found {len(hits)} project(s) with scout skills in {top}")
    rows = view(a.updates)
    print(json.dumps(rows, indent=2, ensure_ascii=False)) if a.json else show(rows)
    return 1 if any(r.get("missing") or r.get("drift") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
