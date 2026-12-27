---
repo: godotengine/godot
slot: game-engine
checked: 2026-12-27
---
# godotengine/godot

Good for: full 2D and 3D games for desktop, phones and the web, with a free editor.

## Before you start

- **Don't switch versions close to a release.** 4.8 came out in December 2026. Finish the current release first, then test the new version on a copy of the project.
- **C#:** needs the .NET version of the editor. Check the export targets for C# before you choose it.

## Set up

1. Download the editor from godotengine.org. It needs no installer.
2. Create a project, choose the renderer (Mobile or Compatibility for phones and web), and put it in git.
3. For 3D physics, set Project Settings > Physics > 3D > Physics Engine to Jolt.
4. Add skills with the scout: `search.py godot --project <PROJECT>`.

## First prompt

To test a newer Godot version, in a copy of the project:

```
This is a copy for testing a newer Godot version. Open it, list every new error and warning,
and tell me which ones would affect players. Change nothing yet.
```
