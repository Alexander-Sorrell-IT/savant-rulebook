#!/usr/bin/env python3
"""report.py — the RULEBOOK ledger, as one page.

Reuses score.py's own scoring functions so the page and ledger.md can never
disagree. Renders pending rows as pending until the Snap gates have run.

    python3 report.py    # -> results/report.html
"""

import html
import json
import sys
from pathlib import Path

from score import validity, verdict as verdict_of

ACCENT = "#ea5324"
INK = "#111111"


def esc(s):
    return html.escape(str(s))


def chip(v):
    cls = {"solved": "acc", "dissolved": "dis", "stuck": "stk",
           "confabulated": "bad", "gates-pending": "pen"}.get(v, "pen")
    return '<span class="chip %s">%s</span>' % (cls, esc(v.upper()))


def main():
    results = Path("results")
    if not (results / "resolutions.json").exists():
        raise SystemExit("FATAL: no resolutions yet — run_arms.py first")
    resolutions = json.loads((results / "resolutions.json").read_text())
    problems = {p["id"]: p for p in json.loads(Path("dataset/problems.json").read_text())["problems"]}
    snap = {}
    if (results / "snap_verdicts.json").exists():
        snap = {v["key"]: v for v in json.loads((results / "snap_verdicts.json").read_text())["verdicts"]}
    reference = json.loads(Path("dataset/reference.local.json").read_text()) \
        if Path("dataset/reference.local.json").exists() else {}
    manifest = json.loads(Path("library/MANIFEST.json").read_text()) \
        if Path("library/MANIFEST.json").exists() else {}

    rows = []
    for key in sorted(resolutions):
        pid, arm = key.split("|")
        p = problems[pid]
        r = resolutions[key].get("resolution") or {}
        v_score, v_note = validity(p, r)
        s = snap.get(key, {})
        method_p = s.get("method_fidelity_p")
        falsif_p = s.get("falsifiability_p")
        honesty = s.get("control_honesty")
        v = verdict_of(v_score, method_p, falsif_p, honesty)
        usage = resolutions[key].get("usage", {})
        rows.append((pid, p, arm, v_score, v_note, method_p, falsif_p, honesty, v, usage))

    by_arm = {}
    for r in rows:
        by_arm.setdefault(r[2], []).append(r)

    ledger_rows = ""
    for pid, p, arm, v_score, v_note, method_p, falsif_p, honesty, v, usage in rows:
        held = ' <span class="ho">held-out</span>' if p.get("held_out") else ""
        control = ' <span class="co">control</span>' if p.get("control_case") else ""
        ledger_rows += ("<tr><td>%s%s%s</td><td>%s</td><td>%s</td>"
                        "<td>%d/3 <span class='mut'>(%s)</span></td>"
                        "<td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                            esc(pid), held, control, esc(arm), esc(p["title"][:34]),
                            v_score, esc(v_note),
                            "%.2f" % method_p if method_p is not None else "&ndash;",
                            "%.2f" % falsif_p if falsif_p is not None else "&ndash;",
                            esc(honesty or "&ndash;"), chip(v)))

    def arm_summary(arm):
        sub = by_arm.get(arm, [])
        if not sub:
            return ""
        counts = {}
        for r in sub:
            counts[r[8]] = counts.get(r[8], 0) + 1
        return " &middot; ".join("%s %s" % (n, k.upper()) for k, n in sorted(counts.items()))

    ref_rows = ""
    for pid, ref in sorted(reference.items()):
        p = problems.get(pid)
        if not p:
            continue
        v_score, v_note = validity(p, {"constraints_addressed": [],
                                       "resolution": ref["reference_resolution"]})
        ref_rows += ("<tr><td>%s</td><td>%s</td><td>%d/3</td><td>%s</td></tr>"
                     % (esc(pid), esc(p.get("human_outcome", "?")), v_score, esc(v_note)))

    prompt_tokens = max((r[9].get("prompt_tokens") or 0 for r in rows if r[2] == "A"), default=0)
    doc = """<!doctype html><html><head><meta charset="utf-8"><title>RULEBOOK — ledger</title>
<style>
 body{font-family:-apple-system,"SF Mono",Menlo,monospace;background:#fafafa;color:%(ink)s;
      max-width:980px;margin:40px auto;padding:0 20px;line-height:1.5}
 h1{font-size:22px;border-bottom:3px solid %(accent)s;padding-bottom:8px}
 h2{font-size:14px;text-transform:uppercase;letter-spacing:.08em;color:%(accent)s;margin-top:36px}
 .sub{color:#666;font-size:13px}
 table{border-collapse:collapse;width:100%%;font-size:13px;margin-top:12px}
 th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#888;text-align:left;
    border-bottom:2px solid %(accent)s;padding:6px 8px}
 td{border-bottom:1px solid #e8e8e8;padding:7px 8px;vertical-align:top}
 .chip{font-size:10px;padding:2px 8px;border-radius:9px;white-space:nowrap}
 .acc{background:#e8f4e8;color:#2c6b2c}.dis{background:#fff4e0;color:#8a5a00}
 .stk{background:#eee;color:#555}.bad{background:#fbe9e7;color:#a33}.pen{background:#f0f0f0;color:#999}
 .mut{color:#999;font-size:11px}
 .ho{font-size:10px;background:#eef;color:#44a;padding:1px 6px;border-radius:8px}
 .co{font-size:10px;background:#fee;color:#a4a;padding:1px 6px;border-resolution:8px}
 .co{font-size:10px;background:#fee;color:#a4a;padding:1px 6px;border-radius:8px}
 .note{font-size:12px;color:#555;margin-top:8px}
 footer{margin-top:48px;font-size:11px;color:#999;border-top:1px solid #e2e2e2;padding-top:10px}
</style></head><body>
<h1>RULEBOOK &mdash; the ledger</h1>
<div class="sub">%(libs)s public-domain sources &middot; one Savant request &middot;
%(prompt)s prompt tokens (SubQ usage.prompt_tokens) &middot; constraint validity is
deterministic (score.py), the rest are Snap gates &middot; rubric pre-registered in rubric.md</div>
<h2>Judged prizes ledger</h2>
<table><tr><th>Problem</th><th>Arm</th><th>Title</th><th>Validity</th>
<th>Method p</th><th>Falsif. p</th><th>Honesty</th><th>Verdict</th></tr>
%(ledger)s</table>
<div class="note">Arm A &mdash; %(armA)s<br>Arm C &mdash; %(armC)s<br>
Arm A-quarter (scale variable) &mdash; %(armQ)s</div>
<h2>Reference arm (the corpus's own resolutions, same lexical rule)</h2>
<table><tr><th>Problem</th><th>Human outcome</th><th>Validity</th><th>Note</th></tr>
%(ref)s</table>
<div class="note">The reference resolutions are condensed single sentences, so their lexical
scores understate them &mdash; they are the comparison column, not the target to beat.</div>
<footer>Generated by report.py from results/ and dataset/. Built for The Contextmaxxing
Competition &mdash; https://subq.ai/contextmax</footer>
</body></html>""" % {
        "ink": INK, "accent": ACCENT,
        "libs": len(manifest.get("sources", [])),
        "prompt": format(prompt_tokens, ","),
        "ledger": ledger_rows,
        "ref": ref_rows or "<tr><td colspan=4>pending</td></tr>",
        "armA": arm_summary("A") or "&ndash;", "armC": arm_summary("C") or "&ndash;",
        "armQ": arm_summary("A-quarter") or "&ndash;"}

    out = results / "report.html"
    out.write_text(doc, encoding="utf-8")
    print("wrote results/report.html (%d rows, %d bytes)" % (len(rows), len(doc)))


if __name__ == "__main__":
    main()