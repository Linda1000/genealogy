#!/usr/bin/env python3
"""Fetch individual act scans (not index pages) from a Skanoteka catalog.

Usage:
  python3 fetch_act.py <unit> <kt> <file> [<file> ...]      e.g.  1858 2 021.jpg
  python3 fetch_act.py <unit> <kt> --list                      list the catalog's files

Files are saved to data/id1196/<unit>/kt<N>_<catalog>/acts/<file>. Already-downloaded files are skipped.
Uses the cached catalog page from the index download, so only the viewer page and the images are requested.
"""

import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import download_indexes as d  # noqa: E402

# Data is read from and written to the local working copy of the Redivis dataset: $GENEALOGY_DATA, default
# <repo>/.data, filled by `npm --prefix atlas run data:pull` and sent back by `data:push` (see README).
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(os.environ.get("GENEALOGY_DATA") or os.path.join(REPO, ".data"), "skanoteka")
DATA = os.path.join(ROOT, "data", "id1196")
d._delays[urllib.parse.urlparse(d.SITE).netloc] = 5


def catalog_files(unit, kt):
    cache = os.path.join(DATA, "_cache")
    page = d.fetch_cached(f"{d.SITE}/id1196-sy{unit}-kt{kt}", cache, f"id1196-sy{unit}-kt{kt}")
    files = []
    for f in re.findall(r"[?&](?:amp;)?plik=([^\s>&\"']+)", page):
        if f not in files:
            files.append(f)
    return files


def catalog_dir(unit, kt):
    for name in os.listdir(os.path.join(DATA, unit)):
        if name.startswith(f"kt{kt}_"):
            return os.path.join(DATA, unit, name)
    path = os.path.join(DATA, unit, f"kt{kt}_catalog")
    os.makedirs(path, exist_ok=True)
    return path


def main():
    unit, kt = sys.argv[1], sys.argv[2]
    files = sys.argv[3:]
    if files == ["--list"]:
        print(" ".join(sorted(catalog_files(unit, kt))))
        return
    out = os.path.join(catalog_dir(unit, kt), "acts")
    os.makedirs(out, exist_ok=True)
    todo = [f for f in files if not os.path.exists(os.path.join(out, f))]
    if not todo:
        print("all present"); return
    viewer = d.fetch(f"{d.SITE}/index.php?op=pg&id=1196&sy={urllib.parse.quote(unit)}&kt={kt}&plik={urllib.parse.quote(todo[0])}")
    base = d.image_base_from_viewer(viewer)
    if not base:
        sys.exit("could not find image URL")
    d._delays[urllib.parse.urlparse(base).netloc] = 2
    for f in todo:
        data, ctype = d.fetch(base + urllib.parse.quote(f), binary=True)
        if not data.startswith(b"\xff\xd8"):
            print(f"{f}: not a JPEG ({ctype})"); continue
        with open(os.path.join(out, f), "wb") as fh:
            fh.write(data)
        print(f"saved {os.path.relpath(os.path.join(out, f), ROOT)} ({len(data)//1024} KB)")


if __name__ == "__main__":
    main()
