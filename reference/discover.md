# discover: find repos that aren't in the database yet

Load when the user asks to find new skills on GitHub, or when [search.md](search.md) finds nothing that fits.

## Steps

1. Search GitHub with a short query (one or two words; long phrases often return nothing):
   ```bash
   python3 $SCOUT/scripts/discover.py lottie --slot vector-animation   # compare finds with a slot's pick
   python3 $SCOUT/scripts/discover.py "kinetic typography"
   python3 $SCOUT/scripts/discover.py lottie --min-stars 50 --top 8
   ```
   Finds are filtered: not archived, not a fork, pushed within 365 days, at least `--min-stars` stars.
2. Sort each find into one of three:
   - **Does a slot's job:** it replaces the pick only if it wins [evaluate.md](evaluate.md) (or a close call on fit). Otherwise drop it.
   - **Does a new job:** propose a new slot.
   - **A repo of craft skills:** read a few of its SKILL.md files; if they're real and fit the database's areas, add it as a source (see [refresh.md](refresh.md)).
3. Report the finds with their scores and the sorting, and ask before changing `slots.json` or `sources.json`.
