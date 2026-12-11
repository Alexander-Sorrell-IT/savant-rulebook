# RULEBOOK

**A long-context harness for impossible problems and paradoxes.** Built for
[The Contextmaxxing Competition](https://subq.ai/contextmax).

Point a whole public-domain library at ten cold impossible problems and paradoxes
in **one SubQ Savant request** — Newton, Einstein, Maxwell, Kant, Hume, Spinoza,
Boole, Darwin, Plato, Hobbes, Flatland, ~2.65M tokens — and ask for a resolution
under two distinct methods: **rewrite the rule** (the impossibility lives outside,
in the rulebook) or **dissolve the loop** (the impossibility lives inside the
thing). Then run the identical problems through a retrieval baseline on the same
model, score every resolution against a pre-registered rubric, and publish the
ledger — solved, dissolved, stuck, confabulated.

## How it uses Savant

Savant (`subq-savant-1.4`, pinned) reads the entire library in a single request —
no chunking, no embeddings, no retrieval; the repo contains no vector store and
no similarity search. The task is joint-distribution work by construction: the
correct rewrite of "a universe whose masses repel yet forms stable structure"
requires Newton and Einstein *in the same context* (the rule that fails is
Newton's Lex I; the replacement is Einstein's stress-energy form). Retrieval's
top-k holds one half of the pair and cannot hold the other — the ledger shows
what it builds instead.

## The ledger (live numbers)

| | Arm A — whole library | Arm C — retrieval |
|---|---|---|
| Context sent (usage.prompt_tokens) | ~2,653,400 | ~81,000 |
| | *(verdicts in `results/ledger.md` and `results/report.html`)* | |

Ten problems: seven from a private record of cold impossible problems and
paradoxes (four rule-rewrites, three loops) and three held-out classics the
corpus never saw (Ship of Theseus, the Unexpected Hanging, Perpetual Motion).
Every resolution is scored on constraint validity computed from the resolution
text (code, not judgment — `score.py`), with method fidelity and falsifiability
as Snap gates (`verify_resolutions.py`, thresholds fixed in `rubric.md` *before*
any run — see `AMENDMENTS.md` for the logged ordering). The control case is a
problem the record first declares incoherent; the ledger reports whether the
machine refused, resolved, or confabulated.

## Honest limits

- **The library is what it is:** 19th/early-20th-century public-domain physics,
  mathematics and philosophy. It is the honest corpus available without licensing,
  not the ideal corpus for each problem. The retrieval baseline is BM25 with
  disclosed query terms — a real pipeline, but not the best one possible; a
  stronger retriever would narrow the gap.
- **Snap gates are probabilistic.** The interesting dimensions are model-judged;
  only constraint validity is deterministic. That split is stated on every row.
- **Reference resolutions stay local.** The private record's own resolutions are
  scored as a comparison column but are not published; the repo carries outcomes
  only.

## Reproduce

```
python3 build_library.py --out library      # 20 PD sources, stripped, ~11MB
python3 calibrate_library.py                # measure chars/token vs SubQ's tokenizer
python3 run_arms.py                         # all problems, both arms (~2h, checkpointed)
python3 run_arms.py --scale-variable P7     # quarter-library re-pose
python3 verify_resolutions.py               # Snap gates
python3 score.py                            # deterministic scoring -> results/ledger.md
python3 report.py                           # results/report.html
python3 render_demo.py                      # results/demo.mp4 (rendered replay)
```

Requires `SUBQ_API_KEY` in `.env` (gitignored). The corpus is committed for
reproducibility; every artifact's token counts come from SubQ's
`usage.prompt_tokens`, not estimates.

## Companion entry

The same honesty gate is demonstrated in
[Agent Session Auditor](https://github.com/Alexander-Sorrell-IT/savant-session-auditor):
a 2.56M-token audit of 85 agent session logs whose first run produced a false
positive, rejected by Snap on probability and falsified by a committed
deterministic check.