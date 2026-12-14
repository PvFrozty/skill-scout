# refresh: update the database and the slot picks

Load when the user asks to update, rebuild or refresh the scout, to add a source repo, or to check whether slot picks are still on top.

## Rebuild the database

```bash
python3 $SCOUT/scripts/build_index.py                                     # every repo in sources.json
python3 $SCOUT/scripts/build_index.py --only gamedev-skills/awesome-gamedev-agent-skills
python3 $SCOUT/scripts/build_index.py --add OWNER/REPO --area "what it covers"   # add a source
```

Each source is read with a shallow, temporary clone that is deleted afterwards. A full rebuild takes several minutes: run it in the background where the agent allows.

Adding or rebuilding a repo also runs the **safety scan** ([scan.md](scan.md)) and records the findings on the repo. When it prints `!! RISK`, read the lines and tell the user before anyone installs from it. Re-scan the whole catalogue with `python3 $SCOUT/scripts/scan.py --all --write`.

## Re-check the slot picks

```bash
python3 $SCOUT/scripts/discover.py --refresh     # is every slot pick still on top?
```

When a pick has been beaten, edit `slots.json`: move the old pick to `alternates` with `lost_because`, put the winner in `pick` with its score and `why`, and update `evaluated_on`. A new job gets a new slot with `when`, `pick`, `alternates` and any `overrides` (the specific cases where an alternate is right; mark `alongside` when two repos may share the slot). A repo that does a **different job in the same area** goes in the slot's `companions` (`repo`, `job`, `install`, optional `needs`, `maturity`, `note`), not in a note: then rebuild that repo with `build_index.py --only` so its skills are tagged as companions.

## Installed skills in a project

`python3 $SCOUT/scripts/check.py --project <PROJECT> --updates` lists installed skills whose repo the database read at a newer commit after they were copied, so rebuild the database first. Offer to refresh those (remove, then install again, with the user's yes).

## Afterwards

Update the counts in SKILL.md's description and the README if the number of skills, repos or slots changed. If the scout is a git checkout, commit the change; push only when the user says so.
