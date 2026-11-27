#!/usr/bin/env python3
"""Compare bake-off transcriptions of one catalog against the reference (Opus, normal effort).

Usage: python3 compare_bakeoff.py 1881_kt1 [variant ...]
Reads transcriptions/raw/<catalog>.csv as the reference and transcriptions/bakeoff/<variant>/<catalog>.csv.
Rows are matched on act number (ties broken by closest surname). Writes
transcriptions/bakeoff/<catalog>_disagreements.csv listing every row where any variant's surname differs
from the reference, for checking against the image.
"""

import csv
import os
import sys
import unicodedata
from collections import Counter

# Data is read from and written to the local working copy of the Redivis dataset: $GENEALOGY_DATA, default
# <repo>/.data, filled by `npm --prefix atlas run data:pull` and sent back by `data:push` (see README).
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(os.environ.get("GENEALOGY_DATA") or os.path.join(REPO, ".data"), "skanoteka")


def n(s):
    s = unicodedata.normalize("NFC", (s or "").lower())
    s = s.replace("ъ", "").replace("ё", "е").replace("ѣ", "е").replace("і", "и").replace("й", "и")
    return "".join(c for c in s if c.isalpha() or c == " ").strip()


def dist(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def load(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def act_stats(rows):
    acts = [int(r["act_no"]) for r in rows if (r.get("act_no") or "").isdigit()]
    c = Counter(acts)
    mx = max(acts) if acts else 0
    return sum(1 for a in range(1, mx + 1) if a not in c), sum(1 for v in c.values() if v > 1)


def main():
    cat = sys.argv[1]
    variants = sys.argv[2:] or ["sonnet", "sonnet_low", "haiku", "opus_low"]
    ref = load(os.path.join(ROOT, "transcriptions", "raw", cat + ".csv"))
    by_act_ref = {}
    for r in ref:
        by_act_ref.setdefault(r["act_no"], []).append(r)

    results, table = {}, {}
    for v in variants:
        p = os.path.join(ROOT, "transcriptions", "bakeoff", v, cat + ".csv")
        if not os.path.exists(p):
            print(f"{v}: no output yet")
            continue
        rows = load(p)
        by_act = {}
        for r in rows:
            by_act.setdefault(r.get("act_no", ""), []).append(r)
        s = Counter()
        for r in ref:
            cands = by_act.get(r["act_no"], [])
            if not cands:
                s["act_missing"] += 1
                table.setdefault(r["act_no"] + "|" + r["row"], {})[v] = "—"
                continue
            best = min(cands, key=lambda c: dist(n(c["surname_as_written"]), n(r["surname_as_written"])))
            d = dist(n(best["surname_as_written"]), n(r["surname_as_written"]))
            s["surname_exact" if d == 0 else "surname_close" if d <= 2 else "surname_diff"] += 1
            g = dist(n(best["given_as_written"]), n(r["given_as_written"]))
            s["given_exact" if g == 0 else "given_close" if g <= 2 else "given_diff"] += 1
            if d:
                table.setdefault(r["act_no"] + "|" + r["row"], {})[v] = best["surname_as_written"]
        gaps, dups = act_stats(rows)
        s.update(rows=len(rows), gaps=gaps, dups=dups,
                 low=sum(1 for r in rows if r.get("confidence") == "low"))
        results[v] = s

    rg, rd = act_stats(ref)
    print(f"reference (opus): rows {len(ref)}, act gaps {rg}, dups {rd}, low {sum(1 for r in ref if r['confidence']=='low')}\n")
    hdr = f"{'variant':12}{'rows':>6}{'gaps':>6}{'dups':>6}{'low':>5}{'sur=':>7}{'sur~':>6}{'sur≠':>6}{'actmiss':>8}{'giv=':>7}{'giv≠':>6}"
    print(hdr)
    for v, s in results.items():
        tot = len(ref)
        print(f"{v:12}{s['rows']:>6}{s['gaps']:>6}{s['dups']:>6}{s['low']:>5}"
              f"{100*s['surname_exact']/tot:>6.0f}%{100*s['surname_close']/tot:>5.0f}%{100*s['surname_diff']/tot:>5.0f}%"
              f"{s['act_missing']:>8}{100*s['given_exact']/tot:>6.0f}%{100*s['given_diff']/tot:>5.0f}%")

    out = os.path.join(ROOT, "transcriptions", "bakeoff", cat + "_disagreements.csv")
    refidx = {r["act_no"] + "|" + r["row"]: r for r in ref}
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["act_no", "row", "image", "opus"] + list(results) + ["n_disagree"])
        for k, d in sorted(table.items(), key=lambda kv: int(kv[0].split("|")[1]) if kv[0].split("|")[1].isdigit() else 0):
            r = refidx[k]
            w.writerow([r["act_no"], r["row"], r["image"], r["surname_as_written"]] +
                       [d.get(v, "=") for v in results] + [len(d)])
    print(f"\ndisagreements -> {out}")


if __name__ == "__main__":
    main()
