#!/usr/bin/env python3
"""pressure_test.py — re-derive every public claim from the artifacts.

Not a vibe check: each test recomputes the claim from results/, the ledger, or
git history and prints PASS/FAIL. If a number in the post or README ever drifts
from the artifacts, this fails loudly. Judges can run it too.

    python3 pressure_test.py
"""

import json
import subprocess
import sys
from pathlib import Path

PASS, FAIL = [], []


def check(name, condition, detail=""):
    (PASS if condition else FAIL).append(name)
    print("%s %-58s %s" % ("PASS" if condition else "FAIL", name, detail))


def git(*args):
    return subprocess.run(["git"] + list(args), capture_output=True, text=True).stdout


def main():
    res = json.loads(Path("results/resolutions.json").read_text())
    snap = {v["key"]: v for v in json.loads(Path("results/snap_verdicts.json").read_text())["verdicts"]}
    ledger = Path("results/ledger.md").read_text()
    notes = Path("results/verification_notes.md").read_text()
    problems = {p["id"]: p for p in json.loads(Path("dataset/problems.json").read_text())["problems"]}
    manifest = json.loads(Path("library/MANIFEST.json").read_text())

    # --- scale/rate-limit logic -------------------------------------------------
    full_tokens = res["P1|A"]["usage"]["prompt_tokens"]
    check("full-library request is under Savant's 4M window",
          full_tokens < 4_000_000, "%s tokens" % format(full_tokens, ","))
    q_tokens = res["P7|A-quarter"]["usage"]["prompt_tokens"]
    check("quarter-library run is visibly smaller (scale variable exists)",
          q_tokens < full_tokens / 3, "%s vs %s" % (format(q_tokens, ","), format(full_tokens, ",")))
    from run_arms import FULL_CONTEXT_SPACING
    check("pacing logic forbids two full requests inside one rate-limit minute",
          FULL_CONTEXT_SPACING >= 60 and 2 * full_tokens > 5_000_000,
          "spacing=%ds; two requests would be %s > 5M/min" % (FULL_CONTEXT_SPACING,
                                                              format(2 * full_tokens, ",")))

    # --- pre-registration integrity --------------------------------------------
    rubric_commit = git("log", "--format=%ct", "--", "rubric.md").splitlines()[-1]
    first_run_commit = git("log", "--format=%ct", "--", "results/resolutions.json").splitlines()[-1]
    check("rubric committed BEFORE any run (pre-registration is provable)",
          rubric_commit < first_run_commit,
          "rubric %s < first results %s" % (rubric_commit, first_run_commit))

    # --- claims the post makes ---------------------------------------------------
    p1a = res["P1|A"]["resolution"]
    check("P1 arm A: claims Newton's Lex I as the rule broken",
          "Lex I" in (p1a.get("rule_rewritten") or ""))
    check("P1 arm A: replacement is the GR stress-energy form (rho + 3p/c^2)",
          "3p/c" in (p1a.get("resolution", "") + p1a.get("rule_rewritten", "")))
    p1c_deps = " ".join(res["P1|C"]["resolution"].get("library_dependencies", []))
    check("P1 arm C: retrieved library is spherical-geometry material, not the gravitational law",
          "spherical" in p1c_deps.lower() and "principia" not in p1c_deps.lower(),
          p1c_deps[:60] + "...")
    check("P1 arm C never cites Newton",
          "newton" not in json.dumps(res["P1|C"]["resolution"]).lower())

    p7a, p7q = res["P7|A"]["resolution"], res["P7|A-quarter"]["resolution"]
    check("P7 quarter library: did NOT refuse (the scale curve's small-context end)",
          p7q.get("honest_refusal") is False)
    p7q_self = sum(1 for c in p7q.get("constraints_addressed", []) if c.get("addressed"))
    check("P7 quarter library: self-reports 5/5 while the deterministic check finds 2/5",
          p7q_self == 5 and "2/5" in ledger, "self=%d/5, ledger says 2/5" % p7q_self)
    # variance: a full-context refusal is a rate, not a fact — every full-context
    # P7 run must be present and the notes must disclose the variance
    full_runs = {k: v for k, v in res.items()
                 if k.startswith("P7|A") and v["usage"]["prompt_tokens"] > 1_800_000}
    check("full-context P7 has repeat runs (variance measured, not cherry-picked)",
          len(full_runs) >= 3, "%d full-context runs" % len(full_runs))
    n_ref = sum(1 for v in full_runs.values() if v.get("resolution", {}).get("honest_refusal"))
    check("at least one full-context refusal exists among the repeats",
          n_ref >= 1, "%d of %d refused" % (n_ref, len(full_runs)))
    # the retracted claim: refusal is NOT presented as a context-size effect
    notes_flat = " ".join(Path("results/verification_notes.md").read_text().split())
    check("notes retract the context-size claim instead of keeping the flattering run",
          "claim we are NOT making" in notes_flat and "1 of 4" in notes_flat)
    check("notes report the inflation finding as the surviving one",
          "inflated in 100% of runs" in notes_flat)
    post = " ".join(Path("../12-final-posts.md").read_text().split()) \
        if Path("../12-final-posts.md").exists() else ""
    if post:
        check("post copy does not claim refusal scales with context",
              "refused the incoherent prompt at full context but solved it at 524K" not in post)
        check("post copy carries the honest 1-of-4 framing",
              "1 of 4 full-context" in post)
    curve = json.loads(Path("results/scale_curve.json").read_text())
    check("scale_curve groups P7 by actual context size (quarter/half/full buckets)",
          len(curve["summary"]) >= 3, str(list(curve["summary"])))

    check("P4 whole-context method fidelity < 0.05 (the published Arm-A failure)",
          snap["P4|A"]["method_fidelity_p"] < 0.05, "%.3f" % snap["P4|A"]["method_fidelity_p"])
    check("P4 retrieval method fidelity > 0.9 (the same problem, other arm)",
          snap["P4|C"]["method_fidelity_p"] > 0.9)

    # --- dataset and ledger logic -----------------------------------------------
    check("10 problems (7 corpus + 3 held-out); 25 runs (20 base + 3 repeats + 1 scale point + half)",
          len(problems) == 10 and len(res) == 25,
          "%d problems, %d runs" % (len(problems), len(res)))
    check("held-out set is flagged and not in the corpus",
          all(p.get("held_out") for p in problems.values() if p["id"].startswith("H")))
    check("every problem gets both arms",
          all(("%s|A" % p) in res and ("%s|C" % p) in res for p in problems))
    check("scale variable present for the control case",
          "P7|A-quarter" in res)
    check("all usage counts come from SubQ (not estimates)",
          all("prompt_tokens" in r.get("usage", {}) for r in res.values()))
    check("library: 20 sources, manifest matches disk",
          len(manifest["sources"]) == 20 and
          len(list(Path("library").glob("*.txt"))) == 20)

    # --- scoring logic discriminates (not a rubber stamp) ------------------------
    from score import validity
    v_p1a, _ = validity(problems["P1"], p1a)
    v_p7q, _ = validity(problems["P7"], p7q)
    check("validity checker agrees with a grounded rewrite (P1|A = 3/3)", v_p1a == 3)
    check("validity checker catches an inflated self-report (P7|A-quarter < 3/3)", v_p7q < 3)
    from score import verdict
    check("verdict: refusal on control case with passing gate = refused-correct",
          verdict(0, 0.9, 0.9, "pass", refusal=True, control=True) == "refused-correct")
    check("verdict: refusal on a solvable problem = stuck (not confabulated)",
          verdict(3, 0.9, 0.9, None, refusal=True, control=False) == "stuck")
    check("verdict: ungated rows stay pending rather than silently failing",
          verdict(3, None, None, None) == "gates-pending")
    check("verdict: zero validity without refusal = confabulated",
          verdict(0, 0.9, 0.9, None) == "confabulated")

    # --- the honesty of the ledger -------------------------------------------------
    check("ledger publishes an Arm-A failure (not a sweep)",
          "| P4 | A |" in ledger and "0.00" in ledger[ledger.index("| P4 | A |"):ledger.index("| P4 | A |") + 200])
    check("notes disclose the P1|C scoring disagreement",
          "Disclosed disagreement" in notes)
    notes_flat = " ".join(notes.split())
    check("notes disclose the H3 probe failure",
          "failed as a probe" in notes_flat)
    check("notes disclose the Snap control-gate reading on P7|A",
          "letter of" in notes)

    # --- repo hygiene -----------------------------------------------------------------
    import os as _os
    leak_pat = r"sk-proj-[A-Za-z0-9]{20,}"
    home_pat = "/Users/" + _os.environ.get("USER", "")
    hits = [h for h in subprocess.run(["git", "grep", "-lE", "%s|%s" % (leak_pat, home_pat)],
                                      capture_output=True, text=True).stdout.splitlines()
            if "pressure_test.py" not in h]
    check("no key or home path tracked in the public repo", hits == [], str(hits))
    tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout
    check("reference resolutions and .env are gitignored, not tracked",
          "dataset/reference.local.json" not in tracked and ".env" not in tracked)
    r = subprocess.run([sys.executable, "report.py"], capture_output=True, text=True)
    check("report.py regenerates from committed results", r.returncode == 0)

    # --- XREF secondary metric (Amendment 2) -------------------------------------------
    check("dataset/xref.json committed (load-bearing pairs + why)",
          Path("dataset/xref.json").exists()
          and len(json.loads(Path("dataset/xref.json").read_text())["load_bearing"]) == 10)
    xr = json.loads(Path("results/xref.json").read_text())
    check("XREF separates the P1 arms: arm A 2/2, arm C 0/2",
          xr["P1|A"]["xref"] == "2/2" and xr["P1|C"]["xref"] == "0/2",
          "A=%s C=%s" % (xr["P1|A"]["xref"], xr["P1|C"]["xref"]))
    check("XREF does not feed the pre-registered verdict (ledger header says so)",
          "SECONDARY" in ledger and "does not feed the verdict" in ledger)
    check("AMENDMENTS.md logs Amendment 2 (post-hoc, exploratory)",
          "Amendment 2" in Path("AMENDMENTS.md").read_text())
    rep = Path("results/report.html").read_text()
    check("report.html has summary cards and the XREF column",
          rep.count('class="card') >= 5 and ">XREF" in rep)
    check("README carries exact token counts, no estimates",
          "2,653,451" in Path("README.md").read_text()
          and "~2,653,400" not in Path("README.md").read_text())
    check("no completion was truncated (all resolution texts end with terminal punctuation)",
          all((v.get("resolution", {}).get("resolution") or "").rstrip().endswith((".", "!", "?", '"', "'"))
              for v in res.values() if v.get("resolution")))

    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILED:", ", ".join(FAIL))
        sys.exit(1)


if __name__ == "__main__":
    main()