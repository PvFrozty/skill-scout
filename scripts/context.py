#!/usr/bin/env python3
"""Read a project once and say which slots it likely needs. Run it first, once per session.

Usage:
  context.py --project PATH            # a short report for the agent
  context.py --project PATH --json     # the same, machine-readable

Never writes in the project. Reads: package.json, requirements.txt, pyproject.toml, engine and stack files
(Godot, Unity, Unreal, .csproj, Cargo.toml, go.mod), asset files by extension, the skills already in
.claude/skills and .agents/skills, .mcp.json, and the scout lockfile. Standard library only; no network.
The last update check and your "did it help?" notes come from ~/.skill-scout (see state.py), which also
remembers that this project uses the scout.

Prints: the agent to pass to install.py as --agent, the stack found, what is installed, every slot sorted
into likely / maybe / covered / not needed with the evidence, and keywords for search.py.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import guide  # noqa: E402
import state  # noqa: E402

SLOTS = json.load(open(os.path.join(ROOT, "slots.json")))["slots"]
SKIP_DIRS = {".git", "node_modules", ".godot", ".import", "Library", "Temp", "obj", "bin", "build", "dist",
             ".venv", "venv", "__pycache__", ".next", ".nuxt", ".cache", "target", "Intermediate", "Saved",
             "DerivedData", ".gradle", "Pods", "release"}
MAX_FILES = 40000
MAX_DEPTH = 5


# ---------- reading the project ----------
def walk(project):
    """Count files by extension and remember a few names, without wandering into build or vendor folders."""
    exts, names, seen = {}, [], 0
    base_depth = project.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(project):
        depth = dirpath.count(os.sep) - base_depth
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not (d.startswith(".") and d not in (".claude", ".agents", ".codex"))]
        if depth >= MAX_DEPTH:
            dirnames[:] = []
        for f in filenames:
            seen += 1
            ext = os.path.splitext(f)[1].lower()
            exts[ext] = exts.get(ext, 0) + 1
            if len(names) < 4000:
                names.append(os.path.relpath(os.path.join(dirpath, f), project))
        if seen > MAX_FILES:
            break
    return exts, names, seen > MAX_FILES


def read(path, limit=400000):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def node_deps(project):
    deps = set()
    for rel in ("package.json",):
        p = os.path.join(project, rel)
        if os.path.exists(p):
            try:
                pj = json.load(open(p))
            except (ValueError, OSError):
                continue
            for k in ("dependencies", "devDependencies", "peerDependencies"):
                deps |= set((pj.get(k) or {}).keys())
    return deps


def py_deps(project):
    text = read(os.path.join(project, "requirements.txt")) + "\n" + read(os.path.join(project, "pyproject.toml"))
    return {m.lower() for m in re.findall(r"(?m)^\s*\"?([A-Za-z0-9_.\-]+)", text)}


def find_godot(project, names):
    """Every project.godot (a repo may hold several Godot projects)."""
    return [os.path.join(project, n) for n in names if os.path.basename(n) == "project.godot"]


def skills_in(project, base):
    root = os.path.join(project, base, "skills")
    out = []
    if os.path.isdir(root):
        for n in sorted(os.listdir(root)):
            d = os.path.join(root, n)
            if os.path.isdir(d):
                src = read(os.path.join(d, ".scout-source")).strip()
                out.append({"name": n, "scout": bool(src), "source": src or None})
    return out


def lockfiles(project):
    out = {}
    for base in (".claude", ".agents"):
        p = os.path.join(project, base, "scout-stack.json")
        if os.path.exists(p):
            try:
                out[base] = json.load(open(p))
            except ValueError:
                out[base] = {"error": "not valid JSON"}
    return out


def which_agent(project, env):
    """The agent to pass to install.py. Prefer what the session says, then what the project already uses."""
    if env.get("CLAUDECODE") or env.get("CLAUDE_PROJECT_DIR"):
        return "claude", "running in Claude Code"
    if env.get("CODEX_HOME") or env.get("CODEX_SANDBOX") or env.get("CODEX_THREAD_ID"):
        return "codex", "running in Codex"
    has_claude = os.path.isdir(os.path.join(project, ".claude"))
    has_agents = os.path.isdir(os.path.join(project, ".agents"))
    has_codex = os.path.isdir(os.path.join(project, ".codex"))
    if has_agents and not has_claude:
        return ("codex" if has_codex else "antigravity"), "the project has .agents/ (Codex or Antigravity)"
    if has_claude:
        return "claude", "the project has .claude/"
    return "claude", "no agent folder yet: use the agent you are running in (claude, codex or antigravity)"


# ---------- signals ----------
def detect(project):
    exts, names, capped = walk(project)
    deps = node_deps(project)
    pdeps = py_deps(project)
    lower = [n.lower() for n in names]
    has = lambda *e: sum(exts.get(x, 0) for x in e)
    dep = lambda *d: [x for x in d if x in deps or any(k.startswith(x) for k in deps)]
    named = lambda *words: [n for n in names if any(w in n.lower() for w in words)][:3]

    godot = find_godot(project, names)
    godot_text = "\n".join(read(g) for g in godot)
    stack = {
        "godot": bool(godot),
        "godot_csharp": bool(godot) and has(".csproj", ".cs") > 0,
        "godot_jolt": "Jolt" in godot_text,
        "unity": any(n.replace("\\", "/").endswith("ProjectSettings/ProjectVersion.txt") for n in names),
        "unreal": has(".uproject") > 0,
        "web": bool(deps & {"react", "vue", "svelte", "astro", "next", "nuxt", "vite", "@sveltejs/kit", "solid-js"}),
        "three": bool(dep("three", "@react-three/fiber", "@babylonjs/core", "babylonjs", "playcanvas")),
        "remotion": bool(dep("remotion", "@remotion/")),
        "hyperframes": bool(dep("hyperframes", "@hyperframes/")) or any("hyperframes" in n for n in lower),
        "blender": has(".blend") > 0 or any("blender" in n for n in lower),
        "python": bool(pdeps) or has(".py") > 0,
        "rust": os.path.exists(os.path.join(project, "Cargo.toml")),
        "go": os.path.exists(os.path.join(project, "go.mod")),
        "dotnet": has(".csproj", ".sln") > 0,
        "cpp": has(".cpp", ".hpp", ".cc") > 0 and os.path.exists(os.path.join(project, "CMakeLists.txt")),
        "mobile": any(n.endswith(("Info.plist", "AndroidManifest.xml", ".xcodeproj/project.pbxproj")) for n in names)
                  or any(re.search(r'platform="(iOS|Android)"', read(os.path.join(project, n)))
                         for n in names if os.path.basename(n) == "export_presets.cfg"),
    }
    engine = "godot" if stack["godot"] else "unity" if stack["unity"] else "unreal" if stack["unreal"] else None
    game = bool(engine) or (stack["three"] and bool(named("game", "player", "level", "enemy")))
    video_tools = stack["remotion"] or stack["hyperframes"] or bool(dep("@ffmpeg/", "fluent-ffmpeg"))
    footage = has(".mp4", ".mov", ".webm")
    video = video_tools or footage >= 3
    models = has(".glb", ".gltf", ".fbx", ".obj")

    ev = {}  # slot id -> (verdict, evidence)

    def put(slot, verdict, why):
        ev[slot] = (verdict, why)

    # video
    if video:
        v = "likely" if video_tools else "maybe"
        put("video-composition", v, ("video tooling in the project" if video_tools else f"{footage} video files, but no video tooling: only if you make videos") +
            (" (Remotion found: see the slot's alongside override)" if stack["remotion"] else ""))
        put("video-review", v, "the project makes video" if video_tools else "only if you make videos")
        put("captions", "maybe", "only if the videos have speech")
        put("beat-sync", "maybe", "only for music-driven edits")
        put("media-transcode", "maybe", "only if encoding happens outside the renderer")
    # web
    motion = dep("gsap", "framer-motion", "motion", "animejs", "@motionone/")
    if stack["web"] or motion:
        put("web-motion", ("maybe" if engine else "likely") if not motion else "covered",
            f"web app ({', '.join(sorted(deps & {'react','vue','svelte','astro','next','vite'})) or 'web'})" if not motion
            else f"motion library already in package.json: {', '.join(motion)}")
        put("page-capture", "maybe", "check web motion in a real browser")
    if stack["three"]:
        other = dep("@babylonjs/core", "babylonjs", "playcanvas")
        put("web-3d", "covered" if dep("three") or other else "likely",
            "three.js already in package.json" if dep("three") else f"{other[0]} already in package.json" if other else "3D in the browser")
        if dep("three"):
            fx = dep("postprocessing", "@react-three/postprocessing")
            put("web-3d-effects", "covered" if fx else "maybe",
                f"{fx[0]} already in package.json" if fx else "only if the scene needs bloom, focus blur or a grade")
    lottie = dep("lottie-web", "@lottiefiles/", "lottie-react") or has(".lottie")
    if lottie:
        put("vector-animation", "covered" if dep("@lottiefiles/dotlottie-web") else "likely", "Lottie in the project")
    # 3D content
    if stack["blender"]:
        put("blender-knowledge", "likely", f"Blender files or scripts ({', '.join(named('blender', '.blend')[:2]) or 'found'})")
    if models:
        put("mesh-optimization", "covered" if dep("meshoptimizer", "gltfpack", "@gltf-transform/") else "maybe",
            f"{models} 3D model files" + ("; meshoptimizer or glTF-Transform already in package.json"
                                          if dep("meshoptimizer", "gltfpack", "@gltf-transform/") else "; needed for web or mobile budgets"))
    # games
    if engine:
        put("game-engine", "covered", f"the project is built on {engine.title()}")
    if engine in ("godot", "unity"):
        put(f"{engine}-live", "maybe", f"only if someone works in the open {engine.title()} editor with the agent")
    if engine == "godot":
        put("game-physics", "covered", "Godot 4.4+ has Jolt built in" + (" and the project uses it" if stack["godot_jolt"]
                                                                      else ": set Physics > 3D > Physics Engine to Jolt"))
        put("game-noise", "covered", "Godot has FastNoiseLite built in")
        put("game-pathfinding", "not", "Godot has its own navigation")
        put("game-particles", "not", "Godot's particles cover most effects")
        put("game-skeletal-animation", "not", "Godot has its own animation system")
        terrain = named("terrain", "heightmap")
        put("game-terrain", "maybe" if terrain else "not",
            "terrain files found: Terrain3D suits editor-built worlds, not ground made by your own code" if terrain
            else "no terrain files found")
        if any("voxel" in n for n in lower):
            put("game-voxel", "maybe", "voxel files found")
    elif engine in ("unity", "unreal"):
        for s in ("game-physics", "game-pathfinding", "game-skeletal-animation", "game-particles"):
            put(s, "not", f"built into {engine.title()}")
    elif stack["three"] and game:
        put("game-physics", "likely" if not dep("jolt-physics", "@dimforge/rapier3d", "cannon-es", "ammo.js") else "covered",
            "browser game: see the slot's JavaScript override")
        put("game-pathfinding", "covered" if dep("recast-navigation") else "maybe", "browser game with characters")
        put("game-particles", "covered" if dep("three.quarks") else "maybe",
            "three.quarks already in package.json" if dep("three.quarks") else "only for effects: see the slot's three.js override")
        put("web-audio", "covered" if dep("tone") else "maybe",
            "Tone.js already in package.json" if dep("tone") else "only for music or sound made in code")
        put("page-capture", "maybe", "let the agent play the game: see the slot's override for games")
        if dep("colyseus", "socket.io", "@geckos.io/"):
            put("game-multiplayer", "covered" if dep("colyseus") else "maybe", "networking library in package.json")
    if stack["cpp"] and not engine:
        put("native-render-framework", "maybe", "C++ project without an engine")
    if has(".aseprite", ".ase"):
        put("pixel-art", "likely", "Aseprite files found")
    for s in SLOTS:
        ev.setdefault(s["id"], ("not", "no signal in the project; only on request"))

    keywords = []
    if engine:
        keywords += [engine, "game feel"]
        if stack["godot_csharp"]:
            keywords.append("godot csharp")
    if stack["mobile"]:
        keywords.append("mobile")
    if stack["blender"]:
        keywords += ["blender", "rigging"]
    if stack["web"]:
        keywords += ["landing", "animation"]
    if stack["three"]:
        keywords.append("threejs")
    if video:
        keywords += ["video", "captions"]
    return {"stack": stack, "engine": engine, "game": game, "video": video, "file_count_capped": capped,
            "slots": ev, "search": keywords[:6]}


# ---------- report ----------
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--project", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    project = os.path.realpath(os.path.expanduser(a.project))
    if not os.path.isdir(project):
        sys.exit(f"no such folder: {project}")

    found = detect(project)
    agent, agent_why = which_agent(project, os.environ)
    installed = {b: skills_in(project, b) for b in (".claude", ".agents")}
    locks = lockfiles(project)
    filled = {}
    for base, lock in locks.items():
        for sid, e in (lock.get("slots") or {}).items():
            filled[sid.split("+")[0]] = f"{e.get('repo')} ({base}/scout-stack.json)"
    mcp = []
    p = os.path.join(project, ".mcp.json")
    if os.path.exists(p):
        try:
            mcp = sorted((json.load(open(p)).get("mcpServers") or {}).keys())
        except ValueError:
            mcp = ["(.mcp.json is not valid JSON)"]

    slots = {}
    for sid, (verdict, why) in found["slots"].items():
        if sid in filled:
            verdict, why = "filled", f"installed: {filled[sid]}"
        slots[sid] = {"verdict": verdict, "why": why}

    last, unnoted = None, []
    if any(i["scout"] for items in installed.values() for i in items) or locks:
        state.remember(project)
        import notes
        import check
        last = check.last_updates(project)
        unnoted = [s["name"] for s in notes.pending(project)]
    out = {"updates": last, "no_note_yet": unnoted, "project": project, "agent": agent, "agent_why": agent_why, "stack": [k for k, v in found["stack"].items() if v],
           "engine": found["engine"], "installed": installed, "mcp_servers": mcp,
           "lockfiles": sorted(locks), "slots": slots, "search": found["search"],
           "note": "file scan stopped early: a very large project" if found["file_count_capped"] else None}
    if a.json:
        print(json.dumps(out, indent=2))
        return

    print(f"PROJECT  {project}")
    print(f"AGENT    --agent {agent}   ({agent_why})")
    print(f"STACK    {', '.join(out['stack']) or 'nothing recognised'}" + (f"   engine: {found['engine']}" if found["engine"] else ""))
    for base, items in installed.items():
        if items:
            scout = [i["name"] for i in items if i["scout"]]
            other = [i["name"] for i in items if not i["scout"]]
            print(f"SKILLS   {base}/skills: " + ", ".join(scout + [f"{n} (not from the scout)" for n in other]))
    if mcp:
        print(f"MCP      {', '.join(mcp)}")
    print(f"LOCKFILE {', '.join(b + '/scout-stack.json' for b in out['lockfiles']) or 'none yet'}")
    if any(i["scout"] for items in installed.values() for i in items):
        if not last:
            print("UPDATES  never checked: python3 $SCOUT/scripts/check.py --project <PROJECT> --updates")
        else:
            new = [f for f in last["findings"] if f["kind"] == "update"]
            print(f"UPDATES  {len(new)} available" + (": " + ", ".join(os.path.basename(f["where"]) for f in new) if new else "")
                  + f" (checked {last['checked']}; ask again with check.py --updates)")
    if unnoted:
        print("NOTES    no \"did it help?\" note yet: " + ", ".join(unnoted))
    order = ["likely", "maybe", "filled", "covered"]
    for v in order:
        rows = [(s, d["why"]) for s, d in slots.items() if d["verdict"] == v]
        if rows:
            print(f"\n{v.upper()}")
            for s, why in rows:
                print(f"  {s:26} {why}")
    have_guide = [s["id"] for s in SLOTS if slots[s["id"]]["verdict"] in ("likely", "maybe", "filled", "covered")
                  and any(guide.load(r) for r in guide.repos_in(s))]
    if have_guide:
        print(f"\nGUIDES   set-up steps for: {', '.join(have_guide)}   (python3 $SCOUT/scripts/guide.py <slot>)")
    rest = [s for s, d in slots.items() if d["verdict"] == "not"]
    print(f"\nNOT NEEDED  {', '.join(rest)}")
    if found["search"]:
        print(f"\nSEARCH   " + " | ".join(found["search"]) + "   (python3 $SCOUT/scripts/search.py <words> --project <PROJECT>)")
    if out["note"]:
        print(f"NOTE     {out['note']}")


if __name__ == "__main__":
    main()
