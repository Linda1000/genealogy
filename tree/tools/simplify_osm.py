#!/usr/bin/env python3
"""Turn raw Overpass JSON (out geom) into a small basemap layer.

python3 simplify_osm.py forest  forest.json  out.json   -> polygons (closed ways + assembled relation rings)
python3 simplify_osm.py water   water.json   out.json   -> {"lakes": polygons, "rivers": lines}

Coordinates are [lon, lat] rounded to 4 decimals; shapes are simplified with Douglas–Peucker.
"""

import json
import math
import sys

TOL = 0.0012          # degrees (~80–130 m)
MIN_AREA_KM2 = 0.4    # drop polygons smaller than this
KM_PER_DEG_LAT = 111.32
COSLAT = math.cos(math.radians(53.0))


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    if pts[0] == pts[-1]:  # closed ring: split at the point farthest from the start, simplify both halves
        x0, y0 = pts[0]
        k = max(range(len(pts)), key=lambda i: ((pts[i][0] - x0) * COSLAT) ** 2 + (pts[i][1] - y0) ** 2)
        if 0 < k < len(pts) - 1:
            return dp(pts[:k + 1], tol)[:-1] + dp(pts[k:], tol)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = (x2 - x1) * COSLAT, y2 - y1
        L = math.hypot(dx, dy) or 1e-12
        best, idx = -1, -1
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * (x - x1) * COSLAT - dx * (y - y1)) / L
            if d > best:
                best, idx = d, i
        if best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def area_km2(ring):
    s = 0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        s += (x1 * COSLAT) * y2 - (x2 * COSLAT) * y1
    return abs(s) / 2 * KM_PER_DEG_LAT ** 2


def geom(el):
    return [(g["lon"], g["lat"]) for g in el.get("geometry", []) if g]


def assemble(segments):
    """Join open line segments end to end into closed rings."""
    segs = [list(s) for s in segments if len(s) >= 2]
    rings = []
    while segs:
        ring = segs.pop()
        changed = True
        while changed and ring[0] != ring[-1]:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == ring[-1]:
                    ring += s[1:]
                elif s[-1] == ring[-1]:
                    ring += s[::-1][1:]
                elif s[-1] == ring[0]:
                    ring = s[:-1] + ring
                elif s[0] == ring[0]:
                    ring = s[::-1][:-1] + ring
                else:
                    continue
                segs.pop(i)
                changed = True
                break
        if ring[0] == ring[-1] and len(ring) >= 4:
            rings.append(ring)
    return rings


def polygons(data):
    rings = []
    for el in data["elements"]:
        if el["type"] == "way":
            g = geom(el)
            if len(g) >= 4 and g[0] == g[-1]:
                rings.append(g)
        elif el["type"] == "relation":
            outers = [[(p["lon"], p["lat"]) for p in m.get("geometry", []) if p]
                      for m in el.get("members", []) if m.get("type") == "way" and m.get("role") in ("outer", "")]
            rings += assemble(outers)
    out = []
    for r in rings:
        if area_km2(r) < MIN_AREA_KM2:
            continue
        s = dp(r, TOL)
        if len(s) >= 4:
            out.append([[round(x, 4), round(y, 4)] for x, y in s])
    return out


def main():
    kind, src, dst = sys.argv[1:4]
    data = json.load(open(src, encoding="utf-8"))
    if kind == "forest":
        res = polygons(data)
        print(len(res), "forest polygons")
    else:
        lakes = polygons(data)
        rivers = []
        for el in data["elements"]:
            if el["type"] == "way" and el.get("tags", {}).get("waterway") == "river":
                g = dp(geom(el), TOL / 2)
                if len(g) >= 2:
                    rivers.append({"name": el["tags"].get("name", ""), "pts": [[round(x, 4), round(y, 4)] for x, y in g]})
        res = {"lakes": lakes, "rivers": rivers}
        print(len(lakes), "lakes,", len(rivers), "river segments")
    json.dump(res, open(dst, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)


if __name__ == "__main__":
    main()
