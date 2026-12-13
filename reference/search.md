# search: find craft skills in the database

Load when the user wants skills for a task, or after `context` when the project needs craft skills.

## Steps

1. Pull 2–4 keywords from the task and the `context` output (its `search:` line suggests some). Run one search per idea:
   ```bash
   python3 $SCOUT/scripts/search.py pricing landing           # any of the words, best first
   python3 $SCOUT/scripts/search.py scroll storytelling --all # every word must match
   python3 $SCOUT/scripts/search.py --slot web-motion         # everything that does a slot's job
   python3 $SCOUT/scripts/search.py --repo MengTo/Skills --limit 300
   ```
   `index.json` is too big to read whole: always go through `search.py`.
2. From each **SAME JOB** group keep only the one marked **TOP** (or the close-call winner on fit; see [evaluate.md](evaluate.md)). The TOP mark comes from the repo's score: a tie-breaker, not proof, so read both SKILL.md files when the gap is small.
3. Drop anything already installed (the `context` output lists it) or declined this session.
4. Keep a craft skill only when it adds something specific: a named style, motion craft, 3D, a page type, a framework, an engine. Skip general guides that repeat what the agent already knows or what the project already does better.
5. ConardLi descriptions are in Chinese; judge those by name.

## Propose, once, without blocking

One short message:
- the toolchain slots the project needs (from `context`) as a table: slot, repo, score, why;
- then **at most 3** craft skills, one line each, with the `id` from search.

Ask which to install, and carry on with the task either way. Installing follows [install.md](install.md).

Nothing in the database fits? Go to [discover.md](discover.md).
