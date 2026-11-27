#!/usr/bin/env python3
"""Link Cyrillic-era surnames (1868+) to the spellings used for the same families before 1868.

Russian clerks wrote German H as Г, ei/ey as ей, y as и/й, sch as ш, tz as ц, and so on, so a literal
transliteration (Гофманъ -> Gofman) often misses the Latin spelling the parish used earlier (Hofman).
For each Cyrillic surname this generates the plausible Latin spellings, reduces them and every pre-1868
surname to a phonetic key, and, if exactly one known family spelling matches, adopts it.

Used as a library by merge step: link(rows) returns rows with `surname_norm` / `spouse_surname_norm`
updated and a `norm_source` column: "linked:<literal>" when a known spelling was adopted, otherwise
"literal".  Run directly to see a dry-run report.
"""

import csv
import glob
import itertools
import os
import re
import unicodedata
from collections import Counter, defaultdict

# Data is read from and written to the local working copy of the Redivis dataset: $GENEALOGY_DATA, default
# <repo>/.data, filled by `npm --prefix atlas run data:pull` and sent back by `data:push` (see README).
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(os.environ.get("GENEALOGY_DATA") or os.path.join(REPO, ".data"), "skanoteka")
RAW = os.path.join(ROOT, "transcriptions", "raw")

# Cyrillic letter -> possible Latin renderings (first = the spec's default)
ALT = {
    "а": ["a"], "б": ["b"], "в": ["w", "v"], "г": ["h", "g"], "д": ["d"], "е": ["e"], "ё": ["e"],
    "ж": ["ż", "sch"], "з": ["z", "s"], "и": ["i", "y"], "і": ["i", "j", "y"], "й": ["j", "y", "i"],
    "к": ["k", "ck"], "л": ["l"], "м": ["m"], "н": ["n"], "о": ["o"], "п": ["p"], "р": ["r"], "с": ["s"],
    "т": ["t"], "у": ["u", "ü"], "ф": ["f", "ph"], "х": ["ch", "h"], "ц": ["c", "tz"], "ч": ["cz", "tsch"],
    "ш": ["sz", "sch"], "щ": ["szcz"], "ъ": [""], "ы": ["y"], "ь": [""], "э": ["e"], "ю": ["ju", "iu", "ü"],
    "я": ["ja", "ia"], "ѣ": ["e"], "ѳ": ["t", "f"], "ѵ": ["i"],
}
FEMININE = [("ская", "ski"), ("цкая", "cki"), ("ова", "ow"), ("ая", "y")]


def key(s):
    """Phonetic key that treats common Polish/German spellings of one name as equal."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z]", "", s)
    for a, b in [("tsch", "c"), ("sch", "s"), ("sz", "s"), ("cz", "c"), ("tz", "c"), ("ck", "k"),
                 ("ph", "f"), ("th", "t"), ("dt", "t"), ("w", "v"), ("y", "i"), ("j", "i"), ("ie", "i"),
                 ("ei", "i"), ("ue", "u"), ("oe", "e"), ("ae", "e")]:
        s = s.replace(a, b)
    s = re.sub(r"(.)\1+", r"\1", s)          # double letters
    s = re.sub(r"(ska|cka|ski|cki)$", "sk", s)  # masc./fem. forms
    s = re.sub(r"(owa|ow|ich|e|a)$", "", s) if len(s) > 4 else s  # -owa / -ów / final vowel
    return s


def candidates(cyr, limit=256):
    w = (cyr or "").lower().strip()
    w = re.sub(r"[^а-яёіѣѳѵ]", "", w)
    if not w:
        return []
    opts = [ALT.get(ch, [ch]) for ch in w]
    out = []
    for combo in itertools.islice(itertools.product(*opts), limit):
        out.append("".join(combo))
    return out


def known_surnames(rows):
    """key -> most common pre-1868 spelling."""
    by_key = defaultdict(Counter)
    for r in rows:
        if int(r["unit"][:4]) >= 1868:
            continue
        for col in ("surname_norm", "spouse_surname_norm"):
            s = (r.get(col) or "").strip()
            if s and "?" not in s:
                by_key[key(s)][s] += 1
    return {k: c.most_common(1)[0][0] for k, c in by_key.items() if k}


def is_cyr(s):
    return any("Ѐ" <= ch <= "ӿ" for ch in (s or ""))


def link_one(cyr, literal, known):
    if not is_cyr(cyr):
        return literal, "literal"
    if key(literal) in known:  # the literal reading already matches a known family: keep it
        return literal, "literal"
    base = cyr.split()[0] if cyr.split() else cyr
    keys = {}
    for cand in candidates(base):
        k = key(cand)
        if k in known:
            keys[k] = known[k]
    if len(set(keys.values())) == 1:
        target = next(iter(keys.values()))
        # keep the grammatical gender of the literal reading (Jezionowski must not become Jesionowska)
        for m, f in (("ski", "ska"), ("cki", "cka"), ("dzki", "dzka")):
            if literal.endswith(m) and target.endswith(f):
                target = target[: -len(f)] + m
            elif literal.endswith(f) and target.endswith(m):
                target = target[: -len(m)] + f
        if key(target) == key(literal) and target == literal:
            return literal, "literal"
        return target, f"linked:{literal}"
    return literal, "literal"


def link(rows):
    known = known_surnames(rows)
    for r in rows:
        r["norm_source"] = "literal"
        new, src = link_one(r.get("surname_as_written"), r.get("surname_norm"), known)
        if src != "literal":
            r["surname_norm"], r["norm_source"] = new, src
        new, src = link_one(r.get("spouse_surname_as_written"), r.get("spouse_surname_norm"), known)
        if src != "literal":
            r["spouse_surname_norm"] = new
            r["norm_source"] = (r["norm_source"] + ";" if r["norm_source"] != "literal" else "") + "spouse_" + src
    return rows


def main():
    rows = []
    for p in sorted(glob.glob(os.path.join(RAW, "*.csv"))):
        rows += list(csv.DictReader(open(p, encoding="utf-8")))
    cyr_rows = [r for r in rows if is_cyr(r.get("surname_as_written"))]
    before = [r["surname_norm"] for r in cyr_rows]
    known = known_surnames(rows)
    link(rows)
    changed = [(b, r["surname_as_written"], r["surname_norm"]) for b, r in zip(before, cyr_rows) if b != r["surname_norm"]]
    hit_before = sum(1 for b in before if key(b) in known)
    hit_after = sum(1 for r in cyr_rows if key(r["surname_norm"]) in known)
    print(f"Cyrillic rows: {len(cyr_rows)}; surname matches a pre-1868 family: {hit_before} -> {hit_after}; "
          f"changed: {len(changed)}")
    for b, c, a in changed[:40]:
        print(f"  {c:20} {b:16} -> {a}")


if __name__ == "__main__":
    main()
