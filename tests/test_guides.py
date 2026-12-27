"""Set-up guides, and the slots that search shows for a request."""
import datetime as dt
import json
import os
import re
import unittest

from helpers import ROOT, Sandbox
import guide
import search

with open(os.path.join(ROOT, "slots.json"), encoding="utf-8") as f:
    SLOTS = {s["id"]: s for s in json.load(f)["slots"]}
with open(os.path.join(ROOT, "tests", "search_cases.json"), encoding="utf-8") as f:
    CASES = json.load(f)


class Guides(unittest.TestCase):
    def test_every_guide_is_complete_and_belongs_to_a_slot(self):
        files = [n for n in os.listdir(guide.FOLDER) if n.endswith(".md")]
        self.assertEqual(len(files), len(guide.every()), "a guide's header can't be read")
        for g in guide.every():
            with self.subTest(g["repo"]):
                self.assertEqual(g["file"], "guides/" + guide.file_for(g["repo"]))
                self.assertIn(g["repo"], guide.repos_in(SLOTS[g["slot"]]))
                self.assertLessEqual(dt.date.fromisoformat(g["checked"]), dt.date.today() + dt.timedelta(days=1))
                for part in ("## Before you start", "## Set up", "## First prompt"):
                    self.assertEqual(g["body"].count(part + "\n"), 1, part)
                self.assertEqual(g["body"].count("```") % 2, 0)
                self.assertFalse(re.search(r"(curl|irm|iwr|wget)[^\n]*\|", g["body"]), "a download piped into a shell")
                self.assertTrue(g["body"].isascii())   # Windows consoles can't print everything else

    def test_guide_named_by_any_case(self):
        self.assertEqual(guide.load("pmndrs/POSTPROCESSING")["repo"], "pmndrs/postprocessing")
        self.assertIsNone(guide.load("no/such"))

    def test_old_guides_say_so(self):
        old = {"checked": (dt.date.today() - dt.timedelta(days=guide.OLD_DAYS + 1)).isoformat()}
        self.assertIn("check its versions", guide.freshness(old))
        self.assertNotIn("check its versions", guide.freshness({"checked": dt.date.today().isoformat()}))
        self.assertIn("no check date", guide.freshness({"checked": "soon"}))

    def test_every_slot_says_what_people_ask_for(self):
        for s in SLOTS.values():
            self.assertTrue(s.get("asks"), s["id"])


class SlotSearch(unittest.TestCase):
    def test_requests_find_their_slot(self):
        missed = [c["query"] for c in CASES["slots"] if c["slot"] not in [s["id"] for _, s in search.slots_for(c["query"])]]
        self.assertLessEqual(len(missed), 2, missed)

    def test_other_requests_show_no_slot(self):
        self.assertEqual([q for q in CASES["no_slot"] if search.slots_for(q)], [])

    def test_odd_input(self):
        for q in ("", "???", "the", "a" * 5000):
            self.assertEqual(search.slots_for(q), [])


class InstallShowsTheGuide(Sandbox):
    """The sandbox has the real slots.json; add one guide of its own per test."""

    def write_guide(self, repo, slot):
        os.makedirs(os.path.join(self.scout, "guides"), exist_ok=True)
        with open(os.path.join(self.scout, "guides", guide.file_for(repo)), "w", encoding="utf-8") as f:
            f.write(f"---\nrepo: {repo}\nslot: {slot}\nchecked: 2026-01-01\n---\n# {repo}\n\nPIN THE VERSION\n")

    def slot(self, *args, **kw):
        return self.run_script("install.py", "--project", self.project, "--slot", *args, **kw)

    def lock(self):
        with open(os.path.join(self.project, ".claude", "scout-stack.json")) as f:
            return json.load(f)["slots"]

    def test_pick(self):
        self.write_guide("pmndrs/postprocessing", "web-3d-effects")
        out = self.slot("web-3d-effects", "--dry-run")
        self.assertIn("PIN THE VERSION", out)
        self.assertIn("days ago: check its versions", out)
        self.assertEqual(os.listdir(self.project), [])
        out = self.slot("web-3d-effects")
        self.assertLess(out.index("lockfile:"), out.index("PIN THE VERSION"))   # saved first, then printed
        self.assertEqual(self.lock()["web-3d-effects"]["guide"], "guides/pmndrs__postprocessing.md")

    def test_alternate_and_companion_bring_their_install_line(self):
        out = self.slot("game-particles", "--use", "alchemist0823/three.quarks")
        self.assertIn("npm i three.quarks", out)
        self.assertNotIn("SET-UP GUIDE", out)
        self.assertEqual(self.lock()["game-particles"]["repo"], "Alchemist0823/three.quarks")
        out = self.slot("web-3d", "--companion", "pmndrs/drei")
        self.assertIn("npm i @react-three/drei", out)
        self.assertIn("library", self.lock()["web-3d~pmndrs/drei"])

    def test_losing_alternate_still_needs_a_reason(self):
        self.assertIn("refused", self.slot("unity-live", "--use", "IvanMurzak/Unity-MCP", ok=(1,)))

    def test_guide_script(self):
        self.write_guide("dimforge/rapier", "game-physics")
        out = self.run_script("guide.py", "game-physics")
        self.assertIn("the pick is jrouwe/JoltPhysics", out)
        self.assertIn("guide.py dimforge/rapier", out)
        self.assertIn("PIN THE VERSION", self.run_script("guide.py", "dimforge/rapier"))
        self.assertIn("1 guide(s)", self.run_script("guide.py", "--old", "60"))
        self.assertIn("no guide for", self.run_script("guide.py", "no/such", ok=(1,)))

    def test_search_and_context_point_to_it(self):
        self.write_guide("pmndrs/postprocessing", "web-3d-effects")
        out = self.run_script("search.py", "bloom", "in", "a", "three.js", "scene")
        self.assertIn("guide.py web-3d-effects", out)
        with open(os.path.join(self.project, "package.json"), "w") as f:
            json.dump({"dependencies": {"three": "0.187.0", "tone": "15"}}, f)
        out = self.run_script("context.py", "--project", self.project)
        self.assertRegex(out, r"GUIDES .*web-3d-effects")


if __name__ == "__main__":
    unittest.main()
