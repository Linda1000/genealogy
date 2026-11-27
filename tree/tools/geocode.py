#!/usr/bin/env python3
"""Look up coordinates for place names with OpenStreetMap Nominatim (1 request per second).

Input:  a CSV with columns key,query[,country] (country defaults to pl)
Output: gazetteer CSV with key, query, lat, lon, osm_name, osm_type, candidates
Only place names are sent; results are cached in <output>.cache.json so re-runs don't re-query.

Usage: python3 geocode.py places_in.csv gazetteer_raw.csv
"""

import csv
import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request

UA = "genealogy-gazetteer/1.0 (personal research script)"
ctx = ssl.create_default_context()
if not ctx.get_ca_certs() and os.path.exists("/etc/ssl/cert.pem"):
    ctx = ssl.create_default_context(cafile="/etc/ssl/cert.pem")


def search(q, country):
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": q, "format": "jsonv2", "limit": 5, "countrycodes": country, "accept-language": "pl,de,en"})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
        return json.load(r)


def main():
    src, out = sys.argv[1], sys.argv[2]
    cache_path = out + ".cache.json"
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    rows = list(csv.DictReader(open(src, encoding="utf-8")))
    res = []
    for r in rows:
        q, cc = r["query"], r.get("country") or "pl"
        k = f"{cc}|{q}"
        if k not in cache:
            try:
                cache[k] = search(q, cc)
            except Exception as e:  # noqa: BLE001
                print("error", q, e)
                cache[k] = []
            time.sleep(1.1)
            json.dump(cache, open(cache_path, "w"), ensure_ascii=False)
        hits = [h for h in cache[k] if h.get("category") in ("place", "boundary") or h.get("type") in
                ("village", "hamlet", "town", "city", "suburb", "isolated_dwelling", "locality", "neighbourhood",
                 "administrative")]
        best = hits[0] if hits else (cache[k][0] if cache[k] else None)
        res.append({
            "key": r["key"], "query": q,
            "lat": round(float(best["lat"]), 5) if best else "", "lon": round(float(best["lon"]), 5) if best else "",
            "osm_name": best["display_name"] if best else "", "osm_type": best.get("type", "") if best else "",
            "candidates": len(hits),
        })
        print(f"{r['key']:28} {res[-1]['lat']!s:>9} {res[-1]['lon']!s:>9}  ({res[-1]['candidates']})  {res[-1]['osm_name'][:80]}")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(res[0].keys()))
        w.writeheader()
        w.writerows(res)


if __name__ == "__main__":
    main()
