# Skill Scout

An agent skill for [Claude Code](https://claude.com/claude-code), [OpenAI Codex](https://developers.openai.com/codex) and [Google Antigravity](https://antigravity.google) that finds the right skills, MCP servers and
libraries on GitHub for a design, motion, 3D, game, writing or research project, scores them, and installs the winners
into **that project only**.

- **A searchable database.** `index.json` lists 1,570 skills from 56 GitHub repos: web design,
  motion, video, Blender, 3D, UX, game development (Godot, Three.js, Unity, Unreal and more),
  fiction writing and worldbuilding, de-AI-ing prose, deep research, and AI image and film direction.
- **One tool per job.** 37 "slots" (video composition, web motion, Blender, game physics, terrain,
  noise and so on) each have one evaluated pick, the alternatives that lost, and why.
- **Set-up steps included.** 23 repos that need more than an install line have a guide: what to check
  first, the steps, and a first prompt to paste, each with the date it was checked.
- **Scored head to head.** Two repos that do the same job are scored 0–100, and the higher one wins.
- **Project-scoped installs.** Skills are copied into the project (`.claude/skills/` for Claude Code,
  `.agents/skills/` for Codex and Antigravity), never into a global folder, and every install is
  recorded in a lockfile with its commit and the reason.

## Requirements

- Claude Code, OpenAI Codex or Google Antigravity
- Python 3.9+ (the scripts use only the standard library)
- [GitHub CLI](https://cli.github.com/) (`gh`), signed in with `gh auth login`
- `git`

## Install

Clone it into your agent's personal skills folder so it is available in every project:

| Agent | Command | Then |
|---|---|---|
| **Claude Code** | `git clone https://github.com/PvFrozty/skill-scout ~/.claude/skills/skill-scout` | Start a new session |
| **OpenAI Codex** (CLI, IDE extension, app) | `git clone https://github.com/PvFrozty/skill-scout ~/.agents/skills/skill-scout` | Codex picks it up by itself; restart Codex if it doesn't appear |
| **Google Antigravity** (app, IDE, CLI) | `git clone https://github.com/PvFrozty/skill-scout ~/.gemini/config/skills/skill-scout` | In the CLI run `/skills reload`; otherwise start a new conversation |

**Using more than one agent?** Clone it once and link the other folders to it, so one `git pull`
updates them all:

```bash
git clone https://github.com/PvFrozty/skill-scout ~/.agents/skills/skill-scout
mkdir -p ~/.claude/skills ~/.gemini/config/skills
ln -s ~/.agents/skills/skill-scout ~/.claude/skills/skill-scout
ln -s ~/.agents/skills/skill-scout ~/.gemini/config/skills/skill-scout
```

Codex documents that it follows linked skill folders. Antigravity's docs don't say, so if the skill
doesn't show up there, clone a separate copy into `~/.gemini/config/skills/skill-scout` instead.

**Just for one project?** Put it in the project instead: `.claude/skills/skill-scout` for Claude
Code, or `.agents/skills/skill-scout` for Codex and Antigravity (both read that folder).

## Update

Ask your agent, and it checks GitHub, shows what's new, and updates:

| Agent | Say |
|---|---|
| Claude Code | `/skill-scout update` |
| OpenAI Codex | `$skill-scout update` |
| Antigravity app or CLI | `/skill-scout update` |
| Antigravity IDE (the editor) | type `@`, pick **skill-scout**, then `update` |

Or just say "update skill-scout" in plain words: every agent picks the skill from its description.

Or run it yourself:

```bash
python3 ~/.claude/skills/skill-scout/scripts/update.py --check   # is there a newer version? changes nothing
python3 ~/.claude/skills/skill-scout/scripts/update.py           # update to the latest
python3 ~/.claude/skills/skill-scout/scripts/update.py --stash   # put local edits aside first, then update
```

(Use the folder you installed into: `~/.agents/skills/...` for Codex, `~/.gemini/config/skills/...`
for Antigravity. With linked folders, one update reaches every agent.)

It only ever moves forward to GitHub's latest and never deletes your work:

- **Local edits**, such as a database you rebuilt yourself: it stops and lists them. Commit them, or
  use `--stash`, which keeps them recoverable with `git stash pop`.
- **Local commits that aren't on GitHub:** it stops; push them or rebase first.
- **A copy that wasn't installed with `git clone`:** it can't update itself, and prints the command
  to reinstall with git.

Start a new session afterwards (Codex picks up changes by itself; in the Antigravity CLI run
`/skills reload`). `update` gets the scout's own latest version; `refresh` is different: it
rebuilds the skill database from its source repos on your machine.

## Use it

Open a project and ask your agent in plain words. It reads the skill's description and uses it
when the task fits:

- "Use skill-scout to find skills for this project"
- "Which skills would help this Godot game?"
- "Is GSAP or Motion better for this landing page?"
- "Find new Lottie skills on GitHub"
- "Which skills would help me write and worldbuild a fantasy novel?"
- "List the skills installed in this project" / "Remove the web-motion skills"

To call it by name:

| Agent | How |
|---|---|
| Claude Code | `/skill-scout`, or "use skill-scout" |
| OpenAI Codex | type `$skill-scout`, or pick it from `/skills` |
| Antigravity app | type `/skill-scout` in the message box |
| Antigravity CLI | type `/skill-scout`, or run `/skills` to see every skill |
| Antigravity IDE (the editor) | type `@` in the agent panel and pick **skill-scout**; it shows as `@skill-scout` |

Antigravity calls skills differently in its three products. Its docs give `/` for the app and the
CLI, where `@` only adds files, folders, rules and past conversations. The docs don't say how the
IDE does it; the IDE itself shows a chosen skill as `@skill-scout`. If your version doesn't list it
under `@`, try `/`, or ask in plain words.

### What happens

1. **It reads your project first.** The agent runs `scripts/context.py` once. It looks at
   `package.json`, engine files (Godot, Unity, Unreal), 3D, video and art files, the skills already
   installed and the lockfile, then sorts every slot into *likely*, *maybe*, *filled*, *covered* or
   *not needed*, with the evidence. Picks are based on that, so a Godot game isn't offered a web
   animation kit and Jolt physics isn't offered to a project that already uses it.
2. **It loads only the playbook it needs.** `SKILL.md` is a short command table; each command's
   steps live in its own file under `reference/` (see [How it's built](#how-its-built)).
3. **It proposes once:** the slots the project needs as a table, plus at most three craft skills.
   **Nothing is installed until you say yes to each item.** Before installing, it reads the skill
   and flags anything that sends data out, installs packages, needs keys or touches files outside
   the project.
4. **It checks its own work.** After every install or removal, `install.py` runs `check.py` and
   says whether the lockfile matches the skill folders. A hook can run the same check
   automatically in Claude Code and Codex ([below](#the-drift-check-and-its-hook)).

## Run the scripts yourself

All scripts live in `scripts/`. Run them with `python3`, pointing `S` at wherever you installed it:

```bash
S=~/.claude/skills/skill-scout/scripts     # Codex: ~/.agents/skills/... · Antigravity: ~/.gemini/config/skills/...
```

**Read a project** (no network, changes nothing in it)

```bash
python3 $S/context.py --project /path/to/project          # a short report
python3 $S/context.py --project /path/to/project --json   # machine-readable
```

It prints the `--agent` to use, the stack it found, what's installed, every slot as likely / maybe /
filled / covered / not needed with the reason, and search keywords.

**Search the database**

```bash
python3 $S/search.py make my game run faster --project /path/to/project   # plain words; favours its tools
python3 $S/search.py godot                  # keywords work too, best first
python3 $S/search.py "game feel" --all      # every word must match
python3 $S/search.py --slot web-motion      # everything that does a slot's job
python3 $S/search.py --repo MengTo/Skills --limit 300
```

It matches whole words, knows everyday words for the catalogue's terms ("laggy" finds performance; add
your own to `words.json`), drops skills for a rival engine or 3D program, and then nudges by score and
by your notes. Each result shows the skill's own score and its repo's. When two results from different
repos do the same job, they are grouped and the better one on the average of both is marked **TOP**.

When the request is a job that needs a library, an engine or an MCP server ("bloom in a three.js scene",
"connect Claude to Godot"), the matching slot is shown first under **TOOLCHAIN**, with its pick.

**See how to set up a repo**

```bash
python3 $S/guide.py web-3d-effects              # a slot's pick, and the slot's other guides
python3 $S/guide.py Alchemist0823/three.quarks  # one repo
python3 $S/guide.py --list                      # every guide and when it was checked
```

A guide gives what to check first (versions that clash, usage data that is on by default, licence limits),
the steps, and a first prompt. `install.py` prints it too, in a preview and after an install.

**See every project at once**

```bash
python3 $S/projects.py --find ~/Projects    # first time: find the projects that use the scout
python3 $S/projects.py                      # skills, slots, drift, updates and notes for each
python3 $S/projects.py --updates            # ask GitHub whether any installed skill changed
```

**Note whether a skill helped**

```bash
python3 $S/notes.py --project /path/to/project --skill animate --verdict helped --note "fixed the menu timing"
```

The project list and the notes live in `~/.skill-scout/` on your computer (set `SKILL_SCOUT_HOME` to move
it). They are never written into a project, committed or sent anywhere.

**Score repos head to head**

```bash
python3 $S/evaluate.py greensock/gsap-skills motiondivision/motion
python3 $S/evaluate.py --slot game-terrain  # a slot's pick against its alternates
python3 $S/quality.py --skill "OWNER/REPO:path"   # one skill's own score, part by part
```

**Install into a project** (run from anywhere; `--project` is the target)

```bash
I="python3 $S/install.py --project /path/to/project"
$I --list                                                    # what is installed, which slots are open
$I --slot web-motion --dry-run                               # preview first
$I --slot web-motion --optional skills/gsap-react            # fill a slot with its pick
$I --slot web-motion --use motiondivision/motion --reason "..."   # use an alternate, with a reason
$I --skill "EL4CTEO/blender-skills:skills/blender-core"      # one skill, id from search.py
$I --slot pixel-art --companion xikhar/pixelcore             # a slot's companion (a different job)
$I --skill "OWNER/REPO:path" --accept-risk                   # only after reading the RISK lines
$I --remove web-motion                                       # remove a slot or a skill
```

Before anything is copied, the installer **scans exactly the files it fetched** and prints what it
found (see [Safety scan](#safety-scan)). A RISK finding stops the install with nothing copied;
`--accept-risk` goes ahead once you've read the lines. The level is written into the lockfile.

**Pick your agent with `--agent`** (default `claude`), so skills land where that agent looks:

```bash
$I --agent codex --slot web-motion          # OpenAI Codex
$I --agent antigravity --slot web-motion    # Google Antigravity
```

It writes only inside the project, apart from adding the project to your list in `~/.skill-scout/`:

| File | Claude Code | Codex / Antigravity |
|---|---|---|
| Copied skills (each with `.scout-source` noting `repo:path @ commit`) | `.claude/skills/<name>/` | `.agents/skills/<name>/` |
| Lockfile: slots filled, single skills, scores and reasons | `.claude/scout-stack.json` | `.agents/scout-stack.json` |
| MCP servers, for slots that are MCP servers | written to `.mcp.json` | printed for you to add: Codex in `~/.codex/config.toml`, Antigravity in its MCP settings |

A skill in its own folder is copied whole. A skill whose `SKILL.md` sits at the top of its repo brings
`SKILL.md`, the licence, `references/`, `scripts/`, `assets/`, `templates/`, and every other top-level
folder that its `SKILL.md` or `references/*.md` name as a path (`tools/`, `starters/`...). The rest of
the repo stays out, so a library's own source and build files are never copied.

It refuses to write into your home folder or any global agent folder (`~/.claude`, `~/.agents`,
`~/.codex`, `~/.gemini`).

Libraries and plugins are printed and recorded, not run, so you choose when to install them.

**Find repos that aren't in the database yet**

```bash
python3 $S/discover.py lottie --slot vector-animation   # compare finds with a slot's pick
python3 $S/discover.py --refresh                        # is every slot pick still on top?
```

Short queries (one or two words) work best.

**Update the database**

```bash
python3 $S/build_index.py                                     # rebuild every source repo
python3 $S/build_index.py --only gamedev-skills/awesome-gamedev-agent-skills
python3 $S/build_index.py --add OWNER/REPO --area "what it covers"   # add a new source
```

Each source is read with a shallow, temporary clone that is deleted afterwards. Adding or
rebuilding a source also runs the safety scan and stores the findings in `index.json`.

### Safety scan

`scan.py` reads a repo's files (it never runs them) and looks for what they could do on your machine:

| Level | What it means |
|---|---|
| **RISK** (stops an install) | npm install hooks, a download piped into a shell (`curl ... \| bash`), executables (`.exe`, `.so`, `.dylib`, `.node`...), code that runs decoded strings, changes to shell profiles, cron, launch agents or `/etc`, `rm -rf` of home or root |
| **CAUTION** (shown) | network calls, package installs, `sudo`, home-folder paths, credential files and API-key variables, shipped agent hooks or MCP servers, minified code, large encoded data, compiled or data files |
| **CLEAN** | none of these |

Tests, examples, demos and docs, and Markdown other than `SKILL.md`, are capped at CAUTION, because
the agent doesn't run them. A finding is a pattern, not a verdict: each comes with its file and line.

```bash
python3 $S/scan.py OWNER/REPO                   # scan one repo now
python3 $S/scan.py --all --write                # re-scan the whole catalogue (a few minutes)
python3 $S/scan.py --skill "OWNER/REPO:path"    # the findings for one skill's folder
```

Search results carry a `[safety ...]` tag when a skill's own folder has findings.

### The drift check and its hook

`check.py` compares a project's lockfile with the skill folders actually there. It changes nothing.

```bash
python3 $S/check.py --project /path/to/project             # exit 0 in step, 1 drift
python3 $S/check.py --project /path/to/project --updates   # also: skills whose own files changed on GitHub
python3 $S/check.py --project /path/to/project --json
```

It reports skills in the lockfile whose folder is gone, folders copied by the scout that the lockfile
doesn't list, folders from a different commit than recorded, folders without a `SKILL.md`, slots
naming a skill that isn't there, and MCP servers missing from `.mcp.json`. The playbook
`reference/check.md` gives the fix for each.

**Optional hook.** To have the check run by itself after the agent runs a scout install command:

```bash
python3 $S/hooks.py status --project /path/to/project
python3 $S/hooks.py on  --project /path/to/project --agent claude   # or codex
python3 $S/hooks.py off --project /path/to/project --agent claude   # or codex
```

| Agent | Where the hook goes | Notes |
|---|---|---|
| Claude Code | `.claude/settings.local.json` in the project | per person, not committed; loads in the next session |
| OpenAI Codex | `.codex/hooks.json` in the project | Codex runs project hooks only in a trusted project, after you trust the hook (`/hooks`) |
| Google Antigravity | none | Antigravity has no hooks; the installer's own check covers installs |

The hook is a `PostToolUse` entry on shell commands. It stays quiet for every other command, and for
scout installs it adds one line for the agent: a confirmation, or the drift. Other settings and hooks
in those files are kept, and `off` removes only the scout's entry. The entry names this machine's
path to `check.py`, so run `hooks.py on` again on another computer.

### Notes for Codex and Antigravity

- The scripts reach GitHub through `gh` and `git`. If your agent runs commands in a sandbox
  without network access, approve network access when it asks, or the search for new repos,
  scoring and installs will fail. (Searching the database with `search.py` works offline.)
- `install.py` copies skills with `git`. On a Mac where `git` says the Xcode licence hasn't been
  accepted, run `sudo xcodebuild -license` once.
- Some slots are Claude Code plugins or name always-on Claude skills (`impeccable`, `hyperframes`).
  In other agents the scout skips those and checks the skills your agent already has.

## How it's built

Borrowed from the structure of the [impeccable](https://impeccable.style) skill:

- **A short `SKILL.md` with a command table.** The agent reads the rules and the table every time;
  the detailed steps for each command load only when that command runs. That keeps the agent's
  context small and each playbook focused.
- **A context script that runs first.** `context.py` reads the project once per session, so every
  later step works from the same facts.
- **A check after the work.** `check.py` confirms the result, run by the installer every time and
  by an optional hook.

| Command | Playbook | Script |
|---|---|---|
| (setup) | `SKILL.md` | `context.py` |
| search | `reference/search.md` | `search.py` |
| toolchain | `reference/toolchain.md` | (uses `context.py` and `slots.json`) |
| evaluate | `reference/evaluate.md` | `evaluate.py` |
| install | `reference/install.md` | `install.py` |
| guide | `reference/guide.md` | `guide.py` |
| discover | `reference/discover.md` | `discover.py` |
| refresh | `reference/refresh.md` | `build_index.py`, `discover.py --refresh` |
| scan | `reference/scan.md` | `scan.py` |
| list / remove | `reference/manage.md` | `install.py --list`, `--remove` |
| projects | `reference/projects.md` | `projects.py` |
| notes | `reference/notes.md` | `notes.py` |
| check | `reference/check.md` | `check.py` |
| hooks | `reference/hooks.md` | `hooks.py` |
| update | `reference/update.md` | `update.py` |

## The rules it follows

1. **One repo per job.** A filled slot refuses a second repo.
2. **Two candidates, keep the top.** The higher score wins. If the gap is under 5 points, it's
   decided on project fit (stack already in use, licence, output) and the reason is written down.
3. **The loser needs a reason**: a slot override that applies to this project, or `--reason`.
   A slot's **companions** aren't losers: they do a different job in the same area and need no reason.
4. **Same tool isn't the same job.** A craft recipe that *uses* GSAP isn't a duplicate of the GSAP
   knowledge pack; a second general GSAP guide is.
5. **Project only.** The installer refuses your home folder and the global agent folders.
6. **Prefer what's already on.** If a skill you already have covers a slot, nothing rival is added.
7. **A yes per item.** Nothing is installed without your OK for that item.
8. **Read before copying.** Every repo is safety-scanned when it's added and again before install;
   a RISK finding needs your yes.

## How repos are scored

Every repo is scored 0–100 with the same weights, so any two are comparable:

| Part | Points | How |
|---|---:|---|
| Popularity | 30 | log of stars (100k stars = full marks) |
| Activity | 25 | days since the last push (≤30 days = 25) |
| Agent fit | 20 | ships a SKILL.md 20 · Claude plugin or MCP server 15 · plain library 5 |
| Licence | 15 | permissive 15 · copyleft 8 · missing or custom 3 |
| Releases | 10 | a release in the last year 10 · any release 5 · none 0 |

Each skill also gets its own 0–100 score, in `quality.json`, so a thin skill in a famous repo doesn't ride
on the stars: when to use it (20), depth (25), code, steps, examples and checks (25), supporting files (10),
working links (10) and safety (10). It measures how well a skill is put together, not whether it's right.

Archived, disabled and forked repos are left out. The score breaks ties; it doesn't prove one skill
is better, so close calls are read side by side.

## The slots

| Slot | Current pick | When it's needed |
|---|---|---|
| `video-composition` | heygen-com/hyperframes | Any video, explainer, launch film, social clip or title sequence |
| `web-motion` | greensock/gsap-skills | Motion inside a web page or HTML video frames |
| `reference-rebuild` | lovisdotio/motion2code | "Make it move like this" with a reference video |
| `video-review` | bradautomates/claude-video | Checking motion rather than stills |
| `page-capture` | ChromeDevTools/chrome-devtools-mcp | Checking web motion in a real browser |
| `screen-demo` | getopenscreen/openscreen | Demos and launch clips from a real app on screen |
| `blender-knowledge` | EL4CTEO/blender-skills | Characters, product shots or scenes made in Blender |
| `blender-live` | EL4CTEO/rust-blender-mcp | Only when someone works in the Blender UI alongside the agent |
| `web-3d` | mrdoob/three.js | WebGL scenes and 3D inside a page |
| `web-3d-effects` | pmndrs/postprocessing | Bloom, depth of field, god rays or a grade over a three.js scene |
| `vector-animation` | LottieFiles/dotlottie-web | Lottie animations |
| `compositing` | storytold/effectcraft | Compositing and VFX passes |
| `browser-media-io` | Vanilagy/mediabunny | Encoding video in the browser |
| `beat-sync` | librosa/librosa | Music-driven edits |
| `web-audio` | Tonejs/Tone.js | Music and sound made in code in the browser |
| `captions` | SYSTRAN/faster-whisper | Videos with speech |
| `local-ai-generation` | artokun/comfyui-mcp | Optional: local image and video generation |
| `media-transcode` | FFmpeg/FFmpeg | Encoding and conversion outside the renderer |
| `ai-3d-generation` | openai/shap-e | Optional: placeholder 3D models |
| `ai-auto-rigging` | VAST-AI-Research/SkinTokens | Optional: rigging many models on a strong NVIDIA card |
| `vrm-avatar` | nanocle/Charakuru | Optional: a VRM avatar from one character picture (custom licence, paid Tripo plan) |
| `game-engine` | godotengine/godot | A new game with no engine chosen |
| `godot-live` | hi-godot/godot-ai | Only when someone works in the open Godot editor alongside the agent |
| `unity-live` | CoplayDev/unity-mcp | Only when someone works in the open Unity editor alongside the agent |
| `game-physics` | jrouwe/JoltPhysics | 3D games that need real physics |
| `game-terrain` | TokisanGames/Terrain3D | Large outdoor Godot 4 worlds made in the editor |
| `game-voxel` | Zylann/godot_voxel | Minecraft-like or destructible terrain in Godot 4 |
| `game-noise` | Auburn/FastNoiseLite | Procedural generation: heightmaps, biomes, clouds |
| `game-procedural-textures` | RodZill4/material-maker | Custom materials without hand-painting |
| `game-particles` | effekseer/Effekseer | Effects beyond the engine's built-in particles |
| `game-pathfinding` | isaac-mason/recast-navigation-js | Pathfinding in browser games or custom engines |
| `game-skeletal-animation` | guillaumeblanc/ozz-animation | Only custom C++ engines without their own animation |
| `mesh-optimization` | zeux/meshoptimizer | Assets too heavy for web or mobile, or LODs |
| `game-multiplayer` | colyseus/colyseus | Real-time online multiplayer for web games |
| `pixel-art` | diivi/aseprite-mcp | 2D pixel-art games |
| `native-render-framework` | ConfettiFX/The-Forge | Only engines built from scratch |
| `search-trends` | meka-im/google-trends-for-agent | Picking keywords, names or topics by real search interest |

Each slot in `slots.json` also lists its losing alternates with `lost_because`, and `overrides`:
the specific cases where an alternate is the right choice.

A slot can also list **companions**: repos that do a different job in the same area, so they are not
rivals of the pick and install with or without it. `pixel-art` has three: `xikhar/pixelcore` (pixel art
drawn in code), `cayden970207/nb3-pixel-character-craft` (character sprite sheets from an image
model, early) and `0x0funky/agent-sprite-forge` (sprites, maps and media from an image model).
`web-3d` has two: `pmndrs/drei`, ready-made
helpers for React Three Fiber, and `StarKnightt/world-taste`, art direction and a browser check for
three.js worlds (early).
`search.py --slot pixel-art` lists companions that are skills, and `install.py --list` shows them under their slot.

## Files

| File | What it is |
|---|---|
| `SKILL.md` | The setup, the rules and the command table the agent reads every time |
| `reference/` | One playbook per command, loaded only when that command runs |
| `index.json` | The skill database. Search it with `search.py`; it's too big to read whole |
| `sources.json` | The GitHub repos the database is built from |
| `slots.json` | The toolchain: one pick per job, its alternates, overrides and companions |
| `guides/` | Set-up steps for repos that need more than an install line, one file per repo |
| `quality.json` | Each skill's own score, made by `quality.py` |
| `words.json` | Everyday words and what the catalogue calls them, used by search |
| `scripts/` | `context`, `search`, `evaluate`, `install`, `guide`, `scan`, `check`, `projects`, `notes`, `quality`, `hooks`, `update`, `discover`, `build_index`, and their helpers |
| `tests/` | Run with `python3 -m unittest discover tests`; GitHub runs them on every push |

## Contributing

Run `python3 -m unittest discover tests` before a pull request (no network or packages needed). Search is
measured by the plain-English requests in `tests/search_cases.json`: if it misses something you asked for,
add that request to `tuning` there (or to `slots`, if it needs a tool rather than a skill).

Suggestions for new source repos or better slot picks are welcome. Open an issue or a pull request
with the repo, what job it does, and its `evaluate.py` score.

## Licence

MIT, see [LICENSE](LICENSE). `index.json` holds names, short descriptions and paths taken from
other public repos, each with its source repo; those skills keep their own licences, so check a
skill's repo before you use it.
