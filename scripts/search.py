#!/usr/bin/env python3
"""Search the skill database (index.json) and flag skills that do the same job.

Usage:
  search.py pricing landing                # any of the words, best matches first
  search.py "scroll storytelling" --all    # every word must match
  search.py --slot web-motion              # everything that does (or may do) a slot's job
  search.py --repo MengTo/Skills --limit 300

Duplicates: two results from DIFFERENT repos are flagged as doing the same job when they share a
slot (hard or possible), have the same name, or their descriptions overlap strongly. For each group
the skill from the higher-scoring repo is marked TOP; pick only that one unless the project needs the other.
"""
import argparse
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = json.load(open(os.path.join(ROOT, "index.json")))
SLOTS = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "slots.json")))["slots"]}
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


def hits(s, terms, need_all):
    text = f"{s['name']} {s['path']} {s['description']}".lower()
    found = [t for t in terms if t in text]
    if need_all and len(found) < len(terms):
        return 0
    name_bonus = sum(2 for t in terms if t in s["name"].lower())
    return len(found) + name_bonus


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
    ap.add_argument("--limit", type=int, default=15)
    a = ap.parse_args()

    pool = IDX["skills"]
    if a.repo:
        pool = [s for s in pool if s["repo"].lower() == a.repo.lower()]
    if a.slot:
        pool = [s for s in pool if a.slot in (s["job"], s["maybe_job"], s.get("companion_of"))]
        rows = sorted(pool, key=lambda s: -rscore(s["repo"]))
    else:
        terms = [t.lower() for t in a.terms]
        if terms:
            scored = [(hits(s, terms, a.all), s) for s in pool]
            rows = [s for h, s in sorted(scored, key=lambda x: (-x[0], -rscore(x[1]["repo"]))) if h > 0]
        else:
            rows = pool
    rows = rows[: a.limit]
    if not rows:
        print("No matches. Try fewer or other words, or discover.py to search GitHub for a new source.")
        return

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
        print(f"{n:>2}. {s['name']}  ({s['repo']}, repo {rscore(s['repo'])}){extra}{tag}")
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
        hi, lo = sorted((i, k), key=lambda x: -rscore(rows[x]["repo"]))
        gap = rscore(rows[hi]["repo"]) - rscore(rows[lo]["repo"])
        call = "close call: read both, pick on fit" if gap < 5 else f"TOP #{hi + 1} by {gap:.1f} repo points"
        print(f"  #{hi + 1} {rows[hi]['name']} ({rows[hi]['repo']}) ~ #{lo + 1} {rows[lo]['name']} ({rows[lo]['repo']}): {call}")


if __name__ == "__main__":
    main()
