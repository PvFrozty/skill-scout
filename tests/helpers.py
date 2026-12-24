"""A throwaway scout with a tiny catalogue, and local git repos that stand in for GitHub. No network."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

BODY = """
# {name}

1. Read the file.
2. Change it.
3. Check the result, for example with `make test`.

```bash
echo {name}
```
"""


def skill_md(name, desc="Does a job. Use when the user asks for it.", extra=""):
    return f"---\nname: {name}\ndescription: {desc}\n---\n{BODY.format(name=name)}\n{extra}\n"


class Sandbox(unittest.TestCase):
    """self.repo(...) makes a fake GitHub repo; self.run_script(...) runs a script from a copy of the scout."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.scout = os.path.join(self.tmp, "scout")
        self.remotes = os.path.join(self.tmp, "remotes")
        self.project = os.path.join(self.tmp, "work", "game")
        os.makedirs(self.remotes)
        os.makedirs(self.project)
        shutil.copytree(os.path.join(ROOT, "scripts"), os.path.join(self.scout, "scripts"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        for f in ("words.json", "slots.json"):
            shutil.copy(os.path.join(ROOT, f), self.scout)
        self.index = {"repos": {}, "skills": [], "built": "2026-01-01"}
        self.write_catalogue()
        config = os.path.join(self.tmp, "gitconfig")
        base = "file:///" + self.remotes.replace(os.sep, "/").lstrip("/") + "/"
        with open(config, "w") as f:
            f.write(f'[url "{base}"]\n\tinsteadOf = https://github.com/\n[user]\n\tname = t\n\temail = t@example.com\n'
                    '[init]\n\tdefaultBranch = main\n[protocol "file"]\n\tallow = always\n[core]\n\tautocrlf = false\n')
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=config, GIT_CONFIG_NOSYSTEM="1", SKILL_SCOUT_HOME=os.path.join(self.tmp, "home"),
                        PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")

    def write_catalogue(self):
        with open(os.path.join(self.scout, "index.json"), "w", encoding="utf-8") as f:
            json.dump(self.index, f)
        with open(os.path.join(self.scout, "sources.json"), "w", encoding="utf-8") as f:
            json.dump({"repos": [{"repo": r, "area": ""} for r in self.index["repos"]]}, f)

    def git(self, *args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, repo, files, remove=()):
        """Write files into the fake repo and commit. Returns the short commit id."""
        d = os.path.join(self.remotes, *f"{repo}.git".split("/"))
        if not os.path.isdir(d):
            os.makedirs(d)
            self.git("init", "--quiet", cwd=d)
            self.git("config", "uploadpack.allowFilter", "true", cwd=d)
            self.git("config", "uploadpack.allowAnySHA1InWant", "true", cwd=d)
        for rel, text in files.items():
            p = os.path.join(d, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        for rel in remove:
            os.remove(os.path.join(d, *rel.split("/")))
        self.git("add", "-A", cwd=d)
        self.git("commit", "--quiet", "-m", "change", cwd=d)
        return self.git("rev-parse", "--short", "HEAD", cwd=d)

    def catalogue(self, repo, *paths, score=80):
        self.index["repos"][repo] = {"commit": "0000000", "score": score, "license": "MIT", "indexed": "2026-01-01"}
        for p in paths:
            name = repo.split("/")[1] if p == "." else p.split("/")[-1]
            self.index["skills"].append({"id": f"{repo}:{p}", "repo": repo, "path": p, "name": name, "description": f"{name} skill",
                                         "extras": [], "bundle": False, "job": None, "maybe_job": None})
        self.write_catalogue()

    def run_script(self, name, *args, ok=(0,)):
        r = subprocess.run([sys.executable, os.path.join(self.scout, "scripts", name), *args], env=self.env, capture_output=True,
                           encoding="utf-8", errors="replace")
        self.assertIn(r.returncode, ok, f"{name} {args}\n{r.stdout}\n{r.stderr}")
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout + r.stderr

    def install(self, skill, *more, **kw):
        return self.run_script("install.py", "--project", self.project, "--skill", skill, *more, **kw)
