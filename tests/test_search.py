import json
import os
import unittest

from helpers import ROOT, Sandbox
import quality
import rank


def load(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return json.load(f)


IDX, CASES = load("index.json"), load(os.path.join("tests", "search_cases.json"))
AREAS = {r["repo"]: r.get("area", "") for r in load("sources.json")["repos"]}
REAL = rank.Ranker(IDX["skills"], IDX["repos"], AREAS, quality.scores())


def found_within(cases, n):
    missed = []
    for c in cases:
        top = [s["id"] for _, s, _ in REAL.search(c["query"])[:n]]
        if not set(top) & set(c["good"]):
            missed.append(c["query"])
    return len(cases) - len(missed), missed


class PlainEnglish(unittest.TestCase):
    """The real catalogue. The old search found 8 of the 24 held-out requests in its 15 results."""

    def test_tuning_requests(self):
        n, missed = found_within(CASES["tuning"], 15)
        self.assertGreaterEqual(n, len(CASES["tuning"]) - 1, missed)

    def test_held_out_requests(self):
        n, missed = found_within(CASES["held_out"], 15)
        self.assertGreaterEqual(n, 20, missed)
        n, missed = found_within(CASES["held_out"], 5)
        self.assertGreaterEqual(n, 16, missed)

    def test_expected_skills_are_in_the_catalogue(self):
        ids = {s["id"] for s in IDX["skills"]}
        for c in CASES["tuning"] + CASES["held_out"]:
            self.assertTrue(set(c["good"]) & ids, c["query"])


def skill(name, desc, repo="o/r", path=None):
    return {"id": f"{repo}:{path or name}", "repo": repo, "path": path or name, "name": name, "description": desc}


class Ranking(unittest.TestCase):
    def names(self, skills, request, **kw):
        search = {k: kw.pop(k) for k in ("wanted", "need_all") if k in kw}
        return [s["name"] for _, s, _ in rank.Ranker(skills, **kw).search(request, **search)]

    def test_whole_words_only(self):
        got = self.names([skill("compositing", "Layers in a comp", path="after-effects/compositing"), skill("foley", "Game sound effects")], "sound effects")
        self.assertEqual(got[0], "foley")

    def test_everyday_words(self):
        self.assertEqual(self.names([skill("monster-builder", "Make a game monster"), skill("perf", "Performance profiling for games")],
                                    "my game is laggy")[0], "perf")

    def test_named_tool_beats_its_rival(self):
        two = [skill("unity-physics", "Physics and collisions"), skill("godot-physics", "Physics and collisions")]
        self.assertEqual(self.names(two, "godot physics")[0], "godot-physics")
        self.assertEqual(self.names(two, "physics", wanted=rank.tools_in("unity"))[0], "unity-physics")
        self.assertEqual(self.names(two, "godot physics", wanted=rank.tools_in("unity"))[0], "godot-physics")

    def test_full_name_counts_even_with_filler_words(self):
        self.assertEqual(self.names([skill("game-docs", "game game game"), skill("game-feel", "Juice")], "game feel")[0], "game-feel")

    def test_every_word_must_match(self):
        self.assertEqual(self.names([skill("a", "pricing table"), skill("b", "pricing landing table")], "pricing landing", need_all=True), ["b"])

    def test_scores_notes_and_moved_skills_only_nudge(self):
        two = [skill("a", "lottie player"), skill("b", "lottie player")]
        self.assertEqual(self.names(two, "lottie", quality={"o/r:a": 40, "o/r:b": 90}), ["b", "a"])
        self.assertEqual(self.names(two, "lottie", notes={"o/r:b": [{"verdict": "helped"}]}), ["b", "a"])
        self.assertEqual(self.names(two, "lottie", notes={"o/r:a": [{"verdict": "no"}]}), ["b", "a"])
        self.assertEqual(self.names(two, "lottie", gone=["o/r:a"]), ["b", "a"])
        self.assertGreaterEqual(rank.note_factor([{"verdict": "no"}] * 50), 0.7)
        self.assertLessEqual(rank.note_factor([{"verdict": "helped"}] * 50), 1.25)

    def test_odd_input(self):
        for q in ("", "   ", "???", "the", "日本語", "a" * 5000):
            rank.Ranker([skill("a", "x")]).search(q)


class SearchScript(Sandbox):
    def test_prints_scores_and_filters(self):
        self.catalogue("o/one", "skills/water", "skills/fire")
        out = self.run_script("search.py", "water")
        self.assertIn("id: o/one:skills/water", out)
        self.assertIn("skill not scored", out)
        self.assertIn("No matches", self.run_script("search.py", "zebra"))
        self.assertIn("fire", self.run_script("search.py", "--repo", "o/one"))


if __name__ == "__main__":
    unittest.main()
