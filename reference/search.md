# search: find craft skills in the database

Load when the user wants skills for a task, or after `context` when the project needs craft skills.

## Steps

1. Search in plain words, the way the user said it, and pass the project so its own tools (Godot, Blender, GSAP...) come first. Run one search per idea; the `context` output's `SEARCH` line suggests more:
   ```bash
   python3 $SCOUT/scripts/search.py make my game run faster --project <PROJECT>
   python3 $SCOUT/scripts/search.py pricing landing           # keywords work too, best first
   python3 $SCOUT/scripts/search.py scroll storytelling --all # every word must match
   python3 $SCOUT/scripts/search.py --slot web-motion         # everything that does a slot's job
   python3 $SCOUT/scripts/search.py --repo MengTo/Skills --limit 300
   ```
   `index.json` is too big to read whole: always go through `search.py`.
2. **TOOLCHAIN** at the top names the slots that do what was asked: the job may need a library or an MCP server more than a skill. Check the "if" lines against the project, then show the user the slot's guide ([guide.md](guide.md)). It is a word match, so drop a slot that doesn't fit.
3. From each **SAME JOB** group keep only the one marked **TOP** (or the close-call winner on fit; see [evaluate.md](evaluate.md)). The TOP mark averages the skill's own score and its repo's: a tie-breaker, not proof, so read both SKILL.md files when the gap is small.
4. Drop anything already installed (the `context` output lists it) or declined this session.
5. Keep a craft skill only when it adds something specific: a named style, motion craft, 3D, a page type, a framework, an engine. Skip general guides that repeat what the agent already knows or what the project already does better.
6. Read the tags: `your notes:` is what the user said about the skill before; `MOVED OR REMOVED` means the catalogue is behind that repo (rebuild it with `build_index.py --only` first).
7. ConardLi descriptions are in Chinese; judge those by name.

## Propose, once, without blocking

One short message:
- the toolchain slots the project needs (from `context`) as a table: slot, repo, score, why;
- then **at most 3** craft skills, one line each, with the `id` from search.

Ask which to install, and carry on with the task either way. Installing follows [install.md](install.md).

Nothing in the database fits? Go to [discover.md](discover.md).
