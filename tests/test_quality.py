import json
import os
import unittest

from helpers import ROOT, Sandbox, skill_md
import quality


class Parts(unittest.TestCase):
    def test_a_stub_scores_far_below_a_worked_skill(self):
        stub = quality.score_text("---\nname: a\ndescription: Stuff\n---\nDo it.", ["SKILL.md"])
        full = quality.score_text(skill_md("a", "Fixes slow menus in web pages by moving work off the main thread. Use when a menu stutters, lags or drops frames.",
                                           "word " * 500), ["SKILL.md", "references/a.md", "scripts/a.py"])
        self.assertLess(stub["score"], 40)
        self.assertGreater(full["score"], 85)

    def test_limits(self):
        self.assertEqual(sum(quality.FULL.values()), 100)
        for text in ("", "no frontmatter", skill_md("a", extra="x " * 20000)):
            r = quality.score_text(text, [])
            for k, v in r["parts"].items():
                self.assertTrue(0 <= v <= quality.FULL[k], (k, v))

    def test_broken_links(self):
        files = {"SKILL.md", "references/here.md"}
        body = "See [a](references/here.md), [b](references/gone.md), `scripts/none.py`, [web](https://x.y/z.md), [up](../other/x.md), `assets/<name>.png`"
        self.assertEqual(quality.broken_links(body, files), ["references/gone.md", "scripts/none.py"])

    def test_folded_description(self):
        self.assertEqual(quality.split("---\nname: a\ndescription: >-\n  One\n  two.\nlicense: MIT\n---\nBody")[0], "One two.")

    def test_risk_lowers_the_score(self):
        t = skill_md("a")
        self.assertGreater(quality.score_text(t, [], "clean")["score"], quality.score_text(t, [], "risk")["score"])

    def test_saved_scores_match_the_catalogue(self):
        with open(os.path.join(ROOT, "index.json"), encoding="utf-8") as f:
            ids = {s["id"] for s in json.load(f)["skills"]}
        saved = quality.scores()
        self.assertFalse(set(saved) - ids)
        self.assertGreater(len(saved), 0.95 * len(ids))


class FromARepo(Sandbox):
    def test_scores_and_missing_skills(self):
        self.commit("o/one", {"skills/a/SKILL.md": skill_md("a"), "skills/a/references/x.md": "x", "skills/b/SKILL.md": skill_md("b")})
        self.catalogue("o/one", "skills/a", "skills/b", "skills/moved")
        self.run_script("quality.py", "--repo", "o/one")
        with open(os.path.join(self.scout, "quality.json"), encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(set(data["skills"]), {"o/one:skills/a", "o/one:skills/b"})
        self.assertEqual(data["repos"]["o/one"]["gone"], ["o/one:skills/moved"])
        self.assertIn("MOVED OR REMOVED", self.run_script("search.py", "moved"))
        self.assertIn("was moved or removed", self.install("o/one:skills/moved", ok=(1,)))
        self.assertIn("/100", self.run_script("quality.py", "--skill", "o/one:skills/a"))

    def test_an_unreadable_repo_keeps_its_old_scores(self):
        self.commit("o/one", {"skills/a/SKILL.md": skill_md("a")})
        self.catalogue("o/one", "skills/a")
        self.run_script("quality.py", "--all")
        os.rename(os.path.join(self.remotes, "o"), os.path.join(self.remotes, "away"))
        self.assertIn("NOT SCORED", self.run_script("quality.py", "--all", ok=(1,)))
        self.assertIn("/100", self.run_script("quality.py", "--skill", "o/one:skills/a"))


if __name__ == "__main__":
    unittest.main()
