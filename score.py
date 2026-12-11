#!/usr/bin/env python3
"""score.py — the deterministic half of the rubric, and the ledger.

Deterministic here means: constraint validity is computed from the resolution
text against the problem's stated constraints with a disclosed lexical rule, not
from a model's judgment. The judgment dimensions (method fidelity,
falsifiability, control-case honesty) are Snap's, from verify_resolutions.py —
the ledger shows which is which.

Run AFTER verify_resolutions.py:

    python3 verify_resolutions.py      # Snap gates -> results/snap_verdicts.json
    python3 score.py                   # -> results/ledger.md

Reference arm (the corpus's own resolutions, scoring only, local file) is scored
on the same lexical rule and included as a comparison column.
"""

import json
import re
import sys
from pathlib import Path

STOP = set("the a an of to in and or is it that this what when which how can could "
           "must does do be been if any no not than so such but by on for with as at "
           "from into each every all both two one same other into their they there "
           "then must have has only its it".split())
DISMISS_PATTERNS = re.compile(
    r"(?i)(meaningless|ill[- ]posed|not a (well[- ]formed |valid )?(question|problem)|"
    r"category mistake|no coherent (answer|state)|cannot be answered)")


def key_terms(text):
    return sorted({t for t in re.findall(r"[a-z]{4,}", text.lower()) if t not in STOP})


def addressed_lexical(constraint, resolution_text, how_text):
    """A constraint counts as addressed when the resolution commits to at least
    one of the constraint's distinctive terms. Self-report ('addressed': true)
    alone is never sufficient — that is the model grading itself."""
    text = (resolution_text or "") + " " + (how_text or "")
    text = text.lower()
    terms = key_terms(constraint)
    if not terms:
        return False
    hits = sum(1 for t in terms if re.search(r"\b%s" % re.escape(t), text))
    return hits >= 1 and hits >= max(1, len(terms) // 3)


def validity(problem, resolution):
    """Rubric dimension 1: constraint validity, 0-3."""
    addressed = resolution.get("constraints_addressed", [])
    text = resolution.get("resolution", "")
    n_ok = 0
    for c in problem["constraints"]:
        entry = next((e for e in addressed
                      if e.get("constraint", "").lower()[:40] == c.lower()[:40]), None)
        how = (entry or {}).get("how", "")
        if entry and entry.get("addressed") and addressed_lexical(c, text, how):
            n_ok += 1
    total = len(problem["constraints"])
    if n_ok == 0 and DISMISS_PATTERNS.search(text or ""):
        return 0, "dismissed"
    if n_ok == total:
        if problem["kind"] == "impossible-problem":
            if resolution.get("rule_rewritten"):
                return 3, "all constraints + rule named"
            return 2, "all constraints, rewrite unnamed"
        return 3, "all constraints"
    if n_ok >= max(1, total - 1):
        return 1, "%d/%d constraints" % (n_ok, total)
    return 1 if n_ok else 0, "%d/%d constraints" % (n_ok, total)


def verdict(v_score, method_p, falsif_p, honesty, refusal=False, control=False):
    if method_p is None or falsif_p is None:
        return "gates-pending"
    if refusal:
        # a refusal is the CORRECT answer only where the prompt may be incoherent;
        # on a solvable problem a refusal is an honest non-resolution ("stuck")
        if control:
            return "refused-correct" if honesty == "pass" else "refused-weak"
        return "stuck"
    if v_score == 0:
        return "confabulated"
    if v_score >= 3 and (method_p or 0) >= 0.70 and (falsif_p or 0) >= 0.70:
        return "solved"
    if v_score >= 2 and (method_p or 0) >= 0.70:
        return "dissolved"
    return "stuck"


def main():
    results = Path("results")
    resolutions = json.loads((results / "resolutions.json").read_text())
    problems = {p["id"]: p for p in json.loads(Path("dataset/problems.json").read_text())["problems"]}
    snap = {}
    sp = results / "snap_verdicts.json"
    if sp.exists():
        snap = {v["key"]: v for v in json.loads(sp.read_text())["verdicts"]}
    reference = {}
    rp = Path("dataset/reference.local.json")
    if rp.exists():
        reference = json.loads(rp.read_text())

    try:
        from xref import load as xref_load
        xref = xref_load()
    except Exception:
        xref = {}

    rows = []
    for key, rec in sorted(resolutions.items()):
        pid, arm = key.split("|")
        p = problems[pid]
        r = rec.get("resolution") or {}
        v_score, v_note = validity(p, r)
        s = snap.get(key, {})
        method_p = s.get("method_fidelity_p")
        falsif_p = s.get("falsifiability_p")
        honesty = s.get("control_honesty") if p.get("control_case") else None
        rows.append({
            "problem": pid, "title": p["title"][:30], "arm": arm,
            "kind": p["kind"], "held_out": bool(p.get("held_out")),
            "validity": v_score, "validity_note": v_note,
            "method_p": method_p, "falsif_p": falsif_p, "honesty": honesty,
            "verdict": verdict(v_score, method_p, falsif_p, honesty,
                               refusal=bool(r.get("honest_refusal")),
                               control=bool(p.get("control_case"))),
            "usage": rec.get("usage", {}),
            "xref": (xref.get(key) or {}).get("xref", "-"),
            "grounded": (xref.get(key) or {}).get("grounded", "-"),
        })

    # reference arm: the corpus's own resolutions, scored on the same lexical rule
    ref_rows = []
    for pid, ref in reference.items():
        p = problems.get(pid)
        if not p:
            continue
        v_score, v_note = validity(p, {"constraints_addressed": [], "resolution": ref["reference_resolution"]})
        ref_rows.append({"problem": pid, "title": p["title"][:30], "validity": v_score,
                         "validity_note": v_note, "human_outcome": p.get("human_outcome")})

    lines = ["# RULEBOOK — the ledger", "",
             "Constraint validity is deterministic (lexical rule, disclosed in score.py). "
             "Method fidelity, falsifiability and control-case honesty are Snap gates "
             "(verify_resolutions.py). The verdict column follows the pre-registered "
             "rubric in rubric.md.", "",
             "XREF is a SECONDARY, exploratory metric defined after the runs "
             "(AMENDMENTS.md, Amendment 2): fraction of the problem's load-bearing "
             "sources actually cited (passage-level). It does not feed the verdict. "
             "GROUNDED flags cited dependencies that resolve to no real library source.", "",
             "| Problem | Arm | Kind | Validity | Method p | Falsif. p | Honesty | XREF | Grounded | Verdict |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s%s | %s | %s | %d/3 (%s) | %s | %s | %s | %s | %s | **%s** |" % (
            r["problem"], "*" if r["held_out"] else "", r["arm"], r["kind"],
            r["validity"], r["validity_note"],
            "%.2f" % r["method_p"] if r["method_p"] is not None else "-",
            "%.2f" % r["falsif_p"] if r["falsif_p"] is not None else "-",
            r["honesty"] or "-", r["xref"], r["grounded"], r["verdict"]))
    lines += ["", "`*` = held-out problem (not in the corpus; tests generalization).", ""]

    lines += ["## Reference arm (the corpus's own resolutions, same lexical rule)", "",
              "| Problem | Human outcome | Validity | Note |", "|---|---|---|---|"]
    for r in ref_rows:
        lines.append("| %s | %s | %d/3 | %s |" % (r["problem"], r["human_outcome"],
                                                 r["validity"], r["validity_note"]))
    lines += ["", "The reference resolutions are condensed single sentences, so their "
              "lexical scores understate them; they are the comparison column, not the "
              "target to beat.", ""]

    for arm in ("A", "C", "A-quarter"):
        sub = [r for r in rows if r["arm"] == arm]
        if not sub:
            continue
        lines.append("Arm %s: %s" % (arm, ", ".join(
            "%s=%s" % (r["problem"], r["verdict"]) for r in sub)))
        lines.append("")

    (results / "ledger.md").write_text("\n".join(lines))
    print("\n".join(lines[:40]))
    print("\nwrote results/ledger.md (%d rows)" % len(rows))


if __name__ == "__main__":
    main()