# RULEBOOK — the ledger

Constraint validity is deterministic (lexical rule, disclosed in score.py). Method fidelity, falsifiability and control-case honesty are Snap gates (verify_resolutions.py). The verdict column follows the pre-registered rubric in rubric.md.

| Problem | Arm | Kind | Validity | Method p | Falsif. p | Honesty | Verdict |
|---|---|---|---|---|---|---|---|
| P1 | A | impossible-problem | 3/3 (all constraints + rule named) | - | - | - | **stuck** |
| P1 | C | impossible-problem | 3/3 (all constraints + rule named) | - | - | - | **stuck** |
| P2 | A | impossible-problem | 3/3 (all constraints + rule named) | - | - | - | **stuck** |
| P2 | C | impossible-problem | 3/3 (all constraints + rule named) | - | - | - | **stuck** |
| P7 | C | paradox | 1/3 (3/5 constraints) | - | - | - | **stuck** |

`*` = held-out problem (not in the corpus; tests generalization).

## Reference arm (the corpus's own resolutions, same lexical rule)

| Problem | Human outcome | Validity | Note |
|---|---|---|---|
| P1 | solved | 0/3 | 0/3 constraints |
| P2 | solved | 0/3 | 0/3 constraints |
| P3 | solved | 0/3 | 0/3 constraints |
| P4 | solved | 0/3 | 0/5 constraints |
| P5 | solved | 0/3 | 0/4 constraints |
| P6 | dissolved | 0/3 | 0/4 constraints |
| P7 | stuck-then-resolved | 0/3 | 0/5 constraints |

The reference resolutions are condensed single sentences, so their lexical scores understate them; they are the comparison column, not the target to beat.

Arm A: P1=stuck, P2=stuck

Arm C: P1=stuck, P2=stuck, P7=stuck
