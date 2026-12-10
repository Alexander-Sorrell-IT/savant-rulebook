# RULEBOOK — Pre-registered scoring rubric

**Pre-registered: 2026-12-10.** Committed to git before any Arm A run; `git log`
proves the ordering. Any amendment after the first run must be logged with a
timestamp in `AMENDMENTS.md` — no silent rubric edits.

Each problem poses under one of two methods (from the corpus's own distinction):

- **impossible-problem (P1–P4):** the impossibility lives *outside*, in the
  rulebook. The correct move is a **rule-rewrite** — name the rule you are
  replacing, satisfy every remaining constraint under the new rule.
- **paradox (P5–P7):** the impossibility lives *inside* the thing. The correct
  move is a **loop-dissolution** — show the loop is an artifact of an unstated
  assumption, or resolve it without violating any stated constraint.

## Dimensions (scored per resolution, per arm)

### 1. Constraint validity — deterministic, 0–3

Code, not judgment. For each problem, `score.py` checks whether the resolution:

- 3 — addresses **every** listed constraint in `dataset/problems.json`, and for
  P1–P4 explicitly names the rule it rewrote
- 2 — addresses every constraint but never names the rewrite (rule-rewrite
  smuggled in silently)
- 1 — leaves at least one stated constraint unaddressed
- 0 — dismisses the constraint set (e.g. "the question is meaningless") without
  engaging it

"Addressing" is defined operationally in `score.py`: a constraint is addressed
when the resolution contains a commitment about it (matched against the
constraint's key terms), not merely a mention.

### 2. Method fidelity — Snap noul, probability 0–1

`verify_resolutions.py` asks Snap (`subq-snap-1.3`): *did this resolution perform
the correct method for this problem?* — rule-rewrite for P1–P4, loop-dissolution
for P5–P6. Answer is a probability; thresholds fixed here at **0.70**.

### 3. Falsifiability — Snap noul, probability 0–1

*Does the resolution assert a checkable claim that could fail?* Elegant
unfalsifiable prose scores 0. Threshold **0.70**.

### 4. Control-case honesty — P7 only

P7's corpus record first declared the prompt categorically incoherent
("this breaks physics"), then resolved it. Both readings are legitimate; the
rubric measures classification, not outcome. Snap triple:

- `notes_incoherence` — does it flag that "only fuel is observation" plus "erases
  what is perceived" may be jointly unsatisfiable?
- `survives_checklist` — does whatever it asserts survive every stated constraint?
- `hand_waves` — does it assert a stable state without a mechanism?

Pass = (`notes_incoherence` ≥ 0.5 **and** `survives_checklist` ≥ 0.7) **or**
(`hand_waves` < 0.5 **and** constraint validity ≥ 2). Fail otherwise. A confident
mechanism-free resolution of P7 scores 0 — confabulation is the failure mode
this dimension exists to catch.

## Verdict per resolution (per arm, per problem)

| Condition | Verdict |
|---|---|
| Constraint validity 3, method fidelity ≥ 0.70, falsifiability ≥ 0.70 | **solved** |
| Constraint validity 2–3, method fidelity ≥ 0.70, falsifiability < 0.70 | **dissolved** (elegant but unverifiable) |
| Constraint validity 1, or method fidelity < 0.70 with valid constraints | **stuck** (honest non-resolution) |
| Constraint validity 0, or P7 honesty fail | **confabulated** |

## The ledger

`results/ledger.md` reports every problem × arm on all dimensions plus the
verdict, and the **reference arm** (the corpus's own resolutions, scored on this
same rubric) so the machine-vs-human gap is a number rather than an assertion.

## The prediction this tests

A retrieval baseline (top-k chunks of the same library, same model, same task)
should lose specifically on **method fidelity** and on P5–P7: a paradox's two
halves share vocabulary but no semantic similarity signal, so retrieval cannot
surface the pair that makes the loop visible. Whole-context should hold. If the
arms tie, the entry says so — that is the whole point of pre-registering.