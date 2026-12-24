import json
import os
import shutil
import unittest

from helpers import Sandbox, skill_md

A, B = "o/one:skills/a", "o/one:skills/b"


class Installed(Sandbox):
    def setUp(self):
        super().setUp()
        self.commit("o/one", {"skills/a/SKILL.md": skill_md("a"), "skills/a/references/x.md": "one\n", "skills/b/SKILL.md": skill_md("b"),
                              "README.md": "hi"})
        self.catalogue("o/one", "skills/a", "skills/b")
        self.install(A)

    def folder(self, *p):
        return os.path.join(self.project, ".claude", "skills", *p)

    def updates(self, ok=(0,)):
        return self.run_script("check.py", "--project", self.project, "--updates", ok=ok)


class Updates(Installed):
    def test_nothing_changed(self):
        self.assertIn("No updates", self.updates())

    def test_repo_moved_but_not_this_skill(self):
        self.commit("o/one", {"README.md": "new", "skills/b/SKILL.md": skill_md("b", extra="more")})
        self.assertIn("No updates", self.updates())

    def test_changed_added_and_removed_files(self):
        self.commit("o/one", {"skills/a/SKILL.md": skill_md("a", extra="more"), "skills/a/new.md": "n"}, remove=["skills/a/references/x.md"])
        out = self.updates()
        self.assertIn("UPDATES AVAILABLE", out)
        self.assertIn("1 file changed, 1 file added, 1 file removed (e.g. SKILL.md)", out)
        self.assertNotIn("YOU EDITED", out)      # the installer's own name: rewrite is not an edit

    def test_warns_about_your_own_edits(self):
        with open(self.folder("a", "references", "x.md"), "w") as f:
            f.write("mine\n")
        self.commit("o/one", {"skills/a/SKILL.md": skill_md("a", extra="more")})
        self.assertIn("YOU EDITED references/x.md", self.updates())

    def test_renamed_install_is_not_an_edit(self):
        self.install(B, "--as", "other-name")
        self.commit("o/one", {"skills/b/SKILL.md": skill_md("b", extra="more")})
        self.assertNotIn("YOU EDITED", self.updates())

    def test_skill_removed_upstream(self):
        self.commit("o/one", {}, remove=["skills/a/SKILL.md", "skills/a/references/x.md"])
        self.assertIn("moved or removed in its repo", self.updates())

    def test_offline_is_never_reported_as_no_updates(self):
        shutil.rmtree(os.path.join(self.remotes, "o"), ignore_errors=True)
        os.rename(self.remotes, self.remotes + "-away")
        out = self.updates()
        self.assertIn("COULDN'T CHECK", out)
        self.assertNotIn("No updates", out)

    def test_install_commit_no_longer_exists(self):
        with open(self.folder("a", ".scout-source"), "w") as f:
            f.write(f"{A} @ abcdef1\n")
        self.commit("o/one", {"skills/a/SKILL.md": skill_md("a", extra="more")})
        self.assertIn("install commit isn't in the repo any more", self.updates(ok=(1,)))

    def test_top_level_skill_ignores_the_rest_of_its_repo(self):
        self.commit("o/top", {"SKILL.md": skill_md("top", extra="See references/x.md"), "references/x.md": "x", "src/lib.js": "1"})
        self.catalogue("o/top", ".")
        self.install("o/top:.")
        self.commit("o/top", {"src/lib.js": "2", "src/more.js": "3"})
        self.assertIn("No updates", self.updates())
        self.commit("o/top", {"references/x.md": "y"})
        self.assertIn("1 file changed", self.updates())

    def test_alert_shows_offline_and_clears_after_reinstalling(self):
        ctx = lambda: self.run_script("context.py", "--project", self.project)
        self.assertIn("never checked", ctx())
        self.commit("o/one", {"skills/a/SKILL.md": skill_md("a", extra="more")})
        self.updates()
        self.assertIn("UPDATES  1 available: a", ctx())
        self.run_script("install.py", "--project", self.project, "--remove", "a")
        self.install(A)
        self.assertIn("UPDATES  0 available", ctx())


class Projects(Installed):
    def test_installing_adds_the_project(self):
        out = self.run_script("projects.py")
        self.assertIn(self.project, out)
        self.assertIn("1 project(s), 1 scout skill(s), 0 drift", out)

    def test_find_shows_unrecorded_and_foreign_skills(self):
        second = os.path.join(self.tmp, "work", "site")
        shutil.copytree(self.folder("a"), os.path.join(second, ".claude", "skills", "a"))
        os.makedirs(os.path.join(second, ".claude", "skills", "mine"))
        out = self.run_script("projects.py", "--find", os.path.join(self.tmp, "work"), ok=(1,))
        self.assertIn("found 2 project(s)", out)
        self.assertIn("DRIFT    untracked .claude/skills/a", out)
        self.assertIn("1 not from the scout: mine", out)
        self.assertIn("a (game, site)", out)

    def test_updates_across_projects(self):
        self.commit("o/one", {"skills/a/SKILL.md": skill_md("a", extra="more")})
        rows = json.loads(self.run_script("projects.py", "--updates", "--json"))
        self.assertEqual([f["kind"] for f in rows[0]["updates"]["findings"]], ["update"])

    def test_missing_folder_and_forget(self):
        os.rename(self.project, self.project + "-moved")
        self.assertIn("FOLDER NOT FOUND", self.run_script("projects.py", ok=(1,)))
        self.run_script("projects.py", "--forget", self.project)
        self.assertIn("No projects known yet", self.run_script("projects.py"))


class Notes(Installed):
    def note(self, *a, **kw):
        return self.run_script("notes.py", "--project", self.project, *a, **kw)

    def test_save_replace_show_and_remove(self):
        self.assertIn("no note yet: a", self.note())
        self.note("--skill", "a", "--verdict", "no", "--note", "wrong engine")
        self.note("--skill", A, "--verdict", "helped", "--note", "fixed it")
        out = self.note()
        self.assertIn("helped", out)
        self.assertNotIn("wrong engine", out)
        self.assertIn("your notes: helped in game (fixed it)", self.run_script("search.py", "--repo", "o/one"))
        self.note("--skill", "a", "--remove")
        self.assertIn("no notes yet", self.note())

    def test_note_outlives_the_skill(self):
        self.note("--skill", "a", "--verdict", "no")
        self.run_script("install.py", "--project", self.project, "--remove", "a")
        self.assertIn("no      a", self.note())

    def test_nothing_is_written_in_the_project(self):
        before = sorted(os.listdir(os.path.join(self.project, ".claude")))
        self.note("--skill", "a", "--verdict", "mixed")
        self.assertEqual(before, sorted(os.listdir(os.path.join(self.project, ".claude"))))

    def test_a_damaged_notes_file_is_not_overwritten(self):
        self.note("--skill", "a", "--verdict", "helped")
        p = os.path.join(self.env["SKILL_SCOUT_HOME"], "notes.json")
        with open(p, "w") as f:
            f.write("{broken")
        self.assertIn("not saved", self.note("--skill", "a", "--verdict", "no", ok=(1,)))
        with open(p) as f:
            self.assertEqual(f.read(), "{broken")

    def test_unknown_skill(self):
        self.assertIn("no skill 'zzz'", self.note("--skill", "zzz", "--verdict", "no", ok=(1,)))


if __name__ == "__main__":
    unittest.main()
