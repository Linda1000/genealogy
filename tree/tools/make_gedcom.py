#!/usr/bin/env python3
"""Write a copy of the tree with the research proposals merged in.

Input:  kruger24Nov.ged (unchanged), research/proposed_additions.csv, research/person_records.csv
Output: kruger24Nov_with_additions.ged

- New people and families get xrefs @IKR###@ / @FKR###@ and a NOTE saying they are research proposals, with confidence.
- Every new fact cites the existing source @S0129@ (Lipno Evangelical Church book register) with the act and a
  Skanoteka link; QUAY 3 = act read, 1 = index entry only.
- Changed facts on existing people keep the old value in a NOTE.
Run from tree/:  python3 tools/make_gedcom.py
"""

import csv
import os
import re

# Data is read from and written to the local working copy of the Redivis dataset: $GENEALOGY_DATA, default
# <repo>/.data, filled by `npm --prefix atlas run data:pull` and sent back by `data:push` (see README).
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(os.environ.get("GENEALOGY_DATA") or os.path.join(REPO, ".data"), "tree")
SRC = os.path.join(ROOT, "kruger24Nov.ged")
OUT = os.path.join(ROOT, "kruger24Nov_with_additions.ged")
SOURCE = "@S0129@"
KARL, EVA, F_KARL_EVA, F_EVA_GERMANN = "@I332678024368@", "@I332678024242@", "@F0137@", "@F0138@"
RESEARCH = "Research proposal (Lipno parish index and acts, Nov 2026)"

PLACES = {
    "Ryszewek": "Ryszewek, Lipno, Second Polish Republic",
    "Lipno": "Lipno, Congress Poland, Russia",
    "Rumunki Lipno": "Rumunki, Lipno, Congress Poland, Russia",
    "Lipno parish": "Lipno, Congress Poland, Russia",
    "Rumunki Karnkowo": "Karnkowo, Lipno, Congress Poland, Russia",
    "Złotoria, Prussia": "Złotoria, Thorn, West Prussia, Prussia",
    "Złotoria? (Prussia)": "Złotoria, Thorn, West Prussia, Prussia",
}
MON = {m: m.upper()[:3] for m in "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()}


def gdate(s):
    """Free-text date from the CSV -> GEDCOM date, plus any qualifier text."""
    s = (s or "").strip()
    if not s:
        return "", ""
    note = ""
    m = re.search(r"\((.*?)\)", s)
    if m:
        note = m.group(1)
        s = (s[:m.start()] + s[m.end():]).strip()
    s = re.sub(r"\s*/\s*", "/", s)
    # dual (Julian/Gregorian) dates: keep the Gregorian, which is the second
    m = re.match(r"^(\d{1,2})\s*([A-Za-z]{3})?/(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})$", s)
    if m:
        return f"{int(m.group(3))} {MON[m.group(4)[:3].title()]} {m.group(5)}", note
    pre = ""
    for word, tag in (("abt", "ABT"), ("about", "ABT"), ("before", "BEF"), ("after", "AFT")):
        if s.lower().startswith(word + " "):
            pre, s = tag + " ", s[len(word) + 1:]
    m = re.match(r"^(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})$", s)
    if m:
        return pre + f"{int(m.group(1))} {MON[m.group(2)[:3].title()]} {m.group(3)}", note
    m = re.match(r"^([A-Za-z]{3})[a-z]*\s+(\d{4})$", s)
    if m:
        return pre + f"{MON[m.group(1)[:3].title()]} {m.group(2)}", note
    m = re.match(r"^(\d{4})$", s)
    if m:
        return pre + m.group(1), note
    return "", (note + "; " if note else "") + s


def wrap(level, tag, text):
    """GEDCOM line with CONT for newlines and CONC for long lines."""
    out, first = [], True
    for para in text.split("\n"):
        chunks = [para[i:i + 200] for i in range(0, len(para), 200)] or [""]
        for j, c in enumerate(chunks):
            if first:
                out.append(f"{level} {tag} {c}".rstrip())
                first = False
            else:
                out.append(f"{level + 1} {'CONC' if j else 'CONT'} {c}".rstrip())
    return out


def citation(level, rec):
    lines = [f"{level} SOUR {SOURCE}", f"{level + 1} PAGE {rec['year']} {cat_name(rec)}, act {rec['act']}"]
    lines.append(f"{level + 1} QUAY {'3' if rec['read'] == 'yes' else '1' if rec['read'] == 'index' else '2'}")
    note = rec["label"] + (f". Skanoteka: {rec['url']}" if rec.get("url") else "")
    lines += wrap(level + 1, "NOTE", note)
    return lines


CAT = {"1": "births", "2": "marriages", "3": "deaths"}
# catalog numbers are per unit (1808-1823 units differ), so take the catalog name from the scan manifest
NAMES = {"ur": "births", "ma": "marriages", "zg": "deaths", "za": "banns"}  # Urodzenia, Małżeństwa, Zgony, Zapowiedzi
UNIT_CAT = {}
_man = os.path.join(os.path.dirname(ROOT), "skanoteka", "data", "id1196", "manifest.csv")
if os.path.exists(_man):
    for _r in csv.DictReader(open(_man, encoding="utf-8")):
        UNIT_CAT.setdefault((_r["unit"], _r["kt"]), NAMES.get(_r["catalog"][:2].lower(), _r["catalog"].lower()))


def cat_name(rec):
    return UNIT_CAT.get((rec.get("unit"), str(rec["kt"]))) or CAT.get(str(rec["kt"]), "records")

# ---- inputs ---------------------------------------------------------------------------------------
proposals = list(csv.DictReader(open(os.path.join(ROOT, "research", "proposed_additions.csv"), encoding="utf-8")))
records = list(csv.DictReader(open(os.path.join(ROOT, "research", "person_records.csv"), encoding="utf-8")))

# Skanoteka links for each record (same resolution as the atlas builder)
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(os.path.dirname(ROOT), "skanoteka", "data", "id1196", "_cache")


def act_url(unit, kt, act):
    for name in (f"id1196-sy{unit}-kt{kt}.html", f"id1196-sy{unit}.html"):
        p = os.path.join(CACHE, name)
        if not os.path.exists(p):
            continue
        for f in dict.fromkeys(re.findall(r"[?&](?:amp;)?plik=([^\s>&\"']+)", open(p, encoding="utf-8").read())):
            m = re.match(r"^(\d+)(?:-(\d+))?\.jpg$", f)
            if m and int(m.group(1)) <= int(act) <= int(m.group(2) or m.group(1)):
                return f"https://skanoteka.genealodzy.pl/index.php?op=pg&id=1196&sy={unit}&kt={kt}&plik={f}"
    return None


for r in records:
    r["url"] = act_url(r["unit"], r["kt"], r["act"])


def recs_for(name, by):
    first = name.split()[0]
    out = []
    for r in records:
        if r["person"] == name or (r["person"].split()[0] == first and r["person"].endswith(name.split()[-1])):
            if not by or not r["birth_year"] or abs(int(r["birth_year"]) - int(by)) <= 0:
                out.append(r)
    return out


# ---- new people ---------------------------------------------------------------------------------
new_indi, new_fam = [], []
ids = {}
n = 0
for p in proposals:
    if p["action"] != "add":
        continue
    n += 1
    xid = f"@IKR{n:03d}@"
    ids[(p["person"], p["relationship"])] = xid
    p["_id"] = xid
    p["_by"] = (re.search(r"\d{4}", p["birth"]) or [None])[0] if p["birth"] else None


def find(name, rel_contains):
    for (nm, rel), x in ids.items():
        if nm == name and rel_contains in rel:
            return x
    raise KeyError(name)


MIK, ANS = find("Michael Krüger", "father"), find("Anna Schwanke", "mother")
DAW, EWI, APO = find("Dawid Krüger", "brother"), find("Ewa Winter", "wife"), find("Anna Pohl", "wife")
KGE, AOT = find("Krystyan Germann", "husband"), find("Anna Ott (Otto)", "wife")
MDY, RMA, LWR = find("Marcin Dykau", "father"), find("Rozalia Mankej", "mother"), find("Louiza Wrzuk (or Wruk)", "wife")
JOH, LOU, MKR, CDI = "@I332700876897@", "@I332700897227@", "@I332691054528@", "@I332700858104@"
F_JOH_LOU, F_MKR_CDI, F_JOH_PARENTS, F_LOU_PARENTS = "@F0107@", "@F0026@", "@F0141@", "@F0071@"

fams = {  # new families: id -> (husband, wife, marriage lines)
    "@FKR001@": (MIK, ANS, []),
    "@FKR002@": (DAW, EWI, []),
    "@FKR003@": (DAW, APO, []),
    "@FKR004@": (KARL, AOT, ["1 MARR", "2 DATE ABT 1853", "2 NOTE Karl was a widower of Anna née Ott(o) at his marriage of Feb 1858 (Lipno 1858 marriages, act 21); this marriage is not in the Lipno index 1846-1858."]),
    "@FKR005@": (MDY, RMA, []),
    "@FKR006@": (MKR, LWR, ["1 MARR", "2 DATE BEF NOV 1849", "2 NOTE Michael was a widower of Louiza at his marriage of Nov 1849 (Lipno 1849 marriages, act 69); this marriage is probably in the Lipno registers of the early to mid 1840s."]),
}
children = {"@FKR001@": [KARL, DAW], "@FKR002@": [], "@FKR003@": [], "@FKR005@": [CDI], F_KARL_EVA: []}
famc, fams_of = {}, {}
for p in proposals:
    if p["action"] != "add":
        continue
    rel = p["relationship"]
    if rel.startswith(("son of Karl", "daughter of Karl")):
        children[F_KARL_EVA].append(p["_id"]); famc[p["_id"]] = F_KARL_EVA
    elif "Dawid & Anna Pohl" in rel:
        children["@FKR003@"].append(p["_id"]); famc[p["_id"]] = "@FKR003@"
    elif "Dawid & Ewa Winter" in rel:
        children["@FKR002@"].append(p["_id"]); famc[p["_id"]] = "@FKR002@"
famc[DAW] = "@FKR001@"
for fid, (h, w, _) in fams.items():
    for x in (h, w):
        if x.startswith("@IKR"):  # existing people (Karl, Michael Krause) get their FAMS lines added below
            fams_of.setdefault(x, []).append(fid)
fams_of.setdefault(KGE, []).append(F_EVA_GERMANN)

for p in proposals:
    if p["action"] != "add":
        continue
    xid, name = p["_id"], p["person"]
    alt = ""
    clean = name
    m = re.search(r"\s*\((?:or )?([^)]*)\)", clean)
    if m:
        alt, clean = m.group(1), (clean[:m.start()] + clean[m.end():]).strip()
    given, sur = (clean.rsplit(" ", 1) + [""])[:2]
    if "/" in given:  # alternative readings of a given name: keep the first, note the rest
        first, *others = given.split("/")
        alt = ", ".join(filter(None, [alt] + [first.rsplit(" ", 1)[0] + " " + o if " " in first else o for o in others]))
        given = first
    lines = [f"0 {xid} INDI", f"1 NAME {given} /{sur}/", f"2 GIVN {given}", f"2 SURN {sur}", f"1 SEX {p['sex']}"]
    my = recs_for(name, p["_by"])
    birth_recs = [r for r in my if r["role"] == "child"]
    death_recs = [r for r in my if r["role"] == "deceased"]
    d, q = gdate(p["birth"])
    if d or p["birth_place"]:
        lines.append("1 BIRT")
        if d:
            lines.append(f"2 DATE {d}")
        if p["birth_place"]:
            lines.append(f"2 PLAC {PLACES.get(p['birth_place'], p['birth_place'])}")
        if q:
            lines += wrap(2, "NOTE", q)
        for r in birth_recs:
            lines += citation(2, r)
    d, q = gdate(p["death"])
    if d or death_recs:
        lines.append("1 DEAT")
        if d:
            lines.append(f"2 DATE {d}")
        if p["death_place"] and not p["death_place"].startswith("Lipno parish"):
            lines.append(f"2 PLAC {PLACES.get(p['death_place'], p['death_place'])}")
        if q:
            lines += wrap(2, "NOTE", q)
        for r in death_recs:
            lines += citation(2, r)
    for r in my:
        if r not in birth_recs and r not in death_recs:
            lines += citation(1, r)
    if xid in famc:
        lines += [f"1 FAMC {famc[xid]}", "2 PEDI birth"]
    for f in fams_of.get(xid, []):
        lines.append(f"1 FAMS {f}")
    note = f"{RESEARCH}. {p['relationship'][:1].upper() + p['relationship'][1:]}. Confidence: {p['confidence']}. Evidence: {p['evidence']}"
    if alt:
        note += f". Name also read or written as: {alt}"
    if p["notes"]:
        note += f". {p['notes']}"
    lines += wrap(1, "NOTE", note)
    new_indi.append(lines)

for fid, (h, w, marr) in fams.items():
    lines = [f"0 {fid} FAM", f"1 HUSB {h}", f"1 WIFE {w}"] + marr
    lines += [f"1 CHIL {c}" for c in children.get(fid, [])]
    lines += wrap(1, "NOTE", f"{RESEARCH}.")
    new_fam.append(lines)

# ---- edits to existing records ------------------------------------------------------------------
text = open(SRC, encoding="utf-8").read().split("\n")


def record_span(xref):
    start = next(i for i, l in enumerate(text) if l.startswith(f"0 {xref} "))
    end = next(i for i in range(start + 1, len(text)) if text[i].startswith("0 "))
    return start, end


def insert_before_chan(xref, new_lines):
    s, e = record_span(xref)
    pos = next((i for i in range(s, e) if text[i] == "1 CHAN"), e)
    text[pos:pos] = new_lines


def replace_in_event(xref, event, old, new_lines):
    s, e = record_span(xref)
    ev = next(i for i in range(s, e) if text[i] == f"1 {event}")
    j = next(i for i in range(ev + 1, e) if text[i] == old)
    text[j:j + 1] = new_lines


def rec(person, unit, act):
    return next(r for r in records if r["person"] == person and r["unit"] == unit and r["act"] == str(act))


# Karl: birth about 1830, probably at Złotoria; parents; first family
replace_in_event(KARL, "BIRT", "2 DATE 1832", ["2 DATE ABT 1830", "2 PLAC Złotoria, Thorn, West Prussia, Prussia"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: 1832, no place. Ages in nine later records point to 1829-1831 "
                        "(only the 1858 marriage gives 25). Birthplace written 'Złotolesie' in 1858 (no such place); "
                        "probably Złotoria, where his probable brother Dawid was born. Confidence: medium."))
insert_before_chan(KARL, ["1 FAMC @FKR001@", "2 PEDI birth", "1 FAMS @FKR004@"]
                   + citation(1, rec("Karl Krüger", "1881", 92)))
# Eva: died 29 Jan 1880
replace_in_event(EVA, "DEAT", "2 DATE 1894", ["2 DATE 29 JAN 1880", "2 PLAC Ryszewek, Lipno, Second Polish Republic"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: 1894. Died the day her daughter Emilia was born, 'in her 45th "
                        "year' (Lipno 1880 births, act 41). Confidence: high.")
                 + citation(2, rec("Eva Lemke", "1880", 41)) + citation(2, rec("Eva Lemke", "1880", 45)))
# Eva's first marriage: add Krystyan Germann as husband
s, _ = record_span(F_EVA_GERMANN)
text[s + 1:s + 1] = [f"1 HUSB {KGE}"]
insert_before_chan(F_EVA_GERMANN, citation(1, rec("Krystyan Germann", "1851", 74)))
# Eva's parents: the 1851 act confirms them
insert_before_chan("@F0141@", citation(1, dict(rec("Eva Lemke", "1851", 74),
                   label="Confirms Eva's parents: the late farmer Jan Lemke and Ewa née Rychert")))
# Karl & Eva: the nine further children
insert_before_chan(F_KARL_EVA, [f"1 CHIL {c}" for c in children[F_KARL_EVA]])
# list all of Karl & Eva's children in birth order (Karl Ferdinand, b. 1862, sits between Matylda and Augusta)
s0, e0 = record_span(F_KARL_EVA)
chil = [i for i in range(s0, e0) if text[i].startswith("1 CHIL ")]
by_birth = {"@I332386029191@": 1862.4}
for p in proposals:
    if p.get("_id") in children[F_KARL_EVA]:
        by_birth[p["_id"]] = int(re.search(r"\d{4}", p["birth"]).group(0)) + (0.5 if p["person"].startswith("Emilia") else 0)
ordered = sorted((text[i] for i in chil), key=lambda l: by_birth.get(l.split()[2], 9999))
for i, l in zip(chil, ordered):
    text[i] = l
# Karl Ferdinand: flag the birth date for checking (do not change it)
insert_before_chan("@I332386029191@", wrap(1, "NOTE", f"{RESEARCH}: the birth act (Lipno 1862 births, act 140, written "
                   "21 May 1862) was read as born 19 May 1862; the tree has 29 May. Check whether the act gives "
                   "two calendar dates (e.g. 17/29 May)."))

# ---- Lemke / Krause acts read in Nov 2026 (1841 marriage act 56, 1849 marriage act 69, 1890 death act 137) ----
# Johann Lemke: died 12 Sep 1890 at Tomaszewo
insert_before_chan(JOH, ["1 DEAT", "2 DATE 12 SEP 1890", "2 PLAC Tomaszewo, Lipno, Second Polish Republic"]
                   + wrap(2, "NOTE", f"{RESEARCH}. Died 31 Aug / 12 Sep 1890 at Tomaszewo, aged 65, a farmer, son of the "
                          "late Johann and Eva née Rychert[?], leaving the widow Ludowika née Bluemke[?]. Reported by "
                          "Gottlieb Lembke, 43 (very likely a son, b. abt 1847; not yet confirmed), and Karl Krause, 28, "
                          "both farmers of Tomaszewo. Confidence: high.")
                   + citation(2, rec("Johann Lemke", "1890", 137)))
# Johann & Louise's marriage: act 56 (the index says 58)
insert_before_chan(F_JOH_LOU, citation(1, rec("Johann Lemke", "1841", 56))
                   + wrap(1, "NOTE", f"{RESEARCH}: the marriage is act 56 of 1841; the parish index lists it as act 58, "
                          "which is another couple (Jerzy Goertz). Louiza (1841) and Ludowika (1890) are the same wife."))
insert_before_chan(F_JOH_PARENTS, citation(1, dict(rec("Johann Lemke", "1841", 56),
                   label="Confirms Johann's parents: Jan Lemke and Ewa née Rychert of Ryszewko")))
insert_before_chan(F_LOU_PARENTS, citation(1, dict(rec("Louise Blümke", "1841", 56),
                   label="Confirms Louise's parents: Jan Bluemke and Zuzanna née Holc (or Holz), of Białe Błoto")))
# Louise: born in Rybitwy; widow in 1890
replace_in_event(LOU, "BIRT", "2 PLAC Biale Blota 52 49 N 18 58 E, Lipno,, Bydgoszcz, Kujawsko-Pomorskie, Poland",
                 ["2 PLAC Rybitwy, Lipno, Congress Poland, Russia"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: Białe Błota (52 49 N 18 58 E), where she lived with her parents in "
                        "1841. The marriage act says she was born in Rybitwy, aged 18 in Nov 1841. Confidence: high.")
                 + citation(2, rec("Louise Blümke", "1841", 56)))
insert_before_chan(LOU, citation(1, rec("Louise Blümke", "1890", 137)))
# Michael Krause: born about 1823; second marriage to Caroline Dickau 18 Nov 1849; first wife Louiza
replace_in_event(MKR, "BIRT", "2 DATE 1813", ["2 DATE ABT 1823"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: 1813. Aged 26 at his marriage of Nov 1849 (Lipno 1849 marriages, "
                        "act 69). The birthplace Tomaszewo is not confirmed by that act. Confidence: medium."))
insert_before_chan(MKR, ["1 FAMS @FKR006@"]
                   + wrap(1, "NOTE", f"{RESEARCH}: in 1849 a cottager (komornik) at Rumunki Jasień."))
insert_before_chan(F_MKR_CDI, ["1 MARR", "2 DATE 18 NOV 1849", "2 PLAC Lipno, Congress Poland, Russia"]
                   + wrap(2, "NOTE", f"{RESEARCH}. Michał Krauze, widower, and Karolina Dykau, both of Rumunki Jasień. "
                          "The parish index lists this marriage as act 68, which is another couple (Marcin Meling).")
                   + citation(2, rec("Michael Krause", "1849", 69)))
# Caroline Dickau: born about 1820 at Rumunki Fabijanki; parents Marcin Dykau and Rozalia Mankej
replace_in_event(CDI, "BIRT", "2 DATE 1825", ["2 DATE ABT 1820"])
replace_in_event(CDI, "BIRT", "2 PLAC Tomaszewo, Lipno, Second Polish Republic",
                 ["2 PLAC Rumunki Fabijanki, Lipno, Congress Poland, Russia"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: 1825, Tomaszewo. Aged 29 and born at Rumunki Fabijanki per her "
                        "marriage act (Lipno 1849 marriages, act 69), where her name is written Karolina Dykau. "
                        "Confidence: high.")
                 + citation(2, rec("Caroline Dickau", "1849", 69)))
insert_before_chan(CDI, ["1 FAMC @FKR005@", "2 PEDI birth"])

# ---- Rychert / Lemke acts read in Dec 2026 (1818 marriage act 13, 1839 death act 17, 1848 death act 88) ----
JLS, ERY_T, SAM, ELE = "@I332700853391@", "@I332690835706@", "@I0031@", "@I0032@"
# Jan Lemke & Ewa Rychert married 3 Nov 1818 (tree: abt 1820)
replace_in_event(F_JOH_PARENTS, "MARR", "2 DATE ABT 1820", ["2 DATE 3 NOV 1818", "2 PLAC Lipno, Congress Poland, Russia"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: abt 1820. Jan Lemka, bachelor, of Ryszewek, and Ewa Rychter, of "
                        "Rumunki Witkowskie; banns 18 and 25 Oct 1818. Witnesses Piotr Rychert and Marcin Rychert (40) of "
                        "Rumunki Witkowskie, Jonasz Wolenberg (33) and Krzysztof Semerau (57) of Ryszewek. Confidence: high.")
                 + citation(2, rec("Johann Lemke", "1818b", 13)))
replace_in_event(JLS, "BIRT", "2 DATE 1795", ["2 DATE ABT 1800"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: 1795. Aged 18 [?] at his marriage of 3 Nov 1818 (Lipno 1818 "
                        "marriages, act 13), son of the farmer Jan Lemka of Rumunki Ryszewek and Anna née Lenge [?]. "
                        "Confidence: medium (the age word is hard to read)."))
insert_before_chan(ERY_T, wrap(1, "NOTE", f"{RESEARCH}: aged 19 [?] at her marriage of 3 Nov 1818 (Lipno 1818 marriages, "
                               "act 13); her birth certificate came from the Bobrowniki [?] church books, so the tree's "
                               "birthplace Tomaszewo is not confirmed. She lived with her parents at Rumunki Witkowskie.")
                   + citation(1, rec("Eva Rychert", "1818b", 13)))
# Samuel Rychert: born about 1771, died 17 Feb 1839 at Budy Witkowo
insert_before_chan(SAM, ["1 BIRT", "2 DATE ABT 1771"]
                   + wrap(2, "NOTE", f"{RESEARCH}. Aged 68 at his death in Feb 1839. Confidence: medium.")
                   + ["1 DEAT", "2 DATE 17 FEB 1839", "2 PLAC Witkowo, Lipno, Congress Poland, Russia"]
                   + wrap(2, "NOTE", f"{RESEARCH}. Died at 2 a.m. at Budy Witkowo (Rumunki Witkowskie), a farmer "
                          "(gospodarz), aged 68, leaving his widow Eleonora née Klejer. Reported by Michał Wyche [?], 30, "
                          "and Michał Breze [?], 48, farmers of Budy Witkowo. Confidence: high.")
                   + citation(2, rec("Samuel Rychert", "1839", 17)))
# Eleonora: maiden name Klejer (Kleyer); born about 1776; died 22 Feb 1848 at Ryszewek
insert_before_chan(ELE, ["1 NAME Eleonora /Klejer/", "2 TYPE aka", "2 GIVN Eleonora", "2 SURN Klejer"]
                   + ["1 BIRT", "2 DATE ABT 1776"]
                   + wrap(2, "NOTE", f"{RESEARCH}. Aged 72 at her death in Feb 1848. Confidence: medium.")
                   + ["1 DEAT", "2 DATE 22 FEB 1848", "2 PLAC Ryszewek, Lipno, Congress Poland, Russia"]
                   + wrap(2, "NOTE", f"{RESEARCH}. Died at 10 p.m. at Ryszewek, aged 72, a cottager (komornica), widow "
                          "of Samuel Rychert; written 'Eleonora z Klejerów Rychertowa'. Reported by Jan Lemke, 27 (her "
                          "grandson), and Piotr Felt, 34, farmers of Ryszewek. Confidence: high.")
                   + citation(2, rec("Eleonora Kleym", "1848", 88))
                   + wrap(1, "NOTE", f"{RESEARCH}: her maiden name is Klejer (Kleyer) in both her husband's death act "
                          "(1839, act 17) and her own (1848, act 88); 'Kleym' is a reading of the 1818 marriage act, which "
                          "probably says Kleyer too. Not Klein.")
                   + citation(1, rec("Eleonora Kleym", "1839", 17)))

# ---- Lemke / Krause / Schwenk acts read in Dec 2026 (1853 birth act 182, 1873 marriage acts 42 and 53) ----
LEO, KKR, MLE, GSW, GSS, CMA = ("@I332681271390@", "@I332678024126@", "@I332678855967@", "@I332670948143@",
                                "@I332669628090@", "@I332670948300@")
F_KKR_LEO, F_GSS_ANNA = "@F0130@", "@F0213@"
replace_in_event(LEO, "BIRT", "2 DATE 1854", ["2 DATE 21 AUG 1853", "2 PLAC Tomaszewo, Lipno, Congress Poland, Russia"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: 1854. Born at 3 a.m. at Tomaszewo, baptised Leopoldina; daughter "
                        "of Michał Lembke, 27, farmer of Tomaszewo, and Maria née Runkel, 31. Godparents Michał Hoffmann and "
                        "Louiza Lembke; witnesses Michał Hoffmann, 24, and Jan Lembke, 32. Confidence: high.")
                 + citation(2, rec("Leopoldine Lemke", "1853", 182)))
insert_before_chan(F_KKR_LEO, ["1 MARR", "2 DATE 25 NOV 1873", "2 PLAC Lipno, Congress Poland, Russia"]
                   + wrap(2, "NOTE", f"{RESEARCH}. Act dated 13/25 Nov 1873. Karl Krause, bachelor, landowner of Jasień, "
                          "22, son of Michał Krause and Karolina née Dykau; Leopoldyna Lemke, 20, of Tomaszewo, daughter of "
                          "the late Michał Lemke and Maria née Runkel, married with the consent of her uncle and guardian Jan "
                          "Lemke (52, landowner of Tomaszewo, witness). Other witness: Michał Ott, 40, of Ryszewek.")
                   + citation(2, rec("Karl Krause", "1873", 53)))
replace_in_event(KKR, "BIRT", "2 DATE 1852", ["2 DATE ABT 1851"]
                 + wrap(2, "NOTE", f"{RESEARCH}. Was: 1852. Aged 22 at his marriage of 25 Nov 1873 and born in Jasień "
                        "(Lipno 1873 marriages, act 53); the birth index has a Karol Krauze in 1851 (act 266). "
                        "Confidence: medium."))
replace_in_event(MLE, "DEAT", "2 PLAC Tomaszewo, Lipno, Second Polish Republic",
                 ["2 DATE BEF NOV 1873", "2 PLAC Tomaszewo, Lipno, Second Polish Republic"]
                 + wrap(2, "NOTE", f"{RESEARCH}. 'The late Michał Lemke' at his daughter Leopoldyna's marriage of Nov "
                        "1873; his brother Jan was her guardian. Confidence: high.")
                 + citation(2, rec("Michael Lemke", "1873", 53)))
insert_before_chan(MLE, citation(1, rec("Michael Lemke", "1853", 182)))
insert_before_chan(GSW, wrap(1, "NOTE", f"{RESEARCH}: his son Gustav's marriage act of 30 Oct / 11 Nov 1873 names the groom's "
                             "parents as the late Gottlieb Schwenk and Christina née Maschke, so the death in 1887 may be "
                             "wrong. Confidence: medium.")
                   + citation(1, rec("Gottlieb Schwenk G8MB-7K9", "1873", 42)))
insert_before_chan(CMA, ["1 DEAT", "2 DATE BEF NOV 1873"]
                   + wrap(2, "NOTE", f"{RESEARCH}. 'The late' at her son Gustav's marriage of Nov 1873. Confidence: medium.")
                   + citation(2, rec("Christina Maschke", "1873", 42)))
insert_before_chan(F_GSS_ANNA, citation(1, dict(rec("Gottlieb Gustav Schwenk", "1873", 42),
                   label="Confirms the marriage of 30 Oct / 11 Nov 1873: Gustav Schwenk, 23, bachelor, landowner of Obory, "
                         "born 'Nagruta' [?] in Prussia, son of the late Gottlieb Schwenk and Christina née Maschke; Anna "
                         "Harbart, 17, born and living in Buchowo, daughter of Michał Harbart (present) and Karolina née Zander")))

# ---- write --------------------------------------------------------------------------------------
trlr = text.index("0 TRLR")
block = [l for r in new_indi + new_fam for l in r]
text[trlr:trlr] = block
# header note
h = text.index("1 GEDC")
text[h:h] = wrap(1, "NOTE", "Copy of kruger24Nov.ged with research proposals from the Lipno parish records merged in "
                 "(new records @IKR###@ / @FKR###@; changed facts keep the old value in a NOTE).")
open(OUT, "w", encoding="utf-8").write("\n".join(text))
print(f"wrote {OUT}: {len(new_indi)} new people, {len(new_fam)} new families")
