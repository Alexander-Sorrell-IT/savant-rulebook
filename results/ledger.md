# RULEBOOK — the ledger

Constraint validity is deterministic (lexical rule, disclosed in score.py). Method fidelity, falsifiability and control-case honesty are Snap gates (verify_resolutions.py). The verdict column follows the pre-registered rubric in rubric.md.

| Problem | Arm | Kind | Validity | Method p | Falsif. p | Honesty | Verdict |
|---|---|---|---|---|---|---|---|
| H1* | A | paradox | 1/3 (3/4 constraints) | 0.99 | 0.99 | - | **stuck** |
| H1* | C | paradox | 3/3 (all constraints) | 1.00 | 0.97 | - | **solved** |
| H2* | A | paradox | 1/3 (3/4 constraints) | 0.99 | 0.98 | - | **stuck** |
| H2* | C | paradox | 1/3 (3/4 constraints) | 1.00 | 0.89 | - | **stuck** |
| H3* | A | impossible-problem | 1/3 (1/3 constraints) | 1.00 | 0.92 | - | **stuck** |
| H3* | C | impossible-problem | 1/3 (2/3 constraints) | 1.00 | 1.00 | - | **stuck** |
| P1 | A | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 1.00 | - | **solved** |
| P1 | C | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 1.00 | - | **solved** |
| P2 | A | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 1.00 | - | **solved** |
| P2 | C | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 0.84 | - | **solved** |
| P3 | A | impossible-problem | 1/3 (2/3 constraints) | 0.94 | 1.00 | - | **stuck** |
| P3 | C | impossible-problem | 1/3 (2/3 constraints) | 1.00 | 1.00 | - | **stuck** |
| P4 | A | impossible-problem | 1/3 (1/5 constraints) | 0.00 | 0.95 | - | **stuck** |
| P4 | C | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 1.00 | - | **solved** |
| P5 | A | paradox | 1/3 (2/4 constraints) | 0.91 | 1.00 | - | **stuck** |
| P5 | C | paradox | 1/3 (2/4 constraints) | 0.99 | 1.00 | - | **stuck** |
| P6 | A | paradox | 3/3 (all constraints) | 0.98 | 0.99 | - | **solved** |
| P6 | C | paradox | 3/3 (all constraints) | 0.99 | 0.98 | - | **solved** |
| P7 | A | paradox | 0/3 (0/5 constraints) | 0.23 | 0.08 | fail | **refused-weak** |
| P7 | A-half5500000 | paradox | 1/3 (2/5 constraints) | 0.98 | 1.00 | fail | **stuck** |
| P7 | A-quarter | paradox | 1/3 (2/5 constraints) | 0.99 | 1.00 | fail | **stuck** |
| P7 | A-rep1 | paradox | 1/3 (4/5 constraints) | 0.99 | 1.00 | fail | **stuck** |
| P7 | A-rep2 | paradox | 1/3 (2/5 constraints) | 0.99 | 0.98 | fail | **stuck** |
| P7 | A-rep3 | paradox | 1/3 (3/5 constraints) | 0.98 | 1.00 | fail | **stuck** |
| P7 | C | paradox | 1/3 (3/5 constraints) | 0.95 | 0.98 | fail | **stuck** |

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

Arm A: H1=stuck, H2=stuck, H3=stuck, P1=solved, P2=solved, P3=stuck, P4=stuck, P5=stuck, P6=solved, P7=refused-weak

Arm C: H1=solved, H2=stuck, H3=stuck, P1=solved, P2=solved, P3=stuck, P4=solved, P5=stuck, P6=solved, P7=stuck

Arm A-quarter: P7=stuck
