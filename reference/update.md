# update: get the latest skill-scout

Load when the user asks to update or upgrade skill-scout itself ("/skill-scout update", "$skill-scout update", "@skill-scout update", "update the scout", "is there a newer skill-scout?").

This updates the scout's own code, playbooks and published database from GitHub. It is not `refresh` ([refresh.md](refresh.md)), which rebuilds the database locally from its source repos, and it doesn't touch skills installed in projects (for those, `check.py --updates`).

## Steps

1. Check first; it fetches but changes nothing:
   ```bash
   python3 $SCOUT/scripts/update.py --check
   ```
   Pass its output through: installed version, latest version, and the new commits.
2. Up to date: say so in one line and stop.
3. A newer version: the user asking to update is the yes. Run:
   ```bash
   python3 $SCOUT/scripts/update.py
   ```
4. If it refuses, report why and the choices; don't work around it:
   - **Local edits** (often `index.json` after a local refresh): the user can commit them, or update with `--stash`, which keeps them recoverable with `git stash pop`. Use `--stash` only after the user picks it.
   - **Local commits not on GitHub:** they push them or rebase first. Don't reset or force anything.
   - **Not a git checkout:** pass on the reinstall command it prints; run it only with the user's yes.
   - **Fetch failed:** network, `gh`/git sign-in, or on a Mac the Xcode licence (`sudo xcodebuild -license`, which the user runs).
5. After an update, say what changed (its commit list) and that the agent loads the new SKILL.md in its next session (Claude Code: new session; Codex: automatic, restart if not; Antigravity CLI: `/skills reload`). For this session, read the updated SKILL.md and playbooks before using them again.
