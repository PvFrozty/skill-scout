#!/usr/bin/env python3
"""Rank skills for a plain-English request. Used by search.py; no network, standard library only.

How a skill is scored:
  1. Words. BM25 (a standard search formula) over the skill's name, folder and description: a rare word
     counts for more than a common one, a word in the name for more than one in the description. Whole
     words only, so "effects" doesn't match the "after-effects" folder by accident.
  2. Meaning. words.json maps everyday words to the catalogue's ("faster" -> performance). A mapped
     word counts for less than the word itself, and each part of the request counts once.
  3. Tools. A skill for an engine or 3D program other than the one in the request or the project drops.
  4. Nudges, all small: the skill's own score, its repo's score, and "did it help?" notes.
"""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORDS = json.load(open(os.path.join(ROOT, "words.json"), encoding="utf-8"))
IGNORE = set(WORDS["ignore"].split())
K1, B = 1.2, 0.6
FIELD = {"name": 3.0, "path": 0.8, "description": 1.0, "area": 0.25}
MAPPED = 0.6          # a mapped word's weight against the word itself
OTHER_TOOL = 0.35     # a rival of the tool the request or project uses
SAME_TOOL = 1.3
GONE = 0.5            # moved or removed in its repo since the catalogue was built
UNASKED_TOOL = 0.88   # tied to one tool when none was named: general skills go first
COMPOUNDS = [(r"\bthree\.?\s?js\b", "threejs"), (r"\bafter[\s-]effects\b", "aftereffects"), (r"\b3ds[\s-]?max\b", "3dsmax"),
             (r"\bcinema\s?4d\b", "cinema4d"), (r"\bpixi\.?js\b", "pixijs"), (r"\bframe[\s-]rate\b", "framerate fps"),
             (r"\bvoice[\s-]?overs?\b", "voiceover"), (r"\bco-op\b", "coop"), (r"\ba\.i\.", "ai"), (r"['’]", "")]


def stem(w):
    """Light stemming: enough to join plurals and -ing/-ed forms."""
    if len(w) <= 3 or w.isdigit():
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    for suf in ("izations", "ization", "isation", "izing", "ising", "ized", "ised", "izes", "ises", "izer", "iser", "ize", "ise"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)] + "iz"
    for suf in ("ations", "ation", "ating", "ated", "ates", "ate"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)] + "at"
    for suf in ("ings", "ing", "ed"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)]
            return w[:-1] if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "ls" else w
    if w.endswith("es") and len(w) > 4 and w[-3] in "sxz":
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    return w[:-1] if w.endswith("e") and len(w) > 4 else w


def norm(text):
    text = text.lower()
    for rx, to in COMPOUNDS:
        text = re.sub(rx, to, text)
    return text


def tokens(text):
    return [stem(w) for w in re.findall(r"[a-z0-9]+", norm(text))]


def raw_words(text):
    return re.findall(r"[a-z0-9]+", norm(text))


# ---------- tools ----------
TOOL_WORDS = {}   # word -> (group, tool)
for _g, _tools in WORDS["tools"].items():
    for _t, _names in _tools.items():
        for _n in _names.split("|"):
            TOOL_WORDS[_n] = (_g, _t)


def tools_in(text):
    return {TOOL_WORDS[w] for w in raw_words(text) if w in TOOL_WORDS}


def tool_factor(skill_tools, wanted):
    if not skill_tools:
        return 1.0
    if skill_tools & wanted:
        return SAME_TOOL
    if {g for g, _ in skill_tools} & {g for g, _ in wanted}:
        return OTHER_TOOL
    return UNASKED_TOOL


# ---------- the request ----------
def _lookup(table):
    out = {}
    for keys, to in table.items():
        for k in keys.split("|"):
            out.setdefault(norm(k), []).extend(x for x in to if x not in out.get(norm(k), []))
    return out


PHRASES = _lookup(WORDS["phrases"])
MAPPINGS = _lookup(WORDS["words"])


def parse(request):
    """The request as parts; each part is {word or phrase (tuple of stems): weight}. Later mapped words weigh less."""
    text = " ".join(raw_words(request))
    parts = []

    def part(own, mapped):
        p = {}
        for t in own:
            p[t] = 1.0
        for n, m in enumerate(mapped):
            t = tuple(tokens(m))
            p[t] = max(p.get(t, 0), MAPPED + 0.25 * (n == 0) - 0.04 * n)
        parts.append(p)

    for ph in sorted(PHRASES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(ph)}\b", text):
            part([tuple(tokens(ph))], PHRASES[ph])
            text = re.sub(rf"\b{re.escape(ph)}\b", " ", text)
    for w in text.split():
        if (w in IGNORE and w not in MAPPINGS) or (len(w) < 2):
            continue
        part([(stem(w),)], MAPPINGS.get(w, []))
    if not parts:      # a request made only of ignored words: search for them as typed
        parts = [{(stem(w),): 1.0} for w in raw_words(request)]
    return parts


# ---------- the index ----------
class Ranker:
    def __init__(self, skills, repos=None, areas=None, quality=None, notes=None, gone=()):
        self.skills, self.repos = skills, repos or {}
        self.quality, self.notes, self.gone = quality or {}, notes or {}, set(gone)
        self.docs, self.tools, df = [], [], {}
        for s in skills:
            path = "" if s["path"] == "." else " ".join(s["path"].split("/")[-2:])
            fields = {"name": tokens(s["name"]), "path": tokens(path + " " + s["repo"].split("/")[1]),
                      "description": tokens(s["description"]), "area": tokens((areas or {}).get(s["repo"], ""))}
            self.docs.append(fields)
            self.tools.append(tools_in(f"{s['name']} {s['path'].replace('/', ' ')} {s['repo'].split('/')[1]}"))
            for t in set().union(*(fields[f] for f in ("name", "path", "description"))):
                df[t] = df.get(t, 0) + 1
        n = max(1, len(skills))
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.avg = {f: max(1.0, sum(len(d[f]) for d in self.docs) / n) for f in FIELD}

    def _tf(self, doc, term):
        """Weighted count of a word, or of a phrase as adjacent words, across the fields."""
        total = 0.0
        for f, w in FIELD.items():
            ws = doc[f]
            if len(term) == 1:
                c = ws.count(term[0])
            else:
                c = sum(1 for i in range(len(ws) - len(term) + 1) if tuple(ws[i:i + len(term)]) == term)
            if c:
                total += w * c / (1 - B + B * len(ws) / self.avg[f])
        return total

    def _idf(self, term):
        return sum(self.idf.get(t, 0) for t in term) / len(term) * (1 + 0.25 * (len(term) - 1))

    def nudge(self, s):
        repo = (self.repos.get(s["repo"]) or {}).get("score") or 50
        q = self.quality.get(s["id"])
        f = 1 + 0.10 * (repo - 75) / 100
        if q is not None:
            f *= 1 + 0.30 * (q - 60) / 100
        if s["id"] in self.gone:
            f *= GONE
        return f * note_factor(self.notes.get(s["id"]))

    def search(self, request, need_all=False, wanted=None, pool=None):
        """[(score, skill, matched)] best first. wanted: extra tools the project uses, as tools_in() returns."""
        parts = parse(request)
        asked = tools_in(request)
        # A tool named in the request beats the project's tool of the same kind.
        wanted = asked | {t for t in (wanted or set()) if t[0] not in {g for g, _ in asked}}
        typed = tokens(request)
        weights = [{t: w * self._idf(t) for t, w in p.items()} for p in parts]
        out = []
        for i, s in enumerate(self.skills):
            if pool is not None and s["id"] not in pool:
                continue
            total, hit = 0.0, 0
            for p in weights:
                best = 0.0
                for t, w in p.items():
                    if w:
                        tf = self._tf(self.docs[i], t)
                        if tf:
                            best = max(best, w * tf * (K1 + 1) / (tf + K1))
                if best:
                    hit += 1
                    total += best
            name = self.docs[i]["name"]
            if len(name) > 1 and any(typed[j:j + len(name)] == name for j in range(len(typed))):
                total, hit = total + 2 * sum(self.idf.get(t, 0) for t in name), max(hit, 1)   # asked for by name
            if not hit or (need_all and hit < len(parts)):
                continue
            total *= 0.55 + 0.45 * hit / len(parts)
            total *= tool_factor(self.tools[i], wanted) * self.nudge(s)
            out.append((total, s, hit))
        out.sort(key=lambda x: (-x[0], x[1]["id"].lower()))
        return out


def note_factor(notes):
    """notes: [{'verdict': 'helped' | 'mixed' | 'no'}]. Bounded, so notes tip a choice but never hide a skill."""
    if not notes:
        return 1.0
    net = sum({"helped": 1, "mixed": -0.25, "no": -1}.get(n.get("verdict"), 0) for n in notes)
    return max(0.7, min(1.25, 1 + 0.12 * net))
