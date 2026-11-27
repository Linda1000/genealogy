#!/usr/bin/env python3
"""Minimal GEDCOM 5.5.1 reader for this tree (no external libraries).

parse(path) -> (indis, fams, notes, sources) where
  indis[id] = {name, given, surname, sex, birth:{date,place}, death:{...}, events:[...], famc:[], fams:[], note_refs:[]}
  fams[id]  = {husb, wife, chil:[], marr:{date,place}, events:[...]}
  notes[id] = full text (CONC/CONT joined)
  sources[id] = {title, text}
"""

import re

LINE = re.compile(r"^(\d+)\s+(@[^@]+@\s+)?(\S+)(?:\s(.*))?$")


def _nodes(path):
    """Yield a tree of (level, xref, tag, value, children)."""
    root = {"children": []}
    stack = [(-1, root)]
    with open(path, encoding="utf-8-sig") as f:
        for raw in f:
            raw = raw.rstrip("\r\n")
            m = LINE.match(raw)
            if not m:
                continue
            lvl = int(m.group(1))
            node = {"level": lvl, "xref": (m.group(2) or "").strip(), "tag": m.group(3),
                    "value": m.group(4) or "", "children": []}
            while stack and stack[-1][0] >= lvl:
                stack.pop()
            stack[-1][1]["children"].append(node)
            stack.append((lvl, node))
    return root["children"]


def _text(node):
    """Value of a node with CONC/CONT children folded in."""
    s = node["value"]
    for c in node["children"]:
        if c["tag"] == "CONC":
            s += c["value"]
        elif c["tag"] == "CONT":
            s += "\n" + c["value"]
    return s


def _child(node, tag):
    for c in node["children"]:
        if c["tag"] == tag:
            return c
    return None


def _event(node):
    d = _child(node, "DATE")
    p = _child(node, "PLAC")
    t = _child(node, "TYPE")
    return {"tag": node["tag"], "type": _text(t) if t else node["value"], "date": d["value"] if d else "",
            "place": p["value"] if p else "",
            "notes": [c["value"] for c in node["children"] if c["tag"] == "NOTE"]
            + [n["value"] for c in node["children"] if c["tag"] == "SOUR" for n in c["children"] if n["tag"] == "NOTE"],
            "sources": [(c["value"], _text(_child(c, "PAGE")) if _child(c, "PAGE") else "")
                        for c in node["children"] if c["tag"] == "SOUR"]}


EVENT_TAGS = {"BIRT", "DEAT", "MARR", "CHR", "BAPM", "BURI", "RESI", "EVEN", "OCCU", "EMIG", "IMMI", "NATU", "DIV", "CENS"}


def parse(path):
    indis, fams, notes, sources = {}, {}, {}, {}
    for n in _nodes(path):
        x, tag = n["xref"], n["tag"]
        if tag == "INDI":
            name = _child(n, "NAME")
            nm = name["value"] if name else ""
            sur = re.search(r"/([^/]*)/", nm)
            rec = {"id": x, "name": re.sub(r"/", "", nm).strip(), "surname": sur.group(1) if sur else "",
                   "given": nm.split("/")[0].strip(), "sex": (_child(n, "SEX") or {"value": ""})["value"],
                   "birth": {}, "death": {}, "events": [], "famc": [], "fams": [],
                   "note_refs": [c["value"] for c in n["children"] if c["tag"] == "NOTE"]}
            for c in n["children"]:
                if c["tag"] in EVENT_TAGS:
                    ev = _event(c)
                    rec["events"].append(ev)
                    if c["tag"] == "BIRT" and not rec["birth"]:
                        rec["birth"] = ev
                    if c["tag"] == "DEAT" and not rec["death"]:
                        rec["death"] = ev
                elif c["tag"] == "FAMC":
                    rec["famc"].append(c["value"])
                elif c["tag"] == "FAMS":
                    rec["fams"].append(c["value"])
            indis[x] = rec
        elif tag == "FAM":
            rec = {"id": x, "husb": "", "wife": "", "chil": [], "marr": {}, "events": [],
                   "note_refs": [c["value"] for c in n["children"] if c["tag"] == "NOTE"]}
            for c in n["children"]:
                if c["tag"] == "HUSB":
                    rec["husb"] = c["value"]
                elif c["tag"] == "WIFE":
                    rec["wife"] = c["value"]
                elif c["tag"] == "CHIL":
                    rec["chil"].append(c["value"])
                elif c["tag"] in EVENT_TAGS:
                    ev = _event(c)
                    rec["events"].append(ev)
                    if c["tag"] == "MARR" and not rec["marr"]:
                        rec["marr"] = ev
            fams[x] = rec
        elif tag == "NOTE":
            notes[x] = _text(n)
        elif tag == "SOUR":
            t = _child(n, "TITL")
            tx = _child(n, "TEXT")
            sources[x] = {"title": _text(t) if t else "", "text": _text(tx) if tx else ""}
    return indis, fams, notes, sources


YEAR = re.compile(r"(\d{4})")


def year(date):
    m = YEAR.search(date or "")
    return int(m.group(1)) if m else None
