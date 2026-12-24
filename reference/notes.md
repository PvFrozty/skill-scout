# notes: did a skill help?

Load when the user says a skill helped or didn't, or asks what worked before.

```bash
python3 $SCOUT/scripts/notes.py --project <PROJECT> --skill animate --verdict helped --note "fixed the menu timing"
python3 $SCOUT/scripts/notes.py --project <PROJECT>      # its notes, and installed skills without one
python3 $SCOUT/scripts/notes.py                          # every note
python3 $SCOUT/scripts/notes.py --project <PROJECT> --skill animate --remove
```

- **The verdict is the user's**: `helped`, `mixed` or `no`. Never record your own opinion as theirs. Ask once, at the end of a task that really used the skill ("Did `animate` help?"), and drop it if they don't answer.
- One note per skill and project; a new one replaces the old. Notes stay after the skill is removed, so a skill that didn't help is remembered.
- Notes live in `~/.skill-scout/notes.json` on this computer. They are never written into the project or published. Keep client names and private details out of them all the same.
- `search.py` shows notes next to a skill and moves it a little (at most +25% or -30%). A "no" from one project isn't a verdict for every project: read the reason.
