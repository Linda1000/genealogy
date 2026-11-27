#!/usr/bin/env python3
"""Download the index scans (SkU / SkM / SkZ ...) for a Skanoteka collection.

Skanoteka (skanoteka.genealodzy.pl) layout:
  /id{ID}                      collection page: list of units (sygnatury)
  /id{ID}-sy{UNIT}-kt{N}       unit + catalog page; lists every file in that catalog. kt numbers
                               are per unit (usually 1 births, 2 marriages, 3 deaths, but e.g.
                               1809b has kt1 marriages, kt2 banns), so we use the catalog names.
                               /id{ID}-sy{UNIT} serves the unit's current catalog (class=wo).
  /index.php?op=pg&...&plik=F  viewer page: embeds the real image URL on metbox3, with an
                               opaque `dir` token that is the same for every file in a catalog
  metbox3.../metryka_get.php?dir=..&znak=..&plik=F   the JPEG itself

So per catalog we need: 1 listing page + 1 viewer page (to get the token), then the images.

Politeness: skanoteka's robots.txt sets Crawl-delay: 60, which this script honours by
default for every request to that host. The image host (metbox3) sets no rules; we still
space those requests out (--image-delay). Image downloads happen while waiting out the
skanoteka delay, so they add little time.

Resumable: listing pages are cached under <out>/_cache, existing images are skipped, and a
catalog whose index files are all present needs no requests at all.

Usage:
  python3 download_indexes.py --out ../data                       # everything
  python3 download_indexes.py --out ../data --units 1870,1809a    # a few units
  python3 download_indexes.py --out ../data --dry-run             # list only, no images
"""

import argparse
import csv
import html
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SITE = "https://skanoteka.genealodzy.pl"
USER_AGENT = "Mozilla/5.0 (personal genealogy research; polite crawler honouring robots.txt)"
INDEX_FILE_RE = re.compile(r"^sk[a-z]*([-_]?\d+[a-z]?)?\.jpe?g$", re.I)  # SkU-01.jpg, SkM.jpg, ...
ASCII = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def _ssl_context():
    # python.org builds of Python on macOS ship without CA certs; fall back to the system bundle.
    ctx = ssl.create_default_context()
    if not ctx.get_ca_certs() and os.path.exists("/etc/ssl/cert.pem"):
        ctx = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
    return ctx


SSL_CTX = _ssl_context()
_last_request = {}  # host -> monotonic time of last request
_delays = {}        # host -> seconds between requests


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def fetch(url, binary=False, retries=4):
    host = urllib.parse.urlparse(url).netloc
    for attempt in range(retries):
        wait = _delays.get(host, 0) - (time.monotonic() - _last_request.get(host, -1e9))
        if wait > 0:
            time.sleep(wait)
        _last_request[host] = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120, context=SSL_CTX) as r:
                data = r.read()
                ctype = r.headers.get("Content-Type", "")
            if binary:
                return data, ctype
            return data.decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            backoff = 30 * (2 ** attempt)
            log(f"  ! {e} fetching {url} (attempt {attempt + 1}/{retries}); retrying in {backoff}s")
            time.sleep(backoff)
    raise RuntimeError(f"giving up on {url}")


def fetch_cached(url, cache_dir, key):
    path = os.path.join(cache_dir, re.sub(r"[^A-Za-z0-9_.-]", "_", key) + ".html")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    text = fetch(url)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return text


def parse_units(page, coll):
    """Return [(unit, description, file_count)] from the collection page."""
    rows = re.findall(
        rf"<a href=id{coll}-sy([^>\s]+)>[^<]*</a>\s*</td>\s*<td[^>]*>([^<]*)</td>.*?"
        r"<td[^>]*align=\"right\">\s*(\d+)",
        page, flags=re.S)
    return [(u, html.unescape(d).strip(), int(n)) for u, d, n in rows]


def parse_catalog(page, coll, unit):
    """Return ({kt: catalog name}, current kt or None, [file names]) for a unit/catalog page."""
    cats, current = {}, None
    for cls, kt, name in re.findall(
            rf"<a class=(wo|won) href=id{coll}-sy{re.escape(unit)}-kt(\d+)>\s*([^<]+?)\s*</a>", page):
        if kt not in cats:
            cats[kt] = html.unescape(name)
            if cls == "wo":
                current = kt
    files = re.findall(r"[?&](?:amp;)?plik=([^\s>&\"']+)", page)
    seen, ordered = set(), []
    for f in files:
        f = html.unescape(f)
        if f not in seen:
            seen.add(f)
            ordered.append(f)
    return cats, current, ordered


def image_base_from_viewer(page):
    m = re.search(r"imageObj\.src\s*=\s*'([^']+metryka_get\.php\?[^']+)'", page)
    if not m:
        return None
    url = html.unescape(m.group(1))
    # strip the trailing plik=... so we can append any file name from this catalog
    return re.sub(r"plik=[^&]*$", "plik=", url)


def safe_name(s):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--collection", default="1196", help="Skanoteka collection id (default 1196, Lipno Ev.-Augsburg)")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--units", help="comma-separated unit ids to restrict to (e.g. 1870,1809a)")
    ap.add_argument("--delay", type=float, default=60, help="seconds between skanoteka requests (robots.txt says 60)")
    ap.add_argument("--image-delay", type=float, default=5, help="seconds between image requests")
    ap.add_argument("--max-images", type=int, help="stop after downloading this many images (for testing)")
    ap.add_argument("--dry-run", action="store_true", help="list index files without downloading images")
    args = ap.parse_args()

    coll = args.collection
    _delays[urllib.parse.urlparse(SITE).netloc] = args.delay
    out = os.path.abspath(os.path.join(args.out, f"id{coll}"))
    cache = os.path.join(out, "_cache")
    os.makedirs(cache, exist_ok=True)

    units = parse_units(fetch_cached(f"{SITE}/id{coll}", cache, f"id{coll}"), coll)
    if not units:
        sys.exit("could not parse any units from the collection page")
    if args.units:
        wanted = set(args.units.split(","))
        units = [u for u in units if u[0] in wanted]
    log(f"collection {coll}: {len(units)} units to process")

    manifest_path = os.path.join(out, "manifest.csv")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                manifest[(row["unit"], row["kt"], row["file"])] = row
    fields = ["unit", "unit_desc", "kt", "catalog", "file", "local_path", "bytes", "viewer_url", "image_url"]

    def save_manifest():
        tmp = manifest_path + ".tmp"
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for k in sorted(manifest):
                w.writerow(manifest[k])
        os.replace(tmp, manifest_path)

    totals = {"files": 0, "downloaded": 0, "skipped": 0, "failed": 0}
    for unit, desc, _count in units:
        first = fetch_cached(f"{SITE}/id{coll}-sy{unit}", cache, f"id{coll}-sy{unit}")
        cats, current, first_files = parse_catalog(first, coll, unit)
        if not cats:  # no catalog table: treat the unit page as its only catalog
            cats, current = {"1": ""}, "1"
        for kt in sorted(cats, key=int):
            catalog = cats[kt]
            if kt == current:
                files = first_files
            else:
                page = fetch_cached(f"{SITE}/id{coll}-sy{unit}-kt{kt}", cache, f"id{coll}-sy{unit}-kt{kt}")
                files = parse_catalog(page, coll, unit)[2]
            idx = [f for f in files if INDEX_FILE_RE.match(f)]
            label = f"{unit} kt{kt} ({catalog or '?'}, {desc})"
            if not idx:
                log(f"{label}: no index files among {len(files)} files")
                continue
            log(f"{label}: {len(idx)} index files: {' '.join(idx)}")
            totals["files"] += len(idx)
            if args.dry_run:
                continue

            slug = safe_name(catalog.translate(ASCII).lower()) or "catalog"
            cat_dir = os.path.join(out, safe_name(unit), f"kt{kt}_{slug}")
            os.makedirs(cat_dir, exist_ok=True)
            todo = [f for f in idx if not os.path.exists(os.path.join(cat_dir, safe_name(f)))]
            totals["skipped"] += len(idx) - len(todo)
            if not todo:
                continue

            viewer_url = (f"{SITE}/index.php?op=pg&id={coll}&sy={urllib.parse.quote(unit)}"
                          f"&kt={kt}&plik={urllib.parse.quote(todo[0])}")
            base = image_base_from_viewer(fetch(viewer_url))
            if not base:
                log(f"  ! could not find image URL on viewer page {viewer_url}")
                totals["failed"] += len(todo)
                continue
            _delays[urllib.parse.urlparse(base).netloc] = args.image_delay

            for fname in todo:
                img_url = base + urllib.parse.quote(fname)
                try:
                    data, ctype = fetch(img_url, binary=True)
                except RuntimeError as e:
                    log(f"  ! {e}")
                    totals["failed"] += 1
                    continue
                if not data.startswith(b"\xff\xd8"):
                    log(f"  ! {fname}: not a JPEG (Content-Type {ctype!r}, {len(data)} bytes); skipped")
                    totals["failed"] += 1
                    continue
                local = os.path.join(cat_dir, safe_name(fname))
                with open(local + ".part", "wb") as f:
                    f.write(data)
                os.replace(local + ".part", local)
                manifest[(unit, kt, fname)] = {
                    "unit": unit, "unit_desc": desc, "kt": kt, "catalog": catalog, "file": fname,
                    "local_path": os.path.relpath(local, out), "bytes": len(data),
                    "viewer_url": (f"{SITE}/index.php?op=pg&id={coll}&sy={unit}&kt={kt}&plik={fname}"),
                    "image_url": img_url,
                }
                totals["downloaded"] += 1
                log(f"  saved {os.path.relpath(local, out)} ({len(data) // 1024} KB)")
                if args.max_images and totals["downloaded"] >= args.max_images:
                    save_manifest()
                    log(f"stopping: reached --max-images {args.max_images}. {totals}")
                    return
            save_manifest()

    log(f"done: {totals}")


if __name__ == "__main__":
    main()
