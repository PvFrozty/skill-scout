# projects: every project that uses the scout, in one view

Load when the user asks what's installed across their projects, which projects need attention, or whether any installed skill has an update anywhere.

```bash
python3 $SCOUT/scripts/projects.py                      # all known projects, no network
python3 $SCOUT/scripts/projects.py --find ~/Projects    # first time: look in a folder and remember what's found
python3 $SCOUT/scripts/projects.py --updates            # also ask GitHub about every installed skill
python3 $SCOUT/scripts/projects.py --forget PATH        # drop a project from the list; its files stay
```

It shows each project's scout skills, skills from elsewhere, filled slots, drift, updates and notes, then which skills several projects share. Exit code 1 means drift or a missing folder. It changes nothing inside a project.

Projects are remembered in `~/.skill-scout/projects.json` when the installer, the check or the context script runs in them. A project set up before this existed appears after one `--find`: ask the user which folder their projects are in instead of searching the whole home folder.

Tell the user what needs attention first (drift, then updates), one line per project. Fixes are in [check.md](check.md), each with the user's yes.
