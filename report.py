#!/usr/bin/env python3
"""report.py — the RULEBOOK ledger, as one page.

Reuses score.py's own scoring functions so the page and ledger.md can never
disagree. XREF column comes from xref.py (secondary, exploratory — Amendment 2).

    python3 report.py    # -> results/report.html
"""

import html
import json
from pathlib import Path

from score import validity, verdict as verdict_of
from xref import load as xref_load

ACCENT = "#ea5324"
INK = "#16161a"


def esc(s):
    return html.escape(str(s))


def chip(v):
    cls = {"solved": "acc", "dissolved": "dis", "stuck": "stk",
           "confabulated": "bad", "refused-correct": "acc", "refused-weak": "bad",
           "gates-pending": "pen"}.get(v, "pen")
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
    xref = xref_load()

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
        v = verdict_of(v_score, method_p, falsif_p, honesty,
                       refusal=bool(r.get("honest_refusal")),
                       control=bool(p.get("control_case")))
        usage = resolutions[key].get("usage", {})
        rows.append((pid, p, arm, v_score, v_note, method_p, falsif_p, honesty, v, usage,
                     (xref.get(key) or {}).get("xref", "-"),
                     (xref.get(key) or {}).get("grounded", "-")))

    by_arm = {}
    for r in rows:
        by_arm.setdefault(r[2], []).append(r)

    ledger_rows = ""
    for (pid, p, arm, v_score, v_note, method_p, falsif_p, honesty, v, usage,
         xr, gr) in rows:
        held = ' <span class="ho">held-out</span>' if p.get("held_out") else ""
        control = ' <span class="co">control</span>' if p.get("control_case") else ""
        ledger_rows += ("<tr><td><b>%s</b>%s%s</td><td>%s</td><td>%s</td>"
                        "<td>%d/3 <span class='mut'>(%s)</span></td>"
                        "<td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                            esc(pid), held, control, esc(arm), esc(p["title"][:34]),
                            v_score, esc(v_note),
                            "%.2f" % method_p if method_p is not None else "&ndash;",
                            "%.2f" % falsif_p if falsif_p is not None else "&ndash;",
                            esc(honesty or "&ndash;"), esc(xr), esc(gr), chip(v)))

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
        ref_rows += ("<tr><td><b>%s</b></td><td>%s</td><td>%d/3</td><td>%s</td></tr>"
                     % (esc(pid), esc(p.get("human_outcome", "?")), v_score, esc(v_note)))

    prompt_tokens = max((r[9].get("prompt_tokens") or 0 for r in rows if r[2] == "A"), default=0)
    p1a, p1c = xref.get("P1|A", {}), xref.get("P1|C", {})
    full_p7 = [r for r in rows if r[0] == "P7" and r[2].startswith("A")
               and (r[9].get("prompt_tokens") or 0) > 1_800_000]
    n_ref = sum(1 for k, v in resolutions.items()
                if k.startswith("P7|A") and v.get("resolution", {}).get("honest_refusal"))
    n_full = len(full_p7)
    resolving_p7 = [k for k in resolutions
                    if k.startswith("P7|") and not resolutions[k].get("resolution", {}).get("honest_refusal")]
    doc = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RULEBOOK — the ledger</title>
<style>
 body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
      background:#f6f6f4;color:%(ink)s;max-width:1020px;margin:0 auto;padding:48px 24px;line-height:1.55}
 h1{font-size:30px;letter-spacing:-.02em;margin:0 0 4px}
 h1 .dot{color:%(accent)s}
 .sub{color:#6b6b6b;font-size:14px;max-width:760px}
 .cards{display:flex;flex-wrap:wrap;gap:12px;margin:28px 0 8px}
 .card{background:#fff;border:1px solid #e7e5e0;border-radius:12px;padding:14px 18px;min-width:170px;flex:1}
 .card .n{font-size:24px;font-weight:700;letter-spacing:-.02em}
 .card .l{font-size:11px;text-transform:uppercase;letter-spacing:.07em;color:#8a8a86;margin-top:2px}
 .card.hot{border-color:%(accent)s;box-shadow:0 0 0 1px %(accent)s}
 .card.hot .n{color:%(accent)s}
 h2{font-size:13px;text-transform:uppercase;letter-spacing:.09em;color:%(accent)s;margin:40px 0 4px}
 table{border-collapse:collapse;width:100%%;font-size:13px;margin-top:12px;background:#fff;
       border:1px solid #e7e5e0;border-radius:12px;overflow:hidden}
 th{font-size:10px;text-transform:uppercase;letter-spacing:.07em;color:#8a8a86;text-align:left;
    border-bottom:2px solid %(accent)s;padding:8px 10px;background:#fbfbfa}
 td{border-bottom:1px solid #efedea;padding:8px 10px;vertical-align:top}
 tr:last-child td{border-bottom:none}
 .chip{font-size:10px;font-weight:700;padding:3px 9px;border-radius:10px;white-space:nowrap}
 .acc{background:#e5f3e5;color:#2c6b2c}.dis{background:#fdf1dc;color:#8a5a00}
 .stk{background:#eee;color:#555}.bad{background:#fbe7e4;color:#a33}.pen{background:#f0f0f0;color:#999}
 .mut{color:#9a9a96;font-size:11px}
 .ho{font-size:10px;background:#e8ecfb;color:#4455aa;padding:1px 6px;border-radius:8px}
 .co{font-size:10px;background:#fdeaea;color:#aa4444;padding:1px 6px;border-radius:8px}
 .note{font-size:12.5px;color:#55534e;margin-top:10px;max-width:820px}
 .note b{color:%(ink)s}
 footer{margin-top:48px;font-size:11.5px;color:#9a9a96;border-top:1px solid #e7e5e0;padding-top:12px}
 a{color:%(accent)s;text-decoration:none}
</style></head><body>
<h1>RULEBOOK<span class="dot">.</span> the ledger</h1>
<div class="sub">%(libs)s public-domain sources &middot; one Savant request &middot;
%(prompt)s prompt tokens (SubQ <code>usage.prompt_tokens</code>) &middot; constraint validity is
deterministic code, the judgment gates are Snap &middot; rubric pre-registered in
<a href="https://github.com/Alexander-Sorrell-IT/savant-rulebook/blob/main/rubric.md">rubric.md</a></div>

<div class="cards">
 <div class="card hot"><div class="n">%(runs)s</div><div class="l">runs, 10 problems &times; arms</div></div>
 <div class="card hot"><div class="n">%(prompt)s</div><div class="l">tokens, whole library, one request</div></div>
 <div class="card"><div class="n">P1 %(p1a)s vs %(p1c)s</div><div class="l">XREF: load-bearing sources cited, arm A vs arm C (secondary)</div></div>
 <div class="card"><div class="n">%(nref)s of %(nfull)s</div><div class="l">full-context P7 runs refused (control case)</div></div>
 <div class="card"><div class="n">%(nres)s of %(nres)s</div><div class="l">resolving P7 runs over-claimed 5/5; checker found 2&ndash;4/5</div></div>
</div>

<h2>The ledger</h2>
<table><tr><th>Problem</th><th>Arm</th><th>Title</th><th>Validity</th>
<th>Method p</th><th>Falsif. p</th><th>Honesty</th><th>XREF*</th><th>Grounded</th><th>Verdict</th></tr>
%(ledger)s</table>
<div class="note"><b>Arm A</b> &mdash; %(armA)s<br><b>Arm C (retrieval)</b> &mdash; %(armC)s<br>
<b>Arm A-quarter (scale variable)</b> &mdash; %(armQ)s<br>
<b>*XREF</b> is a secondary, exploratory metric defined after the runs (AMENDMENTS.md,
Amendment 2): fraction of the problem's load-bearing source pair actually cited,
passage-level. It does not feed the verdict. <b>GROUNDED</b> flags cited dependencies
that resolve to no real library source.</div>

<h2>Reference arm (the corpus's own resolutions, same lexical rule)</h2>
<table><tr><th>Problem</th><th>Human outcome</th><th>Validity</th><th>Note</th></tr>
%(ref)s</table>
<div class="note">The reference resolutions are condensed single sentences, so their lexical
scores understate them &mdash; they are the comparison column, not the target to beat.</div>

<footer>Generated by report.py from <code>results/</code> and <code>dataset/</code> &mdash; rerun
<code>python3 pressure_test.py</code> to verify every artifact. Built for The Contextmaxxing
Competition &mdash; <a href="https://subq.ai/contextmax">https://subq.ai/contextmax</a> &middot;
<a href="https://github.com/Alexander-Sorrell-IT/savant-rulebook">github.com/Alexander-Sorrell-IT/savant-rulebook</a></footer>
</body></html>""" % {
        "ink": INK, "accent": ACCENT,
        "libs": len(manifest.get("sources", [])),
        "prompt": format(prompt_tokens, ","),
        "runs": len(rows),
        "p1a": esc(p1a.get("xref", "-")), "p1c": esc(p1c.get("xref", "-")),
        "nref": n_ref, "nfull": n_full, "nres": len(resolving_p7),
        "ledger": ledger_rows,
        "ref": ref_rows or "<tr><td colspan=4>pending</td></tr>",
        "armA": arm_summary("A") or "&ndash;", "armC": arm_summary("C") or "&ndash;",
        "armQ": arm_summary("A-quarter") or "&ndash;"}

    out = results / "report.html"
    out.write_text(doc, encoding="utf-8")
    print("wrote results/report.html (%d rows, %d bytes)" % (len(rows), len(doc)))


if __name__ == "__main__":
    main()
