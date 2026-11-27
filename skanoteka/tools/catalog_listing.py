#!/usr/bin/env python3
"""Turn the cached Skanoteka listing pages (data/id1196/_cache/*.html) into one table: every file Skanoteka lists
for every unit and catalog of the Lipno ev.-augsb. collection (id 1196), index pages and act scans alike.

This is what download_indexes.py and fetch_act.py read the cache for, so the table can replace the cache.

Usage: python3 -I catalog_listing.py <cache_dir> <out.csv>
Columns: unit, unit_desc, unit_file_count, kt, catalog, seq, file, is_index, viewer_url
"""

import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import download_indexes as d  # noqa: E402

COLL = "1196"


def main(cache, out):
    read = lambda key: open(os.path.join(cache, key + ".html"), encoding="utf-8", errors="replace").read()
    units = d.parse_units(read(f"id{COLL}"), COLL)
    rows = []
    for unit, desc, count in units:
        pages = {}  # kt -> page text
        first = f"id{COLL}-sy{unit}"
        if os.path.exists(os.path.join(cache, first + ".html")):
            cats, current, _ = d.parse_catalog(read(first), COLL, unit)
            if current:
                pages[current] = read(first)
        else:
            cats = {}
        for name in sorted(os.listdir(cache)):
            m = re.fullmatch(rf"id{COLL}-sy{re.escape(unit)}-kt(\d+)\.html", name)
            if m:
                page = read(name[:-5])
                more, _, _ = d.parse_catalog(page, COLL, unit)
                cats.update({k: v for k, v in more.items() if k not in cats})
                pages[m.group(1)] = page
        for kt in sorted(pages, key=int):
            _, _, files = d.parse_catalog(pages[kt], COLL, unit)
            for seq, f in enumerate(files, 1):
                rows.append({
                    "unit": unit, "unit_desc": desc, "unit_file_count": count, "kt": kt,
                    "catalog": cats.get(kt, ""), "seq": seq, "file": f,
                    "is_index": "true" if f.startswith("Sk") else "false",
                    "viewer_url": f"{d.SITE}/index.php?op=pg&id={COLL}&sy={unit}&kt={kt}&plik={f}",
                })
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(units)} units, {len({(r['unit'], r['kt']) for r in rows})} catalogs, {len(rows)} files -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
