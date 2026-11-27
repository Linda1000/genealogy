#!/usr/bin/env python3
"""Merge per-catalog index transcriptions and score them against a Geneteka sample.

Inputs
  transcriptions/raw/<unit>_kt<N>.csv   (columns per transcriptions/SPEC.md)
  geneteka/sample_1808-1830.csv          (type,year,act,given_names,surname,spouse_given,spouse_surname,skanoteka_unit)

Outputs
  transcriptions/index_all.csv                  all rows, merged; Cyrillic-era surnames linked to the
                                                pre-1868 family spelling (see link_cyrillic.py, norm_source)
  transcriptions/validation_1808-1830.csv       one row per Geneteka record in the sample, with the matched
                                                transcription row and match grades
  printed summary per catalog

Matching: a Geneteka record matches the transcription row in the same unit and record type with the same
act number (if several share the act number, the one with the closest surname). If no row has that act
number but a row has a near-identical surname, it is reported as an act-number disagreement.

Geneteka was indexed from the full acts, not from these index pages, so some "close" surnames are real
spelling differences between the index and the act rather than misreadings.
"""

import csv
import glob
import os
import unicodedata
from collections import defaultdict

# Data is read from and written to the local working copy of the Redivis dataset: $GENEALOGY_DATA, default
# <repo>/.data, filled by `npm --prefix atlas run data:pull` and sent back by `data:push` (see README).
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(os.environ.get("GENEALOGY_DATA") or os.path.join(REPO, ".data"), "skanoteka")
RAW = os.path.join(ROOT, "transcriptions", "raw")
SAMPLE = os.path.join(ROOT, "geneteka", "sample_1808-1830.csv")
MERGED = os.path.join(ROOT, "transcriptions", "index_all.csv")
VALID = os.path.join(ROOT, "transcriptions", "validation_1808-1830.csv")
TYPE = {"urodzenia": "births", "zgony": "deaths", "malzenstwa": "marriages", "zapowiedzi": "banns"}

COLUMNS = ["unit", "kt", "catalog", "image", "row", "surname_as_written", "given_as_written", "surname_norm",
           "given_norm", "spouse_surname_as_written", "spouse_given_as_written", "spouse_surname_norm",
           "spouse_given_norm", "act_no", "leaf_no", "alt_readings", "confidence", "notes", "norm_source"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return "".join(c for c in s if c.isalpha() or c == " ").strip()


def dist(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def best_distance(candidates, target):
    """Smallest edit distance between any candidate spelling and any variant of the target."""
    targets = [t for t in norm(target).split() if t] or [""]
    cands = [norm(c) for c in candidates if c and norm(c)]
    if not cands:
        return None
    return min(dist(c, t) for c in cands for t in targets)


def grade(d, used_alt=False):
    if d is None:
        return "blank"
    if d == 0:
        return "exact_alt" if used_alt else "exact"
    return "close" if d <= 2 else "different"


def surname_grade(row, target, spouse=False):
    p = "spouse_" if spouse else ""
    main = [row.get(f"{p}surname_as_written", ""), row.get(f"{p}surname_norm", "")]
    d_main = best_distance(main, target)
    if spouse:
        return grade(d_main), d_main
    alts = [a.strip() for a in (row.get("alt_readings") or "").split(";")]
    d_alt = best_distance(alts, target)
    if d_main is not None and (d_alt is None or d_main <= d_alt):
        return grade(d_main), d_main
    if d_alt is not None:
        return grade(d_alt, used_alt=(d_alt == 0)), d_alt
    return "blank", None


def load_raw():
    rows = []
    for path in sorted(glob.glob(os.path.join(RAW, "*.csv"))):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows.append({c: (r.get(c) or "").strip() for c in COLUMNS})
    return rows


def main():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from link_cyrillic import link
    rows = link(load_raw())
    with open(MERGED, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"merged {len(rows)} rows from {len(glob.glob(os.path.join(RAW, '*.csv')))} catalogs -> {MERGED}")

    by_cat = defaultdict(list)
    for r in rows:
        by_cat[(TYPE.get(r["catalog"], r["catalog"]), r["unit"])].append(r)

    sample = list(csv.DictReader(open(SAMPLE, encoding="utf-8")))
    out, summary = [], defaultdict(lambda: defaultdict(int))
    matched_rows = defaultdict(set)
    for g in sample:
        key = (g["type"], g["skanoteka_unit"])
        cat_rows = by_cat.get(key, [])
        sdist = lambda r: surname_grade(r, g["surname"])[1] if surname_grade(r, g["surname"])[1] is not None else 99
        same_act = [r for r in cat_rows if r["act_no"] == g["act"]]
        status, row = "matched", None
        best = min(same_act, key=sdist) if same_act else None
        if best is None or sdist(best) > 2:
            # Geneteka's link to a Skanoteka unit is sometimes off by a book: look in neighbouring units
            # of the same record type for the same act number with a near-identical surname.
            gy = int(g["year"])
            other = [r for (t, u), rs in by_cat.items() if t == g["type"] and u != g["skanoteka_unit"]
                     and gy - 2 <= int(u[:4]) <= gy + 1 for r in rs
                     if r["act_no"] == g["act"] and sdist(r) <= 2]
            if other:
                status, best = "matched_other_unit", min(other, key=sdist)
        if best is not None and status == "matched" and sdist(best) >= 4:
            # Same act number but a different surname. If the given name also differs, this is almost
            # certainly a different person (Geneteka linked the record to the wrong book), not a misreading.
            gg = norm(g["given_names"]).split()[:1]
            tg = [w for w in (norm(best["given_norm"]) + " " + norm(best["given_as_written"])).split()]
            if gg and tg and not any(dist(gg[0], t) <= 2 for t in tg):
                status, best = "unresolved_wrong_book", None
        if best is not None:
            row = best
        elif status == "unresolved_wrong_book":
            row = None
        else:
            near = [r for r in cat_rows if sdist(r) <= 1]
            if near:
                status, row = "act_number_differs", near[0]
            else:
                status = "missing_from_transcription" if cat_rows else "catalog_not_transcribed"
        s_grade = surname_grade(row, g["surname"])[0] if row else ""
        b_grade = surname_grade(row, g["spouse_surname"], spouse=True)[0] if row and g["type"] == "marriages" else ""
        if row:
            matched_rows[key].add(id(row))
        out.append({
            "type": g["type"], "unit": g["skanoteka_unit"], "gt_year": g["year"], "gt_act": g["act"],
            "gt_surname": g["surname"], "gt_given": g["given_names"],
            "gt_spouse_surname": g["spouse_surname"], "gt_spouse_given": g["spouse_given"],
            "status": status,
            "tx_act": row["act_no"] if row else "", "tx_row": row["row"] if row else "",
            "tx_surname": row["surname_as_written"] if row else "", "tx_given": row["given_as_written"] if row else "",
            "tx_spouse_surname": row["spouse_surname_as_written"] if row else "",
            "tx_alt_readings": row["alt_readings"] if row else "", "tx_confidence": row["confidence"] if row else "",
            "surname_match": s_grade, "spouse_surname_match": b_grade,
            "image": row["image"] if row else "",
        })
        s = summary[key]
        s["geneteka"] += 1
        s[status] += 1
        if s_grade:
            s["surname_" + s_grade] += 1
        if b_grade:
            s["bride_" + b_grade] += 1

    with open(VALID, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    print(f"\nvalidation -> {VALID}\n")
    hdr = f"{'catalog':18}{'GT':>5}{'TX':>5}{'match':>7}{'actΔ':>6}{'miss':>6}{'unres':>6}{'exact':>7}{'alt':>5}{'close':>7}{'diff':>6}  bride exact/close/diff"
    print(hdr)
    tot = defaultdict(int)
    for key in sorted(summary, key=lambda k: (k[1], k[0])):
        s = summary[key]
        tx = len(by_cat.get(key, []))
        print(f"{key[0] + ' ' + key[1]:18}{s['geneteka']:>5}{tx:>5}{s['matched'] + s['matched_other_unit']:>7}{s['act_number_differs']:>6}"
              f"{s['missing_from_transcription'] + s['catalog_not_transcribed']:>6}{s['unresolved_wrong_book']:>6}{s['surname_exact']:>7}"
              f"{s['surname_exact_alt']:>5}{s['surname_close']:>7}{s['surname_different']:>6}"
              + (f"  {s['bride_exact']}/{s['bride_close']}/{s['bride_different']}" if key[0] == "marriages" else ""))
        for k, v in s.items():
            tot[k] += v
        tot["tx"] += tx
    print(f"{'TOTAL':18}{tot['geneteka']:>5}{tot['tx']:>5}{tot['matched'] + tot['matched_other_unit']:>7}{tot['act_number_differs']:>6}"
          f"{tot['missing_from_transcription'] + tot['catalog_not_transcribed']:>6}{tot['unresolved_wrong_book']:>6}{tot['surname_exact']:>7}"
          f"{tot['surname_exact_alt']:>5}{tot['surname_close']:>7}{tot['surname_different']:>6}"
          f"  {tot['bride_exact']}/{tot['bride_close']}/{tot['bride_different']}")
    print(f"\n{tot['matched_other_unit']} records matched in a different unit than Geneteka links to")


if __name__ == "__main__":
    main()
