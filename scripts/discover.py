#!/usr/bin/env python3
"""Find new GitHub repos for motion-graphics work and test them against the catalog.

Usage:
  discover.py "lottie agent skill"                  # free search
  discover.py "kinetic typography" --slot web-motion # compare finds against that slot's pick
  discover.py --refresh                              # re-score every slot pick vs its alternates

A new find either:
  - fills a job no slot covers  -> propose a NEW slot (edit catalog.json), or
  - does a slot's job           -> it must beat the current pick in evaluate.py, else it is dropped.
Filters: not archived, not a fork, pushed within 365 days, at least --min-stars stars.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from evaluate import CLOSE_CALL, days_since, score_repo, verdict  # noqa: E402

CATALOG = json.load(open(os.path.join(HERE, "..", "slots.json")))
KNOWN = {s["pick"]["repo"].lower() for s in CATALOG["slots"]} | {
    a["repo"].lower() for s in CATALOG["slots"] for a in s.get("alternates", [])} | {
    c["repo"].lower() for s in CATALOG["slots"] for c in s.get("companions", [])} | {
    r["repo"].lower() for r in json.load(open(os.path.join(HERE, "..", "sources.json")))["repos"]}


def search(query, limit):
    r = subprocess.run(["gh", "search", "repos", query, "--sort", "stars", "--limit", str(limit),
                        "--json", "fullName,stargazersCount,pushedAt,isArchived,isFork,description"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stderr.strip())
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="?")
    ap.add_argument("--slot")
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--min-stars", type=int, default=50)
    ap.add_argument("--top", type=int, default=5, help="how many finds to score in full")
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()

    if a.refresh:
        for s in CATALOG["slots"]:
            rows = [score_repo(r) for r in [s["pick"]["repo"]] + [x["repo"] for x in s.get("alternates", [])]]
            rows.sort(key=lambda r: r.get("score", -1), reverse=True)
            flag = "" if rows[0]["repo"].lower() == s["pick"]["repo"].lower() else "  <-- PICK NO LONGER TOP, re-decide"
            print(f"{s['id']:22} pick {s['pick']['repo']} {next(r['score'] for r in rows if r['repo'].lower()==s['pick']['repo'].lower())}"
                  f" | {verdict(rows)}{flag}")
        return
    if not a.query:
        ap.error("give a search query or --refresh")

    finds = [f for f in search(a.query, a.limit)
             if not f["isArchived"] and not f["isFork"] and f["stargazersCount"] >= a.min_stars
             and days_since(f["pushedAt"]) <= 365 and f["fullName"].lower() not in KNOWN]
    if not finds:
        print("No new repos passed the filters (archived/fork/stale/<min-stars/already in catalog).")
        return
    rows = [score_repo(f["fullName"]) for f in finds[: a.top]]
    rows.sort(key=lambda r: r.get("score", -1), reverse=True)
    print(f"{'score':>6}  {'stars':>7}  {'pushed':10}  {'kind':8}  repo — description")
    for r in rows:
        if r.get("score", -1) < 0:
            continue
        print(f"{r['score']:>6}  {r['stars']:>7}  {r['pushed']:10}  {r.get('kind', '-'):8}  {r['repo']} — {r['description']}")

    if a.slot:
        slot = next((s for s in CATALOG["slots"] if s["id"] == a.slot), None) or sys.exit("unknown slot")
        pick = score_repo(slot["pick"]["repo"])
        print(f"\nCurrent pick for {a.slot}: {pick['repo']} ({pick['score']})")
        for r in rows:
            if r.get("score", -1) <= 0:
                continue
            gap = r["score"] - pick["score"]
            if gap >= CLOSE_CALL:
                state = "BEATS the pick: if it does the same job, replace the pick in catalog.json"
            elif gap > -CLOSE_CALL:
                state = "close call: keep the pick unless this one fits the project better (write why)"
            else:
                state = "loses: drop it (only one repo per job)"
            print(f"  {r['repo']:45} {gap:+6.1f}  {state}")
    else:
        print("\nFor each find, decide: same job as a slot (re-run with --slot to compare), a new toolchain job (add a slot),"
              "\nor a repo of craft skills (build_index.py --add OWNER/REPO after reading a few of its SKILL.md files).")


if __name__ == "__main__":
    main()
