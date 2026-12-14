# scan: what would a repo's files do on this machine?

Load when the user asks whether a repo or skill is safe, before installing anything that shows a safety tag, or after adding a source.

`scan.py` reads files; it never runs them. Every repo is scanned when `build_index.py` adds or rebuilds it, and the findings are stored on the repo in `index.json`. `install.py` scans again, on exactly the files it is about to copy.

```bash
python3 $SCOUT/scripts/scan.py OWNER/REPO               # scan one repo now (temporary clone)
python3 $SCOUT/scripts/scan.py OWNER/REPO --write       # ... and record it in index.json
python3 $SCOUT/scripts/scan.py --all --write            # the whole catalogue, a few minutes
python3 $SCOUT/scripts/scan.py --skill "OWNER/REPO:path"  # recorded findings for one skill's folder
```

## Levels

- **RISK** stops an install until the user says yes: npm `preinstall`/`install`/`postinstall` hooks, a download piped into a shell (`curl ... | bash`, `irm ... | iex`), executables (`.exe`, `.dll`, `.so`, `.dylib`, `.node`, ...), code that runs decoded strings (`eval(atob(...))`), changes to shell profiles, cron, launch agents or `/etc`, and `rm -rf` of the home or root folder.
- **CAUTION** is shown, not blocking: network calls, package installs, `sudo`, home-folder paths, credential files and API-key variables, agent hooks and MCP servers the repo ships, minified code, large encoded data (fonts, sounds), compiled or data files (`.wasm`, `.pyc`, `.bin`).
- **CLEAN**: none of these patterns.

Anything in tests, examples, demos, fixtures or docs, and in Markdown other than SKILL.md, is capped at CAUTION: the agent doesn't run it when it uses the skill. A `curl ... | bash` inside a SKILL.md stays RISK, because the agent follows those steps.

## Reading the findings

A finding is a pattern, not a verdict. Each line gives the file and line number: read it. A well-known installer (`bun.sh`, `astral.sh`) piped into a shell is common but still runs whatever that server sends; say so and let the user decide. A finding that doesn't match the skill's purpose (a font tool that reads `~/.ssh`) is a reason to stop and tell the user.
