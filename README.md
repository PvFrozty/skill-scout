# Skill Scout

A [Claude Code](https://claude.com/claude-code) skill that finds the right skills, MCP servers and
libraries on GitHub for a design, motion, 3D or game project, scores them, and installs the winners
into **that project only**.

- **A searchable database.** `index.json` lists 1,261 skills from 31 GitHub repos: web design,
  motion, video, Blender, 3D, UX and game development (Godot, Three.js, Unity, Unreal and more).
- **One tool per job.** 29 "slots" (video composition, web motion, Blender, game physics, terrain,
  noise and so on) each have one evaluated pick, the alternatives that lost, and why.
- **Scored head to head.** Two repos that do the same job are scored 0–100, and the higher one wins.
- **Project-scoped installs.** Skills are copied into `<project>/.claude/skills/`, never into your
  global `~/.claude`, and every install is recorded in a lockfile with its commit and the reason.

## Requirements

- Claude Code
- Python 3.9+ (the scripts use only the standard library)
- [GitHub CLI](https://cli.github.com/) (`gh`), signed in with `gh auth login`
- `git`

## Install

Clone it into your personal skills folder so it is available in every project:

```bash
git clone https://github.com/PvFrozty/skill-scout ~/.claude/skills/skill-scout
```

Start a new Claude Code session and the skill is picked up automatically.

## Use it

Just ask Claude, in a project folder:

- "Use skill-scout to find skills for this project"
- "Which skills would help this Godot game?"
- "Is GSAP or Motion better for this landing page?"
- "Find new Lottie skills on GitHub"
- "List the skills installed in this project" / "Remove the web-motion skills"

Claude reads the project, works out which slots it needs, searches the database, and proposes a
short list: the toolchain slots as a table plus at most three craft skills. **Nothing is installed
until you say yes to each item.** Before installing, it reads the skill and flags anything that
sends data out, installs packages, needs keys or touches files outside the project.

## Run the scripts yourself

All scripts live in `scripts/`. Run them with `python3`:

```bash
S=~/.claude/skills/skill-scout/scripts
```

**Search the database**

```bash
python3 $S/search.py godot                  # any of the words, best first
python3 $S/search.py "game feel" --all      # every word must match
python3 $S/search.py --slot web-motion      # everything that does a slot's job
python3 $S/search.py --repo MengTo/Skills --limit 300
```

When two results from different repos do the same job, they are grouped and the one from the
higher-scoring repo is marked **TOP**.

**Score repos head to head**

```bash
python3 $S/evaluate.py greensock/gsap-skills motiondivision/motion
python3 $S/evaluate.py --slot game-terrain  # a slot's pick against its alternates
```

**Install into a project** (run from anywhere; `--project` is the target)

```bash
I="python3 $S/install.py --project /path/to/project"
$I --list                                                    # what is installed, which slots are open
$I --slot web-motion --dry-run                               # preview first
$I --slot web-motion --optional skills/gsap-react            # fill a slot with its pick
$I --slot web-motion --use motiondivision/motion --reason "..."   # use an alternate, with a reason
$I --skill "EL4CTEO/blender-skills:skills/blender-core"      # one skill, id from search.py
$I --remove web-motion                                       # remove a slot or a skill
```

It writes only inside the project:

| File | What it holds |
|---|---|
| `.claude/skills/<name>/` | the copied skill, with `.scout-source` noting `repo:path @ commit` |
| `.mcp.json` | MCP server entries, for slots that are MCP servers |
| `.claude/scout-stack.json` | the lockfile: slots filled, single skills, scores and reasons |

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

Each source is read with a shallow, temporary clone that is deleted afterwards.

## The rules it follows

1. **One repo per job.** A filled slot refuses a second repo.
2. **Two candidates, keep the top.** The higher score wins. If the gap is under 5 points, it's
   decided on project fit (stack already in use, licence, output) and the reason is written down.
3. **The loser needs a reason**: a slot override that applies to this project, or `--reason`.
4. **Same tool isn't the same job.** A craft recipe that *uses* GSAP isn't a duplicate of the GSAP
   knowledge pack; a second general GSAP guide is.
5. **Project only.** The installer refuses your home folder and anything inside `~/.claude`.
6. **Prefer what's already on.** If a skill you already have covers a slot, nothing rival is added.
7. **A yes per item.** Nothing is installed without your OK for that item.
8. **Read before copying.** Skills are read and flagged before they're installed.

## How repos are scored

Every repo is scored 0–100 with the same weights, so any two are comparable:

| Part | Points | How |
|---|---:|---|
| Popularity | 30 | log of stars (100k stars = full marks) |
| Activity | 25 | days since the last push (≤30 days = 25) |
| Agent fit | 20 | ships a SKILL.md 20 · Claude plugin or MCP server 15 · plain library 5 |
| Licence | 15 | permissive 15 · copyleft 8 · missing or custom 3 |
| Releases | 10 | a release in the last year 10 · any release 5 · none 0 |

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
| `blender-live` | ahujasid/mcp-for-blender | Only when someone works in the Blender UI alongside the agent |
| `web-3d` | mrdoob/three.js | WebGL scenes and 3D inside a page |
| `vector-animation` | LottieFiles/dotlottie-web | Lottie animations |
| `compositing` | storytold/effectcraft | Compositing and VFX passes |
| `browser-media-io` | Vanilagy/mediabunny | Encoding video in the browser |
| `beat-sync` | librosa/librosa | Music-driven edits |
| `captions` | SYSTRAN/faster-whisper | Videos with speech |
| `local-ai-generation` | artokun/comfyui-mcp | Optional: local image and video generation |
| `media-transcode` | FFmpeg/FFmpeg | Encoding and conversion outside the renderer |
| `ai-3d-generation` | openai/shap-e | Optional: placeholder 3D models |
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

Each slot in `slots.json` also lists its losing alternates with `lost_because`, and `overrides`:
the specific cases where an alternate is the right choice.

## Files

| File | What it is |
|---|---|
| `SKILL.md` | The instructions Claude follows |
| `index.json` | The skill database. Search it with `search.py`; it's too big to read whole |
| `sources.json` | The GitHub repos the database is built from |
| `slots.json` | The toolchain: one pick per job, its alternates and overrides |
| `scripts/` | `search`, `evaluate`, `discover`, `build_index`, `install` |

## Contributing

Suggestions for new source repos or better slot picks are welcome. Open an issue or a pull request
with the repo, what job it does, and its `evaluate.py` score.

## Licence

MIT, see [LICENSE](LICENSE). `index.json` holds names, short descriptions and paths taken from
other public repos, each with its source repo; those skills keep their own licences, so check a
skill's repo before you use it.
