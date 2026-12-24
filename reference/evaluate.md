# evaluate: score repos head to head

Load when two repos could do the same job, when the user asks "is X better than Y", or before changing a slot's pick.

## Steps

1. Score the candidates together, so the numbers are comparable:
   ```bash
   python3 $SCOUT/scripts/evaluate.py greensock/gsap-skills motiondivision/motion
   python3 $SCOUT/scripts/evaluate.py --slot game-terrain     # a slot's pick against its alternates
   python3 $SCOUT/scripts/evaluate.py --json OWNER/REPO ...    # machine-readable
   ```
   Needs `gh` signed in and network access.
2. **The higher score wins.** Archived, disabled and forked repos are out.
3. **Close call (gap under 5 points):** decide on project fit: the stack already in use, the licence, the output the project ships. Write the reason down; it goes into `--reason` at install time, or `why` in `slots.json`.
4. Answer in one line per repo: score, stars, last push, licence, kind; then the verdict and the reason.

## Scoring

| Part | Points | How |
|---|---:|---|
| Popularity | 30 | log10(stars + 1) / 5, capped (100k stars = full marks) |
| Activity | 25 | days since last push: ≤30: 25 · ≤90: 18 · ≤180: 10 · ≤365: 4 · else 0 |
| Agent fit | 20 | ships a user-facing SKILL.md: 20 · Claude plugin or MCP server: 15 · plain library: 5 |
| Licence | 15 | permissive: 15 · copyleft (GPL/AGPL/LGPL): 8 · missing or custom: 3 |
| Releases | 10 | a release in the last 365 days: 10 · any release: 5 · none: 0 (skill repos without releases get 5) |

This score ranks repos and decides slots. A single skill has its own score too, in `quality.json`:

```bash
python3 $SCOUT/scripts/quality.py --skill "OWNER/REPO:path"   # part by part
```

| Part | Points | What earns it |
|---|---:|---|
| When | 20 | the description says what it does and when to use it |
| Depth | 25 | enough instructions to work from |
| Concrete | 25 | code, steps, examples, checks or common mistakes |
| Support | 10 | references, scripts, templates or assets |
| Links | 10 | the files it points to exist |
| Safety | 10 | the recorded safety scan of its folder |

`search.py` compares two single skills on the average of the two scores. The skill score measures how well a skill is put together, not whether its advice is right: read close calls side by side.
