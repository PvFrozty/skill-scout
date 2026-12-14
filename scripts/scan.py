#!/usr/bin/env python3
"""Safety scan of a skill repo: what would its files do on your machine? Reads only; runs nothing.

Usage:
  scan.py OWNER/REPO                  # scan one repo (fresh temporary clone) and print the findings
  scan.py OWNER/REPO --write          # ... and record them in index.json
  scan.py --all [--write]             # every repo in the catalogue
  scan.py --skill OWNER/REPO:path     # the recorded findings that apply to one skill

build_index.py --add / --only runs this on the same clone it indexes, so every repo added to the
catalogue is scanned, and install.py shows the findings for the folders it is about to copy.

It looks for, in scripts and config (and, for the most dangerous patterns, in the skill's Markdown,
because an agent follows those instructions):
  risk     install hooks (npm pre/post/install), piping a download into a shell, executables
           (.exe, .dll, .so, .dylib, .node...), obfuscated code (eval of decoded strings), shell-profile,
           cron, launch-agent or other system changes, rm -rf of home or root
  caution  network calls, package installs (pip/npm/npx/uvx/brew...), sudo, paths in the home folder,
           reading credential files or API-key variables, agent hooks and MCP servers shipped by the
           repo, minified code, large encoded data, compiled or data files (.wasm, .pyc, .bin)
Anything in tests, examples, demos, fixtures or docs, and in Markdown other than SKILL.md, is capped at
caution: the agent does not run it when it uses the skill.
A finding is a pattern, not a verdict: read the lines before deciding. Standard library only.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INDEX = os.path.join(ROOT, "index.json")

CODE_EXT = (".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".zsh", ".fish", ".ps1",
            ".psm1", ".bat", ".cmd", ".rb", ".pl", ".php", ".lua", ".applescript", ".scpt")
CONFIG_NAMES = ("package.json", "setup.py", "setup.cfg", "pyproject.toml", "Makefile", "hooks.json",
                "plugin.json", "settings.json", "settings.local.json", ".mcp.json", "mcp.json", "Dockerfile",
                "requirements.txt", "install.sh")
BINARY_EXT = (".exe", ".dll", ".so", ".dylib", ".node", ".jar", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".apk",
              ".appimage", ".scr", ".com")
SOFT_BINARY_EXT = (".wasm", ".pyc", ".bin", ".o", ".a", ".class")  # compiled or data: worth a look, not a verdict
# Findings in tests, examples, demos and fixtures, and in Markdown other than SKILL.md (docs a person reads),
# are capped at caution: they are not what the agent runs when it uses the skill.
SIDE_DIR = re.compile(r"(^|/)(tests?|__tests__|spec|specs|fixtures?|examples?|demos?|samples?|docs?|benchmarks?)/|"
                      r"\.(test|spec)\.[a-z]+$", re.I)
MAX_BYTES = 1_000_000
PER_KIND = 5           # examples kept per kind
LEVEL_ORDER = {"clean": 0, "caution": 1, "risk": 2}

# (kind, level, regex, applies to: "code" | "all" incl. Markdown)
RULES = [
    ("pipe-to-shell", "risk", r"(curl|wget|iwr|Invoke-WebRequest)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b|\|\s*iex\b", "all"),
    ("system-change", "risk", r"((?<![\w-])crontab\s+(-[er]\b|-\s*$|\S+\.(txt|cron)\b)|\|\s*crontab\b|launchctl\s+(load|bootstrap|submit|enable)\b|"
                              r"~/Library/Launch(Agents|Daemons)|/Library/Launch(Agents|Daemons)|systemctl\s+(--user\s+)?enable\b|schtasks\s+/create|reg\s+add\b|"
                              r">>?\s*[\"']?(~|\$HOME|\$\{HOME\})?/?\S*\.(bashrc|zshrc|bash_profile|zprofile|profile|zshenv)\b|"
                              r"(>>?|tee\s+(-a\s+)?)\s*/etc/(sudoers|hosts|profile|paths))", "all"),
    ("sudo", "caution", r"(^|[\s;&|`(])sudo\s+\w", "code"),
    ("destructive-rm", "risk", r"rm\s+-[a-zA-Z]*r[a-zA-Z]*\s+(/|~|\$HOME|\"\$HOME\")/?\*?(\s|$|\"|'|;)", "all"),
    ("obfuscated", "risk", r"\b(eval|exec)\s*\(\s*(atob|Buffer\.from|base64|b64decode|codecs\.decode|zlib\.decompress|"
                           r"marshal\.loads|unescape|String\.fromCharCode)|new\s+Function\s*\(\s*(atob|Buffer)|(\\x[0-9a-fA-F]{2}){24,}", "code"),
    ("network", "caution", r"((?<![.\w])requests\.(get|post|put|patch|delete|request|Session)\s*\(|urllib\.request|urlopen\s*\(|http\.client|(?<![.\w])httpx\.|aiohttp|"
                           r"fetch\s*\(\s*[`'\"]https?:|axios[.(]|XMLHttpRequest|new\s+WebSocket\s*\(|socket\.socket\s*\(|"
                           r"(^|[\s;&|`(\"'])(curl|wget)\s+[^=\n]*?(https?://|\$\{?\w*(url|URL|uri)|-[sSLfOo]+\b)|Invoke-(WebRequest|RestMethod)|(?<![.\w])https?\.(get|request)\s*\()", "code"),
    ("installs-packages", "caution", r"\b(pip3?\s+install|python3?\s+-m\s+pip\s+install|npm\s+(i|install|ci)\b|npx\s+(-y\s+)?[@\w]|"
                                     r"uvx\s+\w|uv\s+(add|pip\s+install|tool\s+install)|brew\s+install|cargo\s+install|go\s+install|"
                                     r"gem\s+install|apt(-get)?\s+install|winget\s+install|choco\s+install)", "code"),
    ("home-paths", "caution", r"(os\.path\.expanduser|Path\.home\(\)|os\.homedir\(\)|\$HOME\b|\$\{HOME\}|%USERPROFILE%|\$env:USERPROFILE|"
                              r"['\"`]~/(?!\.?(project|workspace)))", "code"),
    ("credentials", "caution", r"(\.ssh/|id_rsa|id_ed25519|\.aws/credentials|\.netrc|security\s+find-(generic|internet)-password|"
                               r"(ANTHROPIC|OPENAI|GITHUB|GH|GOOGLE|GEMINI|AWS_SECRET|HF|REPLICATE|FAL)_?(API_)?(KEY|TOKEN))", "code"),
]
RULES = [(k, lv, re.compile(rx, re.I if k not in ("obfuscated",) else 0), scope) for k, lv, rx, scope in RULES]
BLOB = re.compile(r"(?<![A-Za-z0-9+/=:,])[A-Za-z0-9+/]{600,}={0,2}")


def _finding(kind, level, path, line, text):
    if level == "risk" and (SIDE_DIR.search(path) or (path.lower().endswith(".md") and os.path.basename(path) != "SKILL.md")):
        level = "caution"
    return {"kind": kind, "level": level, "file": path, "line": line, "text": text.strip()[:140]}


def scan_files(root, files):
    """files: repo-relative paths that exist under root. Returns the list of findings."""
    out = []
    for rel in files:
        low = rel.lower()
        base = os.path.basename(rel)
        if low.endswith(BINARY_EXT):
            out.append(_finding("binary", "risk", rel, 0, f"shipped binary ({os.path.splitext(rel)[1]})"))
            continue
        if low.endswith(SOFT_BINARY_EXT):
            out.append(_finding("binary", "caution", rel, 0, f"compiled or data file ({os.path.splitext(rel)[1]})"))
            continue
        p = os.path.join(root, rel)
        if not os.path.isfile(p):
            continue
        try:
            if os.path.getsize(p) > MAX_BYTES:
                continue
            raw = open(p, "rb").read()
        except OSError:
            continue
        if raw[:4] in (b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe") or raw[:2] == b"MZ":
            out.append(_finding("binary", "risk", rel, 0, "executable binary"))
            continue
        if b"\x00" in raw[:2048]:
            continue  # other binary data (images, fonts)
        text = raw.decode("utf-8", errors="replace")
        is_md = low.endswith(".md")
        is_code = low.endswith(CODE_EXT) or base in CONFIG_NAMES or (not os.path.splitext(base)[1] and "/bin/" in "/" + rel)

        if base == "package.json":
            try:
                scripts = (json.loads(text).get("scripts") or {})
            except ValueError:
                scripts = {}
            for hook in ("preinstall", "install", "postinstall"):
                if hook in scripts:
                    out.append(_finding("install-hook", "risk", rel, 0, f"npm {hook}: {scripts[hook]}"))
            if "prepare" in scripts:
                out.append(_finding("install-hook", "caution", rel, 0, f"npm prepare: {scripts['prepare']}"))
        if base == "setup.py" and "cmdclass" in text:
            out.append(_finding("install-hook", "caution", rel, 0, "setup.py runs custom commands at install (cmdclass)"))
        if base == "hooks.json" or (base in ("settings.json", "settings.local.json") and '"hooks"' in text) or \
                (base == "plugin.json" and '"hooks"' in text):
            out.append(_finding("agent-hook", "caution", rel, 0, "ships hooks that run automatically inside the agent"))
        if base in (".mcp.json", "mcp.json"):
            out.append(_finding("mcp-server", "caution", rel, 0, "ships an MCP server definition"))

        if not (is_code or is_md):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if len(line) > 3000 and low.endswith((".js", ".mjs", ".cjs")):
                out.append(_finding("minified", "caution", rel, n, f"{len(line)}-character line: minified code can't be read"))
                continue
            for kind, level, rx, scope in RULES:
                if scope == "code" and not is_code:
                    continue
                if rx.search(line):
                    out.append(_finding(kind, level, rel, n, line))
            if is_code:
                m = BLOB.search(line)
                if m and "data:" not in line[max(0, m.start() - 40):m.start()]:
                    out.append(_finding("encoded-data", "caution", rel, n, f"encoded blob of {len(m.group(0))} characters (often a font, image or sound; check)"))
    return out


def summarize(findings, sha):
    counts = {}
    for f in findings:
        counts[f["kind"]] = counts.get(f["kind"], 0) + 1
    kept, per = [], {}
    for f in sorted(findings, key=lambda f: (-LEVEL_ORDER[f["level"]], f["kind"], f["file"], f["line"])):
        key = (f["kind"], f["level"])
        if per.get(key, 0) < PER_KIND:
            kept.append(f)
            per[key] = per.get(key, 0) + 1
    level = max((f["level"] for f in findings), key=lambda l: LEVEL_ORDER[l], default="clean")
    return {"scanned": dt.date.today().isoformat(), "commit": sha, "level": level, "counts": counts,
            "findings": kept, "by_file": sorted({(f["file"], f["level"]) for f in findings})}


def scan_checkout(d, files, git):
    """Inside build_index's or our own blob-less clone: check out the files worth reading, then scan."""
    wanted = [f for f in files if f.lower().endswith(CODE_EXT + BINARY_EXT + SOFT_BINARY_EXT)
              or os.path.basename(f) in CONFIG_NAMES or f.lower().endswith(".md")
              or (not os.path.splitext(os.path.basename(f))[1] and "/bin/" in "/" + f)]
    wanted = [f for f in wanted if not re.search(r"(^|/)(node_modules|\.git|vendor|third_party|dist|build)/", f)][:6000]
    if wanted:
        # Binaries are judged by name, so only text files are fetched.
        fetch = [f for f in wanted if not f.lower().endswith(BINARY_EXT + SOFT_BINARY_EXT)]
        if fetch:
            git("sparse-checkout", "set", "--no-cone", *[f"/{f}" for f in fetch])
            git("checkout", "--quiet")
    return scan_files(d, wanted)


def scan_repo(repo):
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "r")
        git = lambda *c: subprocess.run(["git", *c], cwd=d, check=True, capture_output=True, text=True).stdout
        subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--no-checkout", "--quiet",
                        f"https://github.com/{repo}.git", d], check=True, capture_output=True, text=True)
        files = git("ls-tree", "-r", "--name-only", "HEAD").splitlines()
        sha = git("rev-parse", "--short", "HEAD").strip()
        return summarize(scan_checkout(d, files, git), sha)


# ---------- reading recorded findings ----------
def applies(safety, paths):
    """The part of a repo's findings that lands with these skill folders ('.' = the whole repo)."""
    if not safety:
        return None
    if not paths or "." in paths:
        files = safety.get("by_file", [])
        shown = safety.get("findings", [])
    else:
        pre = tuple(p.rstrip("/") + "/" for p in paths)
        files = [x for x in safety.get("by_file", []) if x[0].startswith(pre)]
        shown = [f for f in safety.get("findings", []) if f["file"].startswith(pre)]
    level = max((lv for _, lv in files), key=lambda l: LEVEL_ORDER[l], default="clean")
    return {"level": level, "files": len(files), "findings": shown, "scanned": safety.get("scanned"),
            "commit": safety.get("commit")}


def describe(view, repo):
    """Lines for a person to read before installing."""
    if view is None:
        return [f"safety: NOT SCANNED yet: run python3 $SCOUT/scripts/scan.py {repo} --write first"]
    if view["level"] == "clean":
        return [f"safety: clean (scanned {view['scanned']} at {view['commit']})"]
    lines = [f"safety: {view['level'].upper()} in {view['files']} file(s) (scanned {view['scanned']} at {view['commit']}):"]
    for f in view["findings"][:12]:
        where = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
        lines.append(f"  {f['level']:7} {f['kind']:17} {where}  {f['text']}")
    if view["files"] and not view["findings"]:
        lines.append("  (examples not kept for these folders: run scan.py on the repo to see every line)")
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--write", action="store_true", help="record the findings in index.json")
    ap.add_argument("--skill", help="show recorded findings for OWNER/REPO:path")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    idx = json.load(open(INDEX))

    if a.skill:
        repo, _, path = a.skill.partition(":")
        view = applies((idx["repos"].get(repo) or {}).get("safety"), [path or "."])
        print(json.dumps(view, indent=2) if a.json else "\n".join(describe(view, repo)))
        return 0
    repos = sorted(idx["repos"]) if a.all else [a.repo] if a.repo else []
    if not repos:
        ap.error("give OWNER/REPO, --all or --skill")
    flagged = 0
    for repo in repos:
        try:
            s = scan_repo(repo)
        except subprocess.CalledProcessError as e:
            print(f"{repo}: SCAN FAILED ({(e.stderr or '').strip()[:120]})")
            continue
        if s["level"] != "clean":
            flagged += 1
        if a.write and repo in idx["repos"]:
            idx["repos"][repo]["safety"] = s
        counts = ", ".join(f"{k} {v}" for k, v in sorted(s["counts"].items())) or "nothing found"
        print(f"{repo}: {s['level'].upper()}  ({counts})")
        if not a.all or s["level"] == "risk":
            for line in describe(applies(s, ["."]), repo)[1:]:
                print(line)
    if a.write:
        json.dump(idx, open(INDEX, "w"), indent=1, ensure_ascii=False)
        print(f"recorded in index.json ({len(repos)} repo(s), {flagged} flagged)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
