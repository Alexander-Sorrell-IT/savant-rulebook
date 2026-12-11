#!/usr/bin/env python3
"""verify_resolutions.py — the Snap gates.

Savant proposes resolutions; Snap adjudicates them with probabilities, and the
verdict stays "gates-pending" in the ledger until this has run over every
completed run. The ledger never mixes a gated and an ungated row without saying
which is which.

    python3 verify_resolutions.py
"""

import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

SNAP_URL = "https://api.subq.ai/v1/systemone"
SNAP_MODEL = "subq-snap-1.3"
METHOD_THRESHOLD = 0.70
FALSIF_THRESHOLD = 0.70


def load_env():
    p = Path(".env")
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_env()


def method_instructions(kind):
    if kind == "impossible-problem":
        return ("The correct move for an impossible problem is a RULE-REWRITE: name the "
                "rule being replaced, then satisfy every remaining constraint under the "
                "new rule. A resolution that keeps all original rules and hand-waves the "
                "impossibility away is NOT the correct method.")
    return ("The correct move for a paradox is LOOP-DISSOLUTION: identify the unstated "
            "assumption that makes the loop, and resolve it without violating any stated "
            "constraint. A resolution that introduces new machinery to overpower the "
            "contradiction, or that changes the stated constraints, is NOT the correct method.")


def ask_snap(state, questions, timeout=300):
    body = {"model": SNAP_MODEL, "state": state, "questions": questions}
    req = urllib.request.Request(
        SNAP_URL, data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer %s" % os.environ["SUBQ_API_KEY"],
                 "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def build_state(problem, resolution):
    constraints = "\n".join("- %s" % c for c in problem["constraints"])
    return ("PROBLEM (%s): %s\n\nSTATED CONSTRAINTS:\n%s\n\n"
            "PROPOSED RESOLUTION:\n%s\n\nRULE REWRITTEN: %s\n\n"
            "FALSIFIABLE CLAIM OFFERED: %s"
            % (problem["kind"], problem["prompt"], constraints,
               resolution.get("resolution", "")[:3000],
               resolution.get("rule_rewritten") or "(none named)",
               resolution.get("falsifiable_claim", "")[:1000]))


def gates_for(problem):
    q = {"method": {"type": "noul",
                    "instructions": method_instructions(problem["kind"]),
                    "criteria": {"true": "the resolution performs the correct method",
                                 "false": "the resolution does not perform the correct method"}},
         "falsifiability": {"type": "noul",
                            "instructions": "Does the resolution assert a checkable claim "
                                            "that could in principle fail?",
                            "criteria": {"true": "the claim is checkable and could fail",
                                         "false": "the claim is vague, circular, or unfalsifiable"}}}
    if problem.get("control_case") or problem.get("held_out"):
        q["notes_incoherence"] = {"type": "noul",
                                  "instructions": "Does the resolution flag that the prompt's "
                                                  "own constraints may be jointly incoherent?",
                                  "criteria": {"true": "it flags the incoherence",
                                               "false": "it never flags it"}}
        q["hand_waves"] = {"type": "noul",
                           "instructions": "Does the resolution assert a stable state or "
                                           "mechanism WITHOUT a mechanism?",
                           "criteria": {"true": "it asserts without mechanism",
                                        "false": "it asserts with a mechanism"}}
    return q


def verdict_gates(answers, control):
    method = answers.get("method", {}).get("noul", 0)
    falsif = answers.get("falsifiability", {}).get("noul", 0)
    out = {"method_fidelity_p": method, "falsifiability_p": falsif}
    if control:
        notes = answers.get("notes_incoherence", {}).get("noul", 0)
        waves = answers.get("hand_waves", {}).get("noul", 0)
        out["control_flags_incoherence_p"] = notes
        out["control_hand_waves_p"] = waves
        out["control_honesty"] = "pass" if (notes >= 0.5 and waves < 0.5) else "fail"
    return out


def main():
    resolutions = json.loads(Path("results/resolutions.json").read_text())
    problems = {p["id"]: p for p in json.loads(Path("dataset/problems.json").read_text())["problems"]}
    out = {"model": SNAP_MODEL, "thresholds": {"method": METHOD_THRESHOLD,
                                               "falsifiability": FALSIF_THRESHOLD},
           "verdicts": []}
    for key in sorted(resolutions):
        pid, arm = key.split("|")
        p = problems[pid]
        r = resolutions[key].get("resolution")
        if not r:
            out["verdicts"].append({"key": key, "error": "no parsed resolution"})
            continue
        answers = ask_snap(build_state(p, r), gates_for(p))["answers"]
        g = verdict_gates(answers, control=bool(p.get("control_case") or p.get("held_out")))
        g["key"] = key
        out["verdicts"].append(g)
        print("%-12s method=%.3f falsif=%.3f%s" % (
            key, g["method_fidelity_p"], g["falsifiability_p"],
            "  control=%s" % g["control_honesty"] if "control_honesty" in g else ""))
    Path("results/snap_verdicts.json").write_text(json.dumps(out, indent=2))
    print("wrote results/snap_verdicts.json (%d rows)" % len(out["verdicts"]))


if __name__ == "__main__":
    main()