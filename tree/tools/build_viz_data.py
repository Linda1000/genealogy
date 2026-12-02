#!/usr/bin/env python3
"""Build the dataset for the people/places map: tree people with events in the Lipno–Toruń region,
plus the proposed additions from research/proposed_additions.csv.

Usage: python3 build_viz_data.py   (run from tree/) -> viz/data.json
"""

import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ged  # noqa: E402

# Data is read from and written to the local working copy of the Redivis dataset: $GENEALOGY_DATA, default
# <repo>/.data, filled by `npm --prefix atlas run data:pull` and sent back by `data:push` (see README).
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(os.environ.get("GENEALOGY_DATA") or os.path.join(REPO, ".data"), "tree")

# --- places -------------------------------------------------------------------------------------
places = {}
for r in csv.DictReader(open(os.path.join(ROOT, "places", "gazetteer.csv"), encoding="utf-8")):
    if r["lat"]:
        places[r["place"]] = {"name": r["place"], "lat": float(r["lat"]), "lon": float(r["lon"]),
                              "alt": r["names_in_records"], "admin": r["admin_today"]}
for r in csv.DictReader(open(os.path.join(ROOT, "places", "gazetteer_raw3.csv"), encoding="utf-8")):
    places[r["key"]] = {"name": r["key"], "lat": float(r["lat"]), "lon": float(r["lon"]), "alt": "",
                        "admin": r["osm_name"].split(",")[1].strip() if "," in r["osm_name"] else ""}

RULES = [  # (regex on the place string, gazetteer key)
    (r"Ryszewek|Rysiewek", "Ryszewek"), (r"Tomaszewo", "Tomaszewo"), (r"Buchowo", "Buchowo (Buchowo Kikolskie)"),
    (r"Mazowsze", "Mazowsze"), (r"Barany", "Barany"), (r"Ostrowite, Lipno", "Ostrowite"),
    (r"Liciszew", "Liciszewy"), (r"Morgow", "Morgowo"), (r"Jasien", "Jasień"), (r"Biale Blota", "Białe Błota"),
    (r"Rybitwy", "Rybitwy (Stare Rybitwy)"), (r"Żałe|Zale,", "Żałe"), (r"Fabianki", "Fabianki"),
    (r"Rogowko|Rogówko", "Rogówko"), (r"Grębocin|Grembotschin", "Grębocin"), (r"Leibitsch|Lubicz", "Lubicz Górny"),
    (r"Thorn|Toru[nń]", "Toruń"), (r"Watterowo", "Watorowo"), (r"Leistenau", "Lisnowo"), (r"Rehden", "Radzyń Chełmiński"),
    (r"Kruschin", "Kruszyny"), (r"Brudzaw", "Brudzawy"), (r"Wrotzk", "Wrocki"), (r"Buczek", "Buczek"),
    (r"Grutta", "Gruta"), (r"Ksionsken", "Książki"), (r"Złotoria|Zlotoria", "Złotoria"),
    (r"Karnkowo", "Karnkowo"), (r"Lipno", "Lipno"),
]


def resolve(s):
    for pat, key in RULES:
        if re.search(pat, s or "", re.I):
            if key not in places:
                return None
            return key
    return None


# --- tree people ---------------------------------------------------------------------------------
I, F, N, S = ged.parse(os.path.join(ROOT, "kruger24Nov.ged"))
TYPE = {"BIRT": "birth", "DEAT": "death", "MARR": "marriage", "RESI": "residence", "BURI": "burial", "CHR": "birth"}
people = {}
for pid, p in I.items():
    evs = []
    for e in p["events"]:
        t = TYPE.get(e["tag"]) or ("marriage" if "arri" in (e["type"] or "") else None)
        if not t:
            continue
        evs.append({"type": t, "year": ged.year(e["date"]), "date": e["date"], "place": resolve(e["place"]),
                    "place_text": e["place"]})
    for fid in p["fams"]:
        f = F[fid]
        if f["marr"]:
            e = f["marr"]
            other = f["wife"] if f["husb"] == pid else f["husb"]
            evs.append({"type": "marriage", "year": ged.year(e["date"]), "date": e["date"], "place": resolve(e["place"]),
                        "place_text": e["place"], "with": other})
    people[pid] = {"id": pid, "name": p["name"], "surname": p["surname"], "sex": p["sex"], "status": "tree",
                   "events": evs, "parents": [], "spouses": [], "children": [], "note": ""}
for fid, f in F.items():
    par = [x for x in (f["husb"], f["wife"]) if x]
    for c in f["chil"]:
        people[c]["parents"] += par
        for x in par:
            people[x]["children"].append(c)
    if len(par) == 2:
        people[par[0]]["spouses"].append(par[1])
        people[par[1]]["spouses"].append(par[0])

regional = {pid for pid, p in people.items() if any(e["place"] for e in p["events"])}

# --- apply research changes and additions --------------------------------------------------------
KARL, EVA, KF = "@I332678024368@", "@I332678024242@", "@I332386029191@"
people[KARL]["events"] = [e for e in people[KARL]["events"] if e["type"] != "birth"] + [
    {"type": "birth", "year": 1830, "date": "abt 1830", "place": "Złotoria", "place_text": "Złotoria? (1858: 'Złotolesie')", "proposed": True},
    {"type": "residence", "year": 1858, "date": "1858", "place": "Morgowo", "place_text": "Morgowo (1858 marriage act)", "proposed": True},
]
people[KARL]["note"] = "Birth about 1830 (not 1832) and birthplace Złotoria are research proposals."
people[EVA]["events"] = [e for e in people[EVA]["events"] if e["type"] != "death"] + [
    {"type": "death", "year": 1880, "date": "29 Jan 1880", "place": "Ryszewek", "place_text": "Ryszewek (1880 birth act 41; death act 45)", "proposed": True}]
people[EVA]["note"] = "Tree has death 1894; the 1880 records show she died 29 Jan 1880."

# Lemke / Krause acts read in Nov 2026: Lipno 1841 marriage act 56, 1849 marriage act 69, 1890 death act 137
JOH, LOU, MKR, CDI = "@I332700876897@", "@I332700897227@", "@I332691054528@", "@I332700858104@"


def set_birth(pid, year, date, place, place_text):
    old = next((e for e in people[pid]["events"] if e["type"] == "birth"), None)
    people[pid]["events"] = [e for e in people[pid]["events"] if e["type"] != "birth"] + [
        {"type": "birth", "year": year, "date": date, "place": place if place in places else (old or {}).get("place"),
         "place_text": place_text or (old or {}).get("place_text"), "proposed": True}]


people[JOH]["events"].append({"type": "death", "year": 1890, "date": "12 Sep 1890", "place": "Tomaszewo",
                              "place_text": "Tomaszewo (1890 death act 137)", "proposed": True})
people[JOH]["note"] = ("Died 12 Sep 1890 at Tomaszewo, aged 65 (1890 death act 137). Married Louiza Bluemke 23 Nov 1841 "
                       "(act 56; the index says 58). Gottlieb Lembke (b. abt 1847), who reported the death, is very likely a son.")
set_birth(LOU, 1823, "abt 1823", "Rybitwy (Stare Rybitwy)", "Rybitwy (1841 marriage act 56)")
people[LOU]["events"].append({"type": "residence", "year": 1890, "date": "Sep 1890", "place": "Tomaszewo",
                              "place_text": "Tomaszewo, widow (1890 death act 137)", "proposed": True})
people[LOU]["note"] = ("Born in Rybitwy (tree: Białe Błota, where she lived with her parents in 1841). Louiza (1841) and "
                       "Ludowika (1890) are both forms of Louise; she was alive as Johann's widow in Sep 1890.")
set_birth(MKR, 1823, "abt 1823", None, None)
set_birth(CDI, 1820, "abt 1820", "Fabianki", "Rumunki Fabijanki (1849 marriage act 69)")
for a, b in ((MKR, CDI), (CDI, MKR)):
    people[a]["events"] += [
        {"type": "marriage", "year": 1849, "date": "18 Nov 1849", "place": "Lipno", "place_text": "Lipno (1849 marriage act 69)",
         "with": b, "proposed": True},
        {"type": "residence", "year": 1849, "date": "1849", "place": "Jasień", "place_text": "Rumunki Jasień (1849 marriage act 69)",
         "proposed": True}]
people[MKR]["note"] = ("Born about 1823 (aged 26 in Nov 1849; tree: 1813). A cottager at Rumunki Jasień and a widower of "
                       "Louiza when he married Karolina Dykau (1849 marriage act 69; the index says 68).")
people[CDI]["note"] = ("Karolina Dykau, born about 1820 at Rumunki Fabijanki (tree: 1825, Tomaszewo), daughter of the late "
                       "Marcin Dykau and Rozalia née Mankej (1849 marriage act 69).")
for pid in (JOH, LOU, MKR, CDI):
    regional.add(pid)

# Rychert / Lemke acts read in Dec 2026: Lipno 1818 marriage act 13, 1839 death act 17, 1848 death act 88
JLS, ERY_T, SAM, ELE = "@I332700853391@", "@I332690835706@", "@I0031@", "@I0032@"
for a, b in ((JLS, ERY_T), (ERY_T, JLS)):
    people[a]["events"] = [e for e in people[a]["events"] if not (e["type"] == "marriage" and e.get("with") == b)] + [
        {"type": "marriage", "year": 1818, "date": "3 Nov 1818", "place": "Lipno", "place_text": "Lipno (1818 marriage act 13)",
         "with": b, "proposed": True}]
set_birth(JLS, 1800, "abt 1800", None, None)
people[JLS]["note"] = ("Married Ewa Rychter (Rychert) on 3 Nov 1818 (Lipno 1818 marriage act 13; tree: abt 1820), a bachelor aged "
                       "18 [?] (tree birth 1795), son of the farmer Jan Lemka of Rumunki Ryszewek and Anna née Lenge [?].")
people[ERY_T]["events"].append({"type": "residence", "year": 1818, "date": "1818", "place": "Witkowo",
                                "place_text": "Rumunki Witkowskie, with her parents (1818 marriage act 13)", "proposed": True})
people[ERY_T]["note"] = ("Aged 19 [?] at her marriage of 3 Nov 1818; her birth certificate came from the Bobrowniki [?] church "
                         "books (tree birthplace Tomaszewo not confirmed). Daughter of Samuel Rychert and Eleonora née Klejer.")
set_birth(SAM, 1771, "abt 1771", None, None)
people[SAM]["events"] = [e for e in people[SAM]["events"] if e["type"] != "residence"] + [
    {"type": "residence", "year": 1818, "date": "1818", "place": "Witkowo", "place_text": "Rumunki Witkowskie (1818 marriage act 13)",
     "proposed": True},
    {"type": "death", "year": 1839, "date": "17 Feb 1839", "place": "Witkowo", "place_text": "Budy Witkowo (1839 death act 17)",
     "proposed": True}]
people[SAM]["note"] = ("Died 17 Feb 1839 at Budy Witkowo (Rumunki Witkowskie), aged 68, a farmer, leaving his widow Eleonora "
                       "née Klejer (Lipno 1839 death act 17).")
set_birth(ELE, 1776, "abt 1776", None, None)
people[ELE]["events"].append({"type": "death", "year": 1848, "date": "22 Feb 1848", "place": "Ryszewek",
                              "place_text": "Ryszewek (1848 death act 88)", "proposed": True})
people[ELE]["note"] = ("Maiden name Klejer (Kleyer) in both death acts; the tree's 'Kleym' is a reading of the 1818 act. Died at "
                       "Ryszewek on 22 Feb 1848, aged 72, a cottager and widow of Samuel Rychert; reported by her grandson Jan "
                       "Lemke, 27 (Lipno 1848 death act 88).")
for pid in (JLS, ERY_T, SAM, ELE):
    regional.add(pid)

# Lemke / Krause / Schwenk acts read in Dec 2026: 1853 birth act 182, 1873 marriage acts 42 and 53
LEO, KKR, MLE, GSW, GSS, CMA = ("@I332681271390@", "@I332678024126@", "@I332678855967@", "@I332670948143@",
                                "@I332669628090@", "@I332670948300@")
set_birth(LEO, 1853, "21 Aug 1853", "Tomaszewo", "Tomaszewo (1853 birth act 182)")
set_birth(KKR, 1851, "abt 1851", None, None)
for a, b in ((LEO, KKR), (KKR, LEO)):
    people[a]["events"].append({"type": "marriage", "year": 1873, "date": "25 Nov 1873", "place": "Lipno",
                                "place_text": "Lipno (1873 marriage act 53)", "with": b, "proposed": True})
people[LEO]["note"] = ("Born 21 Aug 1853 at Tomaszewo (1853 birth act 182; tree: 1854). Married Karl Krause on 25 Nov 1873 "
                       "(1873 marriage act 53), with the consent of her uncle and guardian Jan Lemke; her father Michał was dead.")
people[KKR]["note"] = ("Aged 22 at his marriage to Leopoldyna Lemke on 25 Nov 1873, a landowner of Jasień, son of Michał Krause "
                       "and Karolina née Dykau (1873 marriage act 53; tree birth 1852).")
people[MLE]["note"] = ("Michał Lembke, 27, farmer of Tomaszewo, in Aug 1853 (1853 birth act 182). Dead by Nov 1873, when his "
                       "brother Jan was guardian of his daughter Leopoldyna (1873 marriage act 53).")
people[GSW]["note"] = ("His son Gustav's marriage act of Nov 1873 (1873 marriage act 42) calls him and his wife Christina née "
                       "Maschke 'the late'; the tree's death in 1887 needs checking.")
people[CMA]["note"] = "Dead by Nov 1873 (her son Gustav's marriage act, 1873 marriage act 42)."
people[GSS]["events"].append({"type": "residence", "year": 1873, "date": "1873", "place": None,
                              "place_text": "Obory, landowner (1873 marriage act 42)", "proposed": True})
people[GSS]["note"] = ("Married Anna Harbart of Buchowo on 11 Nov 1873 (1873 marriage act 42), aged 23, a landowner of Obory, "
                       "born in 'Nagruta' [?] in Prussia (tree: Rehden), son of the late Gottlieb Schwenk and Christina née Maschke.")
for pid in (LEO, KKR):
    regional.add(pid)

NAME_TO_ID = {"Karl Krüger": KARL, "Eva Lemke": EVA, "Karl Ferdinand Krüger": KF}
FAMILY_OF = {"karl & eva": ([KARL, EVA]), "dawid & anna pohl": None, "dawid & ewa winter": None}


def year_of(s):
    m = re.search(r"(\d{4})", s or "")
    return int(m.group(1)) if m else None


new_ids = {}
rows = list(csv.DictReader(open(os.path.join(ROOT, "research", "proposed_additions.csv"), encoding="utf-8")))
for i, r in enumerate(rows):
    if r["action"] != "add":
        continue
    pid = f"P{i}"
    evs = []
    if year_of(r["birth"]) or r["birth_place"]:
        evs.append({"type": "birth", "year": year_of(r["birth"]), "date": r["birth"], "place": resolve(r["birth_place"]),
                    "place_text": r["birth_place"], "proposed": True})
    if year_of(r["death"]) and "before" not in r["death"] and "after" not in r["death"]:
        evs.append({"type": "death", "year": year_of(r["death"]), "date": r["death"], "place": resolve(r["death_place"]) or resolve(r["birth_place"]),
                    "place_text": r["death_place"], "proposed": True})
    people[pid] = {"id": pid, "name": r["person"], "surname": r["person"].split()[-1], "sex": r["sex"], "status": "proposed",
                   "confidence": r["confidence"], "relation": r["relationship"], "evidence": r["evidence"],
                   "events": evs, "parents": [], "spouses": [], "children": [], "note": r["notes"]}
    new_ids[r["person"] + "|" + r["relationship"]] = pid
    regional.add(pid)

# relationships for the additions
def find(name, rel_contains):
    for k, v in new_ids.items():
        n, rel = k.split("|")
        if n == name and rel_contains in rel:
            return v
    return None


MIK, ANS = find("Michael Krüger", "father"), find("Anna Schwanke", "mother")
DAW, EWI, APO = find("Dawid Krüger", "brother"), find("Ewa Winter", "wife"), find("Anna Pohl", "wife")
JLE, ERY, KGE, AOT = find("Jan Lemke", "father"), find("Ewa Rychert", "mother"), find("Krystyan Germann", "husband"), find("Anna Ott (Otto)", "wife")


def link_parents(child, *par):
    for p in par:
        if p and child:
            people[child]["parents"].append(p)
            people[p]["children"].append(child)


def link_spouses(a, b):
    if a and b:
        people[a]["spouses"].append(b)
        people[b]["spouses"].append(a)


link_spouses(MIK, ANS); link_parents(KARL, MIK, ANS); link_parents(DAW, MIK, ANS)
link_spouses(DAW, EWI); link_spouses(DAW, APO); link_spouses(JLE, ERY)  # confirmations only; already in the tree
link_spouses(EVA, KGE); link_spouses(KARL, AOT)
MDY, RMA, LWR = find("Marcin Dykau", "father"), find("Rozalia Mankej", "mother"), find("Louiza Wrzuk (or Wruk)", "wife")
link_spouses(MDY, RMA); link_parents(CDI, MDY, RMA); link_spouses(MKR, LWR)
for k, pid in new_ids.items():
    n, rel = k.split("|")
    if rel.startswith("son of Karl") or rel.startswith("daughter of Karl"):
        link_parents(pid, KARL, EVA)
    elif "Dawid & Anna Pohl" in rel:
        link_parents(pid, DAW, APO)
    elif "Dawid & Ewa Winter" in rel:
        link_parents(pid, DAW, EWI)

# map scope: regional people plus their direct relatives; the relationships view uses everyone
near = set(regional)
for pid in list(regional):
    for x in people[pid]["parents"] + people[pid]["spouses"] + people[pid]["children"]:
        if any(e["year"] for e in people[x]["events"]):
            near.add(x)
keep = set(people)

# family grouping by surname family
def family(p):
    s = (p["surname"] or "").lower()
    for k, lab in [("krüger", "Krüger"), ("krueger", "Krüger"), ("kryger", "Krüger"), ("lem", "Lemke"),
                   ("harb", "Harbart"), ("krau", "Krause"), ("strel", "Strelau"), ("zand", "Zander"), ("blüm", "Blümke"),
                   ("bluem", "Blümke"), ("blum", "Blümke"), ("schwank", "Schwanke"), ("schwen", "Schwenk"),
                   ("germ", "Germann"), ("pohl", "Pohl"), ("ott", "Ott"), ("rych", "Rychert")]:
        if s.startswith(k):
            return lab
    return p["surname"] or "Other"


out_people = []
for pid in keep:
    p = people[pid]
    evs = sorted([e for e in p["events"] if e["year"]], key=lambda e: e["year"])
    q = {k: v for k, v in p.items() if k not in ("events",)}
    q["near"] = pid in near
    q["events"] = evs
    q["family"] = family(p)
    for k in ("parents", "spouses", "children"):
        q[k] = sorted(set(x for x in q[k] if x in keep))
    out_people.append(q)

# --- source records: link people to parish acts (Skanoteka) and to downloaded scans ---------------
import glob
SK = os.path.join(os.path.dirname(ROOT), "skanoteka")
CACHE = os.path.join(SK, "data", "id1196", "_cache")
SITE = "https://skanoteka.genealodzy.pl/index.php?op=pg&id=1196&sy={u}&kt={k}&plik={f}"


def catalog_files(unit, kt):
    for name in (f"id1196-sy{unit}-kt{kt}.html", f"id1196-sy{unit}.html"):
        path = os.path.join(CACHE, name)
        if os.path.exists(path):
            html = open(path, encoding="utf-8").read()
            if name.endswith(".html") and "-kt" not in name and f"sy{unit}-kt{kt}" in html and kt != 1:
                continue
            files = []
            for f in re.findall(r"[?&](?:amp;)?plik=([^\s>&\"']+)", html):
                if f not in files:
                    files.append(f)
            return files
    return []


def act_file(unit, kt, act):
    for f in catalog_files(unit, kt):
        m = re.match(r"^(\d+)(?:-(\d+))?\.jpg$", f)
        if m and int(m.group(1)) <= act <= int(m.group(2) or m.group(1)):
            return f
    return None


idx_rows = {}
for r in csv.DictReader(open(os.path.join(SK, "transcriptions", "index_all.csv"), encoding="utf-8")):
    idx_rows.setdefault((r["unit"], r["kt"], r["act_no"]), r)

by_name = {}
for q in out_people:
    by_name.setdefault(q["name"], []).append(q)


def find_person(name, by):
    cands = by_name.get(name, [])
    if len(cands) == 1:
        return cands[0]
    first = name.split()[0]
    pool = cands or [q for q in out_people if q["name"].split()[0] == first and q["name"].endswith(name.split()[-1])]
    if by:
        exact = [q for q in pool if any(e["type"] == "birth" and e["year"] == int(by) for e in q["events"])]
        near = [q for q in pool if any(e["type"] == "birth" and e["year"] and abs(e["year"] - int(by)) <= 1 for e in q["events"])]
        pool = exact or near or pool
    return pool[0] if len(pool) == 1 else None


n_link = n_scan = 0
for r in csv.DictReader(open(os.path.join(ROOT, "research", "person_records.csv"), encoding="utf-8")):
    q = find_person(r["person"], r["birth_year"])
    if not q:
        print("  ! no person for", r["person"], r["birth_year"])
        continue
    unit, kt, act = r["unit"], int(r["kt"]), int(r["act"])
    f = act_file(unit, kt, act)
    ix = idx_rows.get((unit, str(kt), str(act)))
    rec = {"year": int(r["year"]), "label": r["label"], "role": r["role"], "status": r["read"],
           "act": act, "unit": unit, "kt": kt, "catalog": (ix or {}).get("catalog", ""),
           "url": SITE.format(u=unit, k=kt, f=f) if f else None,
           "index_url": SITE.format(u=unit, k=kt, f=os.path.basename(ix["image"])) if ix else None,
           "index_entry": (f"{ix['surname_as_written']} {ix['given_as_written']}".strip() if ix else "")}
    # The scan is the original act scan, by its path in the act_scans file table on Redivis
    # (= its path under skanoteka/data/id1196), e.g. 1858/kt2_malzenstwa/acts/021.jpg
    local = glob.glob(os.path.join(SK, "data", "id1196", unit, f"kt{kt}_*", "acts", f)) if f else []
    if local:
        rec["scan"] = os.path.relpath(local[0], os.path.join(SK, "data", "id1196")).replace(os.sep, "/")
        n_scan += 1
    q.setdefault("records", []).append(rec)
    n_link += 1
for q in out_people:
    if q.get("records"):
        q["records"].sort(key=lambda x: x["year"])
print(f"records linked: {n_link}; with an in-app scan: {n_scan}")

used = {e["place"] for p in out_people for e in p["events"] if e["place"]}
ref = {"Lipno", "Toruń", "Włocławek", "Ciechocinek", "Golub-Dobrzyń", "Rypin", "Brodnica"}
out_places = {k: v for k, v in places.items() if k in used or k in ref}
os.makedirs(os.path.join(ROOT, "viz"), exist_ok=True)
json.dump({"people": out_people, "places": out_places}, open(os.path.join(ROOT, "viz", "data.json"), "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))
print(len(out_people), "people;", sum(1 for p in out_people if p["status"] == "proposed"), "proposed;", len(out_places), "places")
from collections import Counter
print(Counter(p["family"] for p in out_people).most_common(20))
print("events without a mapped place:", sum(1 for p in out_people for e in p["events"] if not e["place"]))
