---
repo: bevyengine/bevy
slot: game-engine
checked: 2026-12-27
---
# bevyengine/bevy

Good for: a team that writes Rust and wants a code-only engine.

## Before you start

- **Breaking changes:** a new version comes about every three months, and its own README says to use it only if you accept that. Pin the version.
- **No editor:** scenes are made in code or loaded from files.

## Set up

1. Install Rust with rustup, then create a project:
   ```bash
   cargo new my-game
   cd my-game
   cargo add bevy
   ```
2. Follow the Quick Start on bevy.org for the faster build settings. The first build takes a while.

## First prompt

```
Make a Bevy app with one player that moves with the arrow keys on a flat ground.
Use the Bevy version in Cargo.toml, and check every API against that version's docs.
```
