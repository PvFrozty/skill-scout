#!/usr/bin/env python3
"""Search the skill database (index.json) and flag skills that do the same job.

Usage:
  search.py make my game run faster        # plain words, best matches first
  search.py boring combat --project PATH   # also favour the tools that project uses (Godot, Blender...)
  search.py "scroll storytelling" --all    # every word must match
  search.py --slot web-motion              # everything that does (or may do) a slot's job
  search.py --repo MengTo/Skills --limit 300

Ranking is in rank.py: words, everyday-word meanings (words.json), tools, then small nudges from each
skill's own score (quality.json), its repo's score and your "did it help?" notes.

Above the skills it names the slots that do the job (one repo per job, from slots.json), because many jobs
need a library or an MCP server rather than a skill. guide.py prints a slot's set-up steps.

Duplicates: two results from DIFFERENT repos are flagged as doing the same job when they share a
slot (hard or possible), have the same name, or their descriptions overlap strongly. For each group
the better one is marked TOP (the average of the skill's own score and its repo's); pick only that one
unless the project needs the other.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import guide  # noqa: E402
import quality  # noqa: E402
import rank  # noqa: E402
import state  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = json.load(open(os.path.join(ROOT, "index.json"), encoding="utf-8"))
SLOTS = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "slots.json"), encoding="utf-8"))["slots"]}
QUALITY = quality.load()
GONE = {i for r in QUALITY["repos"].values() for i in r.get("gone", [])}
STOP = set("a an and the of to for in on with use when or your you it is are be by as from this that any into "
           "build create make skill skills using used user".split())
SIMILAR = 0.14


SYNONYMS = {"animation": "motion", "animate": "motion", "animations": "motion", "systems": "system",
            "ux": "interface", "ui": "interface"}


def stem(w):
    w = SYNONYMS.get(w, w)
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > 5 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def words(t):
    return {stem(w) for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 2}


def similarity(a, b):
    """Description word overlap (stemmed, Jaccard) plus 0.03 per shared word in the skill names."""
    wa, wb = words(a["description"]), words(b["description"])
    desc = len(wa & wb) / len(wa | wb) if wa and wb else 0
    na, nb = words(a["name"].replace("-", " ")), words(b["name"].replace("-", " "))
    return desc + 0.03 * len(na & nb)


def rscore(repo):
    return (IDX["repos"].get(repo) or {}).get("score") or 0


def qscore(s):
    return (QUALITY["skills"].get(s["id"]) or {}).get("score")


def pick_score(s):
    """For choosing between two skills: the skill's own score and its repo's count the same."""
    q = qscore(s)
    return rscore(s["repo"]) if q is None else (rscore(s["repo"]) + q) / 2


def ranker():
    with open(os.path.join(ROOT, "sources.json"), encoding="utf-8") as f:
        areas = {r["repo"]: r.get("area", "") for r in json.load(f)["repos"]}
    return rank.Ranker(IDX["skills"], IDX["repos"], areas, {k: v["score"] for k, v in QUALITY["skills"].items()},
                       state.notes_by_skill(), GONE)


def project_view(path):
    """(tools the project uses, ids of skills installed there)."""
    import context
    project = os.path.realpath(os.path.expanduser(path))
    if not os.path.isdir(project):
        sys.exit(f"no such folder: {project}")
    stack = context.detect(project)["stack"]
    names = {"three": "threejs"}
    tools = set().union(*(rank.tools_in(names.get(k, k)) for k, on in stack.items() if on))
    have = {(i["source"] or "").partition(" @ ")[0] for b in (".claude", ".agents") for i in context.skills_in(project, b)}
    return tools, have - {""}


def notes_tag(s, notes):
    mine = notes.get(s["id"])
    if not mine:
        return ""
    label = {"helped": "helped", "mixed": "mixed", "no": "didn't help"}
    return "your notes: " + "; ".join(f"{label.get(n['verdict'], n['verdict'])} in {os.path.basename(n['project'])}"
                                      + (f" ({n['note'][:80]})" if n.get("note") else "") for n in mine[-3:])


def safety_tag(s):
    """Short note from the repo's recorded safety scan (scan.py), for the folders this skill copies."""
    rec = (IDX["repos"].get(s["repo"]) or {}).get("safety")
    if not rec:
        return "safety: not scanned"
    pre = "" if s["path"] == "." else s["path"].rstrip("/") + "/"
    mine = [(f, lv) for f, lv in rec.get("by_file", []) if f.startswith(pre)]
    if not mine:
        return ""
    level = "RISK" if any(lv == "risk" for _, lv in mine) else "caution"
    kinds = sorted({f["kind"] for f in rec.get("findings", []) if f["file"].startswith(pre)})
    return f"safety {level}" + (f": {', '.join(kinds)}" if kinds else "") + " (scan.py --skill ID)"


SLOT_MIN = 4.7   # below this a slot shares a stray word with the request, not a job (tests/search_cases.json, "slots")


def slots_for(request, tools=(), limit=2):
    """The slots whose job the request describes, best first: [(score, slot)]."""
    docs = [{"id": s["id"], "repo": s["pick"]["repo"], "path": " ".join(s.get("tools", [])) or ".", "name": s["id"].replace("-", " "),
             "description": f"{s['job']} {s.get('asks', '')} {s.get('asks', '')}"} for s in SLOTS.values()]
    found = rank.Ranker(docs).search(request, wanted=set(tools))
    half = len(rank.parse(request)) / 2
    good = [(score, SLOTS[d["id"]]) for score, d, hit in found if score >= SLOT_MIN and (hit >= half or hit >= 2)]
    return [x for x in good if x[0] >= 0.6 * good[0][0]][:limit]


def print_slots(found):
    print("TOOLCHAIN (one repo per job; install.py --slot ID --dry-run previews it)")
    for _, s in found:
        p = s["pick"]
        print(f"  {s['id']}: {p['repo']} ({p['score']})  {s['job']}")
        g = guide.load(p["repo"])
        if g:
            print(f"    set-up steps, warnings and a first prompt: guide.py {s['id']}  ({guide.freshness(g)})")
        for o in s.get("overrides", []):
            print(f"    or {o['use']}" + (" as well" if o.get("alongside") else "") + f", if: {o['if']}")
        for c in s.get("companions", []):
            print(f"    + {c['repo']} (companion): {c['job']}")
    print()


def overlaps(rows):
    """Slot groups: results tagged with the same slot (hard or possible). The slot's pick leads.
    Pairs: untagged results from different repos with the same name or strongly similar descriptions."""
    by_slot = {}
    for i, r in enumerate(rows):
        j = r["job"] or r["maybe_job"]
        if j:
            by_slot.setdefault(j, []).append(i)
    slot_groups = {j: g for j, g in by_slot.items() if len({rows[i]["repo"] for i in g}) > 1
                   or any(not rows[i]["job"] for i in g)}
    pairs = []
    for i in range(len(rows)):
        for k in range(i + 1, len(rows)):
            a, b = rows[i], rows[k]
            if a["repo"] == b["repo"] or (a["job"] or a["maybe_job"]) or (b["job"] or b["maybe_job"]):
                continue
            sim = similarity(a, b)
            if a["name"].lower() == b["name"].lower() or sim >= SIMILAR:
                pairs.append((i, k))
    return slot_groups, pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("terms", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--slot")
    ap.add_argument("--repo")
    ap.add_argument("--project", help="favour the tools this project uses, and mark what it already has")
    ap.add_argument("--limit", type=int, default=15)
    a = ap.parse_args()

    tools, have = project_view(a.project) if a.project else (set(), set())
    notes = state.notes_by_skill()
    pool = IDX["skills"]
    if a.repo:
        pool = [s for s in pool if s["repo"].lower() == a.repo.lower()]
    if a.slot:
        pool = [s for s in pool if a.slot in (s["job"], s["maybe_job"], s.get("companion_of"))]
        rows = sorted(pool, key=lambda s: -rscore(s["repo"]))
    else:
        if a.terms:
            found = ranker().search(" ".join(a.terms), a.all, tools, {s["id"] for s in pool})
            rows = [s for _, s, _ in found]
        else:
            rows = pool
    rows = rows[: a.limit]
    slots = slots_for(" ".join(a.terms), tools) if a.terms and not (a.slot or a.repo or a.all) else []
    if slots:
        print_slots(slots)
    if not rows:
        print("No matches. Try fewer or other words, or discover.py to search GitHub for a new source.")
        return

    if tools:
        print("Favouring this project's tools: " + ", ".join(sorted(t for _, t in tools)))
    for n, s in enumerate(rows, 1):
        tag = ""
        if s["job"]:
            pick = SLOTS[s["job"]]["pick"]["repo"]
            tag = f"  [slot {s['job']}: {'PICK' if s['repo'] == pick else 'lost to ' + pick}]"
        elif s["maybe_job"]:
            tag = f"  [may overlap slot {s['maybe_job']} (pick {SLOTS[s['maybe_job']]['pick']['repo']})]"
        if s.get("companion_of"):
            tag = f"  [companion in slot {s['companion_of']}: a different job, not a rival of the pick]"
        extra = f" [has {', '.join(s['extras'])}]" if s["extras"] else ""
        lic = (IDX["repos"].get(s["repo"]) or {}).get("license") or ""
        if re.match(r"(A|L)?GPL|MPL|EUPL|CC-BY-SA", lic, re.I):
            extra += f" [COPYLEFT {lic}: code that bundles or modifies it must use the same licence]"
        safe = safety_tag(s)
        if safe:
            extra += f" [{safe}]"
        if s["id"] in have:
            extra += " [already installed in this project]"
        if s["id"] in GONE:
            extra += " [MOVED OR REMOVED in its repo: rebuild it with build_index.py --only before installing]"
        said = notes_tag(s, notes)
        if said:
            extra += f" [{said}]"
        q = qscore(s)
        print(f"{n:>2}. {s['name']}  ({s['repo']}, skill {'not scored' if q is None else q}, repo {rscore(s['repo'])}){extra}{tag}")
        print(f"    id: {s['id']}")
        print(f"    {s['description'][:220]}")

    slot_groups, pairs = overlaps(rows)
    if slot_groups or pairs:
        print("\nSAME JOB? (one repo per job)")
    for j, g in slot_groups.items():
        pick = SLOTS[j]["pick"]["repo"]
        print(f"  slot {j}: the evaluated pick is {pick}.")
        others = [i for i in g if rows[i]["repo"] != pick]
        if others:
            print("    " + ", ".join(f"#{i + 1} {rows[i]['name']}" for i in others) +
                  ": keep only if it is a different job (a specific recipe or style, not another general guide);"
                  " installing needs --reason.")
    for i, k in pairs:
        hi, lo = sorted((i, k), key=lambda x: -pick_score(rows[x]))
        gap = pick_score(rows[hi]) - pick_score(rows[lo])
        call = "close call: read both, pick on fit" if gap < 5 else f"TOP #{hi + 1} by {gap:.1f} points"
        print(f"  #{hi + 1} {rows[hi]['name']} ({rows[hi]['repo']}) ~ #{lo + 1} {rows[lo]['name']} ({rows[lo]['repo']}): {call}")


if __name__ == "__main__":
    main()
