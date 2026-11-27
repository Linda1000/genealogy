#!/usr/bin/env python3
"""Internal consistency checks for index transcriptions (no outside reference needed).

For each catalog in transcriptions/raw/:
  rows        number of index entries
  max_act     highest act number
  gaps        act numbers between 1 and max_act that never appear
  dups        act numbers that appear more than once
  low         rows marked low confidence
  known%      share of surnames (surname_norm) that also occur in an earlier year's index;
              in the Cyrillic years this is a check on the transliteration into Polish spelling

Usage:  python3 check_consistency.py [--from 1831] [--to 1922] [--csv out.csv]
"""

import argparse
import csv
import glob
import os
import unicodedata
from collections import Counter, defaultdict

# Data is read from and written to the local working copy of the Redivis dataset: $GENEALOGY_DATA, default
# <repo>/.data, filled by `npm --prefix atlas run data:pull` and sent back by `data:push` (see README).
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(os.environ.get("GENEALOGY_DATA") or os.path.join(REPO, ".data"), "skanoteka")
RAW = os.path.join(ROOT, "transcriptions", "raw")


def key(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = "".join(c for c in s if c.isalpha())
    for suf in ("owa", "ow", "ich"):  # wife / née forms
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="y0", type=int, default=1808)
    ap.add_argument("--to", dest="y1", type=int, default=1922)
    ap.add_argument("--csv")
    args = ap.parse_args()

    cats = {}
    for path in sorted(glob.glob(os.path.join(RAW, "*.csv"))):
        name = os.path.basename(path)[:-4]
        rows = list(csv.DictReader(open(path, encoding="utf-8")))
        cats[name] = rows

    def year(name):
        return int(name[:4])

    seen = set()  # surnames known from earlier years
    by_year = defaultdict(list)
    for name in cats:
        by_year[year(name)].append(name)

    out = []
    for y in sorted(by_year):
        year_names = set()
        for name in sorted(by_year[y]):
            rows = cats[name]
            acts = [int(r["act_no"]) for r in rows if (r.get("act_no") or "").isdigit()]
            c = Counter(acts)
            mx = max(acts) if acts else 0
            gaps = [a for a in range(1, mx + 1) if a not in c]
            dups = sorted(a for a, n in c.items() if n > 1)
            surnames = [key(r.get("surname_norm")) for r in rows if key(r.get("surname_norm"))]
            surnames += [key(r.get("spouse_surname_norm")) for r in rows if key(r.get("spouse_surname_norm"))]
            known = sum(1 for s in surnames if s in seen)
            year_names.update(surnames)
            rec = {
                "catalog": name, "catalog_name": rows[0]["catalog"] if rows else "", "rows": len(rows),
                "max_act": mx, "gaps": len(gaps), "dups": len(dups),
                "gap_list": " ".join(map(str, gaps[:15])) + (" …" if len(gaps) > 15 else ""),
                "dup_list": " ".join(map(str, dups[:15])),
                "low": sum(1 for r in rows if r.get("confidence") == "low"),
                "known_pct": round(100 * known / len(surnames)) if surnames and seen else "",
                "cyrillic": any(any("Ѐ" <= ch <= "ӿ" for ch in (r.get("surname_as_written") or "")) for r in rows),
            }
            if args.y0 <= y <= args.y1:
                out.append(rec)
        seen |= year_names

    print(f"{'catalog':12}{'type':12}{'rows':>6}{'maxact':>7}{'gaps':>6}{'dups':>6}{'low':>6}{'known%':>8}  script  gap/dup acts")
    for r in out:
        flag = "cyr" if r["cyrillic"] else "lat"
        detail = (f"gaps: {r['gap_list']}" if r["gaps"] else "") + (f"  dups: {r['dup_list']}" if r["dups"] else "")
        print(f"{r['catalog']:12}{r['catalog_name']:12}{r['rows']:>6}{r['max_act']:>7}{r['gaps']:>6}{r['dups']:>6}"
              f"{r['low']:>6}{str(r['known_pct']):>8}  {flag:6}  {detail}")
    tot = lambda k: sum(r[k] for r in out)
    print(f"\n{len(out)} catalogs, {tot('rows')} rows, {tot('gaps')} act gaps, {tot('dups')} duplicate acts, {tot('low')} low-confidence rows")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
            w.writeheader()
            w.writerows(out)


if __name__ == "__main__":
    main()
