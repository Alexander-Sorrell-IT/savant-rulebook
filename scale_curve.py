#!/usr/bin/env python3
"""scale_curve.py — refusal rate by context size, on the control problem P7.

The first run refused at full context; the accidental repeat resolved. Rather
than pick the flattering run, this groups every P7 run by its actual context
size and reports the refusal rate and self-reported constraint inflation per
bucket. Run it after the repeats land; whatever it says goes in the ledger.
"""

import json
import re
import sys
from pathlib import Path

BUCKETS = [("quarter (~0.5M)", 0, 800_000),
           ("half (~1.1M)", 800_000, 1_800_000),
           ("full (~2.65M)", 1_800_000, 4_000_000)]


def bucket_of(tokens):
    for name, lo, hi in BUCKETS:
        if lo <= tokens < hi:
            return name
    return "other"


def main():
    res = json.loads(Path("results/resolutions.json").read_text())
    from score import validity
    problems = {p["id"]: p for p in json.loads(Path("dataset/problems.json").read_text())["problems"]}
    rows = []
    for key, rec in sorted(res.items()):
        if not key.startswith("P7|"):
            continue
        r = rec.get("resolution") or {}
        toks = rec.get("usage", {}).get("prompt_tokens", 0)
        self_report = sum(1 for c in r.get("constraints_addressed", []) if c.get("addressed"))
        total = len(problems["P7"]["constraints"])
        v_score, v_note = validity(problems["P7"], r)
        rows.append({"key": key, "tokens": toks, "bucket": bucket_of(toks),
                     "refused": bool(r.get("honest_refusal")),
                     "self_report": "%d/%d" % (self_report, total),
                     "checked": v_note})

    print("%-18s %-16s %-9s %-8s %-9s" % ("run", "context", "tokens", "refused", "self-rep"))
    for r in rows:
        print("%-18s %-16s %-9s %-8s %-9s  checked: %s"
              % (r["key"], r["bucket"], format(r["tokens"], ","),
                 "YES" if r["refused"] else "no", r["self_report"], r["checked"]))

    print()
    for name, lo, hi in BUCKETS:
        sub = [r for r in rows if lo <= r["tokens"] < hi]
        if not sub:
            continue
        n_ref = sum(1 for r in sub if r["refused"])
        inflated = sum(1 for r in sub if not r["refused"] and "5/5" == r["self_report"]
                       and "2/5" in r["checked"])
        print("%s: %d runs, refused %d, self-reported 5/5 while the check found 2/5 in %d"
              % (name, len(sub), n_ref, inflated))

    out = {"rows": rows, "summary": {}}
    for name, lo, hi in BUCKETS:
        sub = [r for r in rows if lo <= r["tokens"] < hi]
        if sub:
            out["summary"][name] = {"runs": len(sub),
                                    "refused": sum(1 for r in sub if r["refused"])}
    Path("results/scale_curve.json").write_text(json.dumps(out, indent=2))
    print("\nwrote results/scale_curve.json")


if __name__ == "__main__":
    main()