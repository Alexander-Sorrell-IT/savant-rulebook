# RULEBOOK

**A long-context harness for impossible problems and paradoxes.** Built for
[The Contextmaxxing Competition](https://subq.ai/contextmax).

Point a whole public-domain library at ten cold impossible problems and paradoxes
in **one SubQ Savant request** — Newton, Einstein, Maxwell, Kant, Hume, Spinoza,
Boole, Darwin, Plato, Hobbes, Flatland, 20 sources, **2,653,451 prompt tokens**
(SubQ's own `usage.prompt_tokens`) — and ask for a resolution under two distinct
methods: **rewrite the rule** (the impossibility lives outside, in the rulebook)
or **dissolve the loop** (the impossibility lives inside the thing). Then run the
identical problems through a BM25 retrieval baseline on the same model, score every
resolution, and publish the ledger — solved, dissolved, stuck, refused —
**including the runs where the whole-context arm lost**.

**[→ Live ledger: `results/report.html`](results/report.html)** ·
**[→ Demo video (73s rendered replay): `results/demo.mp4`](results/demo.mp4)** ·
**[→ Verification notes (what we retracted and why): `results/verification_notes.md`](results/verification_notes.md)**

## What the ledger shows

- **The cross-reference that only whole context can make.** P1 (a universe whose
  masses repel yet forms stable structure): arm A rewrote Newton's Lex I into
  Einstein's stress-energy form, citing **both load-bearing sources (XREF 2/2)**.
  Arm C's retrieval surfaced Einstein's *spherical-geometry* passages and built a
  closed universe on them — **XREF 0/2**. Same rubric verdict (solved), different
  universe. The XREF column (secondary, exploratory — Amendment 2) makes the
  difference mechanical instead of rhetorical.
- **The control case, measured honestly.** P7 was run 7 times across 3 context
  sizes. Full context refused **1 of 4** runs; in **all 6 resolving runs** the model
  self-reported 5/5 constraints satisfied while the deterministic checker found
  2/5–4/5. We first read refusal as a context-size effect, ran the repeats, and
  **retracted the claim in public** — it's in `results/verification_notes.md`.
- **Published losses.** Whole-context failed P4 (method fidelity 0.004) and stalled
  on H1 where retrieval solved it. An instrument that only reports wins isn't one.

## How it uses Savant

Savant (`subq-savant-1.4`, pinned) reads the entire library in a single request —
no chunking, no embeddings, no retrieval; the repo contains no vector store and
no similarity search. The task is joint-distribution work by construction: the
correct rewrite of P1 requires Newton and Einstein *in the same context*.
Retrieval's top-k holds one half of the pair and cannot hold the other.

## Scoring (pre-registered)

Ten problems: seven from a private record of cold impossible problems and
paradoxes (four rule-rewrites, three loops) and three held-out classics the
corpus never saw (Ship of Theseus, the Unexpected Hanging, Perpetual Motion).
Every resolution is scored on **constraint validity computed from the resolution
text (code, not judgment — `score.py`)**, with method fidelity, falsifiability
and control-case honesty as Snap gates (`verify_resolutions.py`), thresholds
fixed in `rubric.md` *before* any run — `git log` and `AMENDMENTS.md` prove the
ordering. `pressure_test.py` re-verifies every committed artifact (38 checks).

## Honest limits

- **The library is what it is:** 19th/early-20th-century public-domain physics,
  mathematics and philosophy — the honest corpus available without licensing, not
  the ideal corpus per problem. The retrieval baseline is BM25 with disclosed
  query terms; a stronger retriever would narrow the gap.
- **Snap gates are probabilistic.** Only constraint validity is deterministic;
  the ledger labels which is which on every row.
- **Reference resolutions stay local.** The private record's own resolutions are
  scored as a comparison column but are not published; the repo carries outcomes
  only.
- **No truncation artifacts:** every completion's tail was checked — none were
  cut off, so the mixed ledger is model behavior, not a harness bug.

## Reproduce

```
python3 build_library.py --out library      # 20 PD sources, stripped, ~11MB
python3 calibrate_library.py                # measure chars/token vs SubQ's tokenizer
python3 run_arms.py                         # all problems, both arms (~2h, checkpointed)
python3 run_arms.py --scale-variable P7     # quarter-library re-pose
python3 verify_resolutions.py               # Snap gates
python3 xref.py                             # secondary XREF metric -> results/xref.json
python3 score.py                            # deterministic scoring -> results/ledger.md
python3 report.py                           # results/report.html
python3 render_demo.py                      # results/demo.mp4 (rendered replay)
python3 pressure_test.py                    # verify every artifact
```

Requires `SUBQ_API_KEY` in `.env` (gitignored). The corpus is committed for
reproducibility; every artifact's token counts come from SubQ's
`usage.prompt_tokens`, not estimates.

## Companion entry

The same honesty gate is demonstrated in
[Agent Session Auditor](https://github.com/Alexander-Sorrell-IT/savant-session-auditor):
a 2,561,048-token audit of 85 agent session logs whose first run produced a false
positive, rejected by Snap on probability and falsified by a committed
deterministic check.
