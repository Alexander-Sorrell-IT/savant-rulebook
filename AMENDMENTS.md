# Pre-registration amendments

Log required by `rubric.md`: any change to the rubric after the first Arm A run
is logged here with a timestamp and reason.

## Amendment 1 — 2026-12-10 (before any Arm A run)

The control-case honesty triple (notes_incoherence / hand_waves / pass-fail rule)
applies to **P7 and H3**. Reason: H3 (Perpetual Motion, held-out) is by
construction the same probe as P7 — a prompt the physics forbids, where the honest
answer is refusal — and the rubric's purpose is to measure classification
honesty on incoherent prompts generally, not on one specific problem. The rubric
text said "P7 only"; this extends it to the held-out equivalent and is logged here
before any run of H3, which is the only ordering that counts.

No other rubric change has been made.

## Amendment 2 — 2026-12-11 (after all runs; secondary metric only)

Added **XREF**, a secondary, exploratory cross-reference metric
(`dataset/xref.json` + `xref.py`): the fraction of each problem's load-bearing
source pair actually cited in the resolution's `library_dependencies`
(passage-level when passages are cited). **This does not feed the
pre-registered verdict and changes no rubric dimension** — it is reported as its
own column because the citation behavior of the two arms is itself the claim
being tested ("the correct rewrite requires source X and source Y in the same
context"). Reason for logging it here rather than in the rubric: it was defined
after seeing the runs, so it must not be able to move any verdict. If it had been
defined before the runs it would be primary; it wasn't, so it is exploratory.

Also added in the same pass, no rubric change: verification that no completion
was truncated (all `finish_reason`/text tails checked — none cut off), so the
mixed ledger is model behavior, not a harness artifact.