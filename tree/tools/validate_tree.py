#!/usr/bin/env python3
"""Sanity checks on a GEDCOM tree, plus a cross-check of Lipno-parish events against the index transcription.

Usage: python3 validate_tree.py tree.ged ../skanoteka/transcriptions/index_all.csv out.md
"""

import csv
import html
import re
import sys
import unicodedata
from collections import defaultdict

sys.path.insert(0, __import__("os").path.dirname(__file__))
import ged  # noqa: E402

MONTHS = {m: i for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), 1)}


def ymd(date):
    """(year, month or None, qualifier) from a GEDCOM date."""
    d = (date or "").upper()
    y = ged.year(d)
    if y is None:
        return None
    m = next((MONTHS[t] for t in d.split() if t in MONTHS), None)
    q = "approx" if re.search(r"\b(ABT|EST|CAL|BEF|AFT|BET|FROM|TO)\b", d) else "exact"
    return y, m, q


def fy(date):
    r = ymd(date)
    return None if not r else r[0] + ((r[1] or 6) - 0.5) / 12


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z ]", "", s)
    for a, b in [("sch", "s"), ("sz", "s"), ("cz", "c"), ("tz", "c"), ("w", "v"), ("y", "i"), ("j", "i"),
                 ("ue", "u"), ("ie", "i"), ("ck", "k"), ("ph", "f")]:
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s).strip()


def dist(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


GIVEN_EQ = {"karl": "karol", "carl": "karol", "eva": "ewa", "ludwig": "ludwik", "friedrich": "fryderyk",
            "wilhelm": "wilhelm", "johann": "jan", "michael": "michal", "anna": "anna", "christian": "krystian",
            "gottlieb": "gotlib", "heinrich": "henryk", "ferdinand": "ferdynand", "auguste": "augusta",
            "caroline": "karolina", "karoline": "karolina", "louise": "luiza", "julius": "juliusz",
            "david": "dawid", "daniel": "daniel", "jakob": "jakub", "emilie": "emilia", "matilde": "matylda"}


def gkey(g):
    g = norm(g).split()
    return [GIVEN_EQ.get(x, x) for x in g]


def main():
    path, index_path, out = sys.argv[1:4]
    I, F, N, S = ged.parse(path)
    issues = defaultdict(list)

    def nm(pid):
        p = I[pid]
        return f"{p['name']} ({p['birth'].get('date', '?') or '?'}–{p['death'].get('date', '') or ''})"

    for pid, p in I.items():
        b, d = fy(p["birth"].get("date")), fy(p["death"].get("date"))
        if b and d and d < b:
            issues["Death before birth"].append(nm(pid))
        if b and d and d - b > 105:
            issues["Lived over 105 years"].append(nm(pid))
        if not p["famc"] and not p["fams"]:
            issues["Person not linked to any family"].append(nm(pid))
        if not p["events"]:
            issues["Person with no events at all"].append(nm(pid))
        for ev in p["events"]:
            if ev["date"] and ymd(ev["date"]) is None:
                issues["Unreadable date"].append(f"{nm(pid)}: {ev['tag']} '{ev['date']}'")
        if p["birth"].get("date") and p["death"].get("date"):
            for ev in p["events"]:
                if ev["tag"] in ("RESI", "OCCU", "MARR", "EVEN") and fy(ev["date"]) and d and fy(ev["date"]) > d + 1:
                    issues["Event dated after death"].append(f"{nm(pid)}: {ev['tag']} {ev['type'][:30]} {ev['date']}")

    for fid, f in F.items():
        h, w = f["husb"], f["wife"]
        if h and I.get(h, {}).get("sex") == "F":
            issues["Husband recorded as female"].append(nm(h))
        if w and I.get(w, {}).get("sex") == "M":
            issues["Wife recorded as male"].append(nm(w))
        m = fy(f["marr"].get("date")) if f["marr"] else None
        for sp in (h, w):
            if sp and m:
                b = fy(I[sp]["birth"].get("date"))
                if b and m - b < 15:
                    issues["Married before age 15"].append(f"{nm(sp)} married {f['marr'].get('date')}")
                dd = fy(I[sp]["death"].get("date"))
                if dd and m > dd + 0.1:
                    issues["Married after own death"].append(f"{nm(sp)} married {f['marr'].get('date')}")
        kids = sorted([c for c in f["chil"] if fy(I[c]["birth"].get("date"))], key=lambda c: fy(I[c]["birth"]["date"]))
        for c in f["chil"]:
            cb = fy(I[c]["birth"].get("date"))
            if not cb:
                continue
            for role, sp, lo, hi in (("father", h, 15, 75), ("mother", w, 13, 52)):
                if not sp:
                    continue
                pb = fy(I[sp]["birth"].get("date"))
                if pb and not (lo <= cb - pb <= hi):
                    issues[f"Unusual {role} age at a child's birth"].append(
                        f"{nm(sp)} was {cb - pb:.0f} at birth of {nm(c)}")
                pd = fy(I[sp]["death"].get("date"))
                if pd and cb > pd + (0.85 if role == "father" else 0.05):
                    issues[f"Child born after {role}'s death"].append(f"{nm(c)}; {role} {nm(sp)}")
            if m and cb < m - 0.75:
                issues["Child born well before parents' marriage (check, may be fine)"].append(
                    f"{nm(c)}; marriage {f['marr'].get('date')}")
        for a, b in zip(kids, kids[1:]):
            gap = fy(I[b]["birth"]["date"]) - fy(I[a]["birth"]["date"])
            if 0.05 < gap < 0.75 and ymd(I[a]["birth"]["date"])[1] and ymd(I[b]["birth"]["date"])[1]:
                issues["Siblings born less than 9 months apart"].append(f"{nm(a)} / {nm(b)}")

    # likely duplicates
    seen = defaultdict(list)
    for pid, p in I.items():
        seen[(norm(p["surname"])[:5], (gkey(p["given"]) or [""])[0])].append(pid)
    for k, ids in seen.items():
        if len(ids) < 2:
            continue
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                ya, yb = ged.year(I[a]["birth"].get("date", "")), ged.year(I[b]["birth"].get("date", ""))
                if ya and yb and abs(ya - yb) <= 2:
                    issues["Possible duplicate people"].append(f"{nm(a)} / {nm(b)}")

    # notes not attached to anyone
    used = set()
    for p in I.values():
        used.update(p["note_refs"])
        for ev in p["events"]:
            used.update(ev["notes"])
    for f in F.values():
        used.update(f["note_refs"])
        for ev in f["events"]:
            used.update(ev["notes"])
    for nid, t in N.items():
        if nid not in used and not t.startswith("Records not imported"):
            first = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(t))))[:140]
            issues["Notes not attached to any person or family"].append(f"{nid}: {first}")

    # cross-check against the Lipno index
    idx = list(csv.DictReader(open(index_path, encoding="utf-8")))
    by_type_year = defaultdict(list)
    for r in idx:
        by_type_year[(r["catalog"], int(r["unit"][:4]))].append(r)
    tmap = {"BIRT": "urodzenia", "DEAT": "zgony", "MARR": "malzenstwa"}
    lipno_places = re.compile(r"Lipno|Ryszewek|Tomaszewo|Buchowo|Mazowsze|Barany|Ostrowite|Morgowo|Liciszew|Jasien|Rybitwy|Biale Blota|Ossowka|Kłokock|Złotopole", re.I)
    xref = []
    for pid, p in I.items():
        evs = [(e, p) for e in p["events"] if e["tag"] in ("BIRT", "DEAT")]
        for fid in p["fams"]:
            f = F[fid]
            if f["marr"] and pid == f["husb"]:
                evs.append((f["marr"], p))
        for ev, person in evs:
            y = ged.year(ev["date"])
            if not y or not (1808 <= y <= 1891) or not lipno_places.search(ev["place"] or ""):
                continue
            cat = tmap[ev["tag"]]
            cands = []
            for yy in (y - 1, y, y + 1):
                for r in by_type_year.get((cat, yy), []):
                    sur = r["surname_norm"] or r["surname_as_written"]
                    d = dist(norm(sur)[:7], norm(person["surname"])[:7])
                    gi = gkey(r["given_norm"] or r["given_as_written"])
                    gp = gkey(person["given"])
                    if d <= 2 and (not gi or not gp or gi[0] == gp[0] or dist(gi[0], gp[0]) <= 1):
                        cands.append((d, abs(yy - y), r))
            cands.sort(key=lambda x: (x[0], x[1]))
            if cands:
                r = cands[0][2]
                xref.append((person["name"], ev["tag"], ev["date"], ev["place"], f"{r['unit']} {cat} act {r['act_no']}: "
                             f"{r['surname_norm']} {r['given_norm']}" + (f" + {r['spouse_given_norm']} {r['spouse_surname_norm']}" if r['spouse_surname_norm'] else ""),
                             len(cands)))
            else:
                xref.append((person["name"], ev["tag"], ev["date"], ev["place"], "NOT FOUND in index", 0))

    with open(out, "w", encoding="utf-8") as fh:
        fh.write(f"# Tree validation: {path.split('/')[-1]}\n\n{len(I)} people, {len(F)} families.\n\n")
        for k in sorted(issues, key=lambda k: -len(issues[k])):
            fh.write(f"## {k} ({len(issues[k])})\n\n")
            for x in sorted(set(issues[k])):
                fh.write(f"- {x}\n")
            fh.write("\n")
        fh.write("## Lipno-parish events checked against the index (1808–1891)\n\n| Person | Event | Date | Place | Best index match | Candidates |\n|---|---|---|---|---|---|\n")
        for row in sorted(xref, key=lambda x: (ged.year(x[2]) or 0)):
            fh.write("| " + " | ".join(str(c) for c in row) + " |\n")
    for k in sorted(issues, key=lambda k: -len(issues[k])):
        print(f"{len(issues[k]):4}  {k}")
    print(f"{len(xref):4}  Lipno events cross-checked; not found: {sum(1 for x in xref if x[5] == 0)}")


if __name__ == "__main__":
    main()
