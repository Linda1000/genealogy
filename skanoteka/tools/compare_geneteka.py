#!/usr/bin/env python3
"""Compare an index transcription CSV against Geneteka records, matched on (unit, act number).

Geneteka indexes the full acts, not the index pages, so a spelling difference can be a
genuine difference between the index and the act (Kolma vs Kolm) rather than a misreading.

Usage:
  python3 compare_geneteka.py --transcription ../transcriptions/index_1810.csv \
      --geneteka births:../geneteka/lipno_births_1810-1811.csv \
      --geneteka deaths:../geneteka/lipno_deaths_1810-1811.csv \
      --out ../transcriptions/index_1810_vs_geneteka.csv
"""

import argparse
import csv
import unicodedata

CATALOG_TO_TYPE = {"urodzenia": "births", "zgony": "deaths", "malzenstwa": "marriages"}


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


def grade(mine, theirs):
    a, b = norm(mine), norm(theirs)
    if not a and not b:
        return "both_blank"
    if not a:
        return "blank_in_index"
    if a == b:
        return "exact"
    # Geneteka sometimes lists spelling variants ("Johne Jahne"): accept a match to any of them
    best = min(dist(a, v) for v in b.split()) if b else len(a)
    if best == 0:
        return "exact"
    return "close" if best <= 2 else "different"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--transcription", required=True)
    ap.add_argument("--geneteka", action="append", required=True, help="type:path, e.g. births:file.csv")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    gt = {}
    for spec in args.geneteka:
        typ, path = spec.split(":", 1)
        for r in csv.DictReader(open(path, encoding="utf-8")):
            gt[(typ, r["skanoteka_unit"], r["act"])] = r

    out_rows, stats = [], {}
    for t in csv.DictReader(open(args.transcription, encoding="utf-8")):
        typ = CATALOG_TO_TYPE.get(t["catalog"], t["catalog"])
        g = gt.get((typ, t["unit"], t["act_no"]))
        row = {
            "unit": t["unit"], "catalog": t["catalog"], "row": t["row"], "act_no": t["act_no"],
            "my_surname": t["surname"], "my_given": t["given_names"], "my_confidence": t["confidence"],
            "my_notes": t["notes"],
            "gt_year": g["year"] if g else "", "gt_surname": g["surname"] if g else "",
            "gt_given": g["given_names"] if g else "",
            "surname_match": grade(t["surname"], g["surname"]) if g else "no_geneteka_record",
            "given_match": grade(t["given_names"], g["given_names"]) if g else "",
        }
        out_rows.append(row)
        stats[row["surname_match"]] = stats.get(row["surname_match"], 0) + 1

    # Geneteka records for these units that the transcription has no row for
    seen = {(CATALOG_TO_TYPE.get(r["catalog"], r["catalog"]), r["unit"], r["act_no"]) for r in out_rows}
    units = {(CATALOG_TO_TYPE.get(r["catalog"], r["catalog"]), r["unit"]) for r in out_rows}
    missing = [k for k in gt if (k[0], k[1]) in units and k not in seen]

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    print(f"{len(out_rows)} rows compared -> {args.out}")
    print("surname:", stats)
    print("given names:", {k: sum(1 for r in out_rows if r["given_match"] == k) for k in
                           sorted({r["given_match"] for r in out_rows})})
    print("in Geneteka but not in transcription:", missing or "none")


if __name__ == "__main__":
    main()
