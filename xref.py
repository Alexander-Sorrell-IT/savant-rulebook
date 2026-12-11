#!/usr/bin/env python3
"""xref.py — SECONDARY, EXPLORATORY cross-reference metric.

Defined 2026-12-11 after the runs (AMENDMENTS.md, Amendment 2). It does NOT
feed the pre-registered verdict; it is reported as its own column so the
citation behavior of each arm is visible mechanically:

  XREF     — fraction of the problem's load-bearing entries (dataset/xref.json)
             satisfied by the resolution's library_dependencies. A load-bearing
             entry is satisfied when a cited dependency has that source slug AND,
             if the entry lists 'terms', the cited passage text contains one of
             them (passage-level: catches citing the right book for the wrong
             passages).
  GROUNDED — every cited dependency resolves to a real source slug in
             library/MANIFEST.json (catches hallucinated citations). "-" when
             nothing was cited.

Deterministic: pure string matching on committed artifacts.
"""

import json
import re
from pathlib import Path


def load():
    res = json.loads(Path("results/resolutions.json").read_text())
    xref = json.loads(Path("dataset/xref.json").read_text())["load_bearing"]
    manifest = json.loads(Path("library/MANIFEST.json").read_text())
    slugs = {s["slug"].lower() for s in manifest["sources"]}
    out = {}
    for key, rec in res.items():
        pid = key.split("|")[0]
        if pid not in xref:
            continue
        deps = (rec.get("resolution") or {}).get("library_dependencies") or []
        cited = [(str(d).split("#", 1)[0].strip().lower(), str(d)) for d in deps]
        hit = 0
        for lb in xref[pid]["slugs"]:
            slug = lb["slug"].lower()
            terms = [t.lower() for t in lb.get("terms", [])]
            deps_of_slug = [txt for s, txt in cited if s == slug]
            if not deps_of_slug:
                continue
            # whole-source citation (no '#passage') counts as a hit — in the
            # whole-context arm the entire source is in the prompt
            if any("#" not in d for d in deps_of_slug):
                hit += 1
                continue
            # passage-level citation must contain one of the load-bearing terms
            if any(re.search(r"\b%s" % re.escape(t), d.lower())
                   for d in deps_of_slug for t in terms):
                hit += 1
        ungrounded = sum(1 for s, _ in cited if s not in slugs)
        out[key] = {"xref": "%d/%d" % (hit, len(xref[pid]["slugs"])),
                    "grounded": ("ok" if ungrounded == 0 else "%d ungrounded" % ungrounded)
                    if deps else "-",
                    "cited": sorted({s for s, _ in cited})}
    return out


if __name__ == "__main__":
    out = load()
    print("%-18s %-6s %-14s" % ("run", "XREF", "grounded"))
    for k, v in sorted(out.items()):
        print("%-18s %-6s %-14s" % (k, v["xref"], v["grounded"]))
    Path("results/xref.json").write_text(json.dumps(out, indent=2))
    print("\nwrote results/xref.json (%d rows)" % len(out))
