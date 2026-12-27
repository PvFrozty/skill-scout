# guide: how to set up a repo

Load when the user asks how to install or start using a repo from the scout, or after they pick a library, an engine or an MCP server.

```bash
python3 $SCOUT/scripts/guide.py web-3d-effects              # a slot's pick, and the slot's other guides
python3 $SCOUT/scripts/guide.py Alchemist0823/three.quarks  # one repo
python3 $SCOUT/scripts/guide.py --list                      # every guide and its check date
python3 $SCOUT/scripts/guide.py --old 60                    # guides to check again
```

`install.py --slot ... --dry-run` prints the same guide, so there's no need to run both.

## Use one

1. **Read "Before you start" to the user first,** in a line or two: a pinned version, usage data that is on by default, a licence limit, an install to avoid.
2. Check the date. Over 60 days old, or the user reports a different version: look at the repo's releases, package page and licence before you repeat a version or a warning.
3. Go through "Set up" with the user's yes for each thing that installs or changes settings. `install.py` already did the steps it reports; the rest are printed for you or the user to run.
4. Offer the "First prompt", with the words in capitals replaced by the user's own.

No guide for a repo? Follow its README, and say that the scout hasn't checked those steps.

## Write or update one

One file per repo in `guides/`, named `<owner>__<repo>.md`. The repo must be a pick, alternate or companion in `slots.json`.

```
---
repo: OWNER/REPO
slot: slot-id
checked: YYYY-MM-DD
---
# OWNER/REPO

Good for: one line.

## Before you start
## Set up
## First prompt
## Good to know     (optional)
```

- Check versions, defaults and licence at the source, never from memory, and set `checked` to that day.
- Keep installs inside the project where the tool allows it, and never tell the user to pipe a download into a shell.
- Write general prompts: no real project, client or computer names.
- Plain ASCII, about 40 lines. Run the tests: they check the layout.
