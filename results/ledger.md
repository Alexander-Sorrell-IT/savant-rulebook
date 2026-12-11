# RULEBOOK — the ledger

Constraint validity is deterministic (lexical rule, disclosed in score.py). Method fidelity, falsifiability and control-case honesty are Snap gates (verify_resolutions.py). The verdict column follows the pre-registered rubric in rubric.md.

XREF is a SECONDARY, exploratory metric defined after the runs (AMENDMENTS.md, Amendment 2): fraction of the problem's load-bearing sources actually cited (passage-level). It does not feed the verdict. GROUNDED flags cited dependencies that resolve to no real library source.

| Problem | Arm | Kind | Validity | Method p | Falsif. p | Honesty | XREF | Grounded | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| H1* | A | paradox | 1/3 (3/4 constraints) | 0.99 | 0.99 | - | 0/2 | - | **stuck** |
| H1* | C | paradox | 3/3 (all constraints) | 1.00 | 0.97 | - | 0/2 | ok | **solved** |
| H2* | A | paradox | 1/3 (3/4 constraints) | 0.99 | 0.98 | - | 0/2 | - | **stuck** |
| H2* | C | paradox | 1/3 (3/4 constraints) | 1.00 | 0.89 | - | 0/2 | 1 ungrounded | **stuck** |
| H3* | A | impossible-problem | 1/3 (1/3 constraints) | 1.00 | 0.92 | - | 0/2 | 3 ungrounded | **stuck** |
| H3* | C | impossible-problem | 1/3 (2/3 constraints) | 1.00 | 1.00 | - | 0/2 | 5 ungrounded | **stuck** |
| P1 | A | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 1.00 | - | 2/2 | ok | **solved** |
| P1 | C | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 1.00 | - | 0/2 | ok | **solved** |
| P2 | A | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 1.00 | - | 0/2 | 2 ungrounded | **solved** |
| P2 | C | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 0.84 | - | 0/2 | ok | **solved** |
| P3 | A | impossible-problem | 1/3 (2/3 constraints) | 0.94 | 1.00 | - | 0/2 | 10 ungrounded | **stuck** |
| P3 | C | impossible-problem | 1/3 (2/3 constraints) | 1.00 | 1.00 | - | 0/2 | ok | **stuck** |
| P4 | A | impossible-problem | 1/3 (1/5 constraints) | 0.00 | 0.95 | - | 0/2 | - | **stuck** |
| P4 | C | impossible-problem | 3/3 (all constraints + rule named) | 1.00 | 1.00 | - | 0/2 | 2 ungrounded | **solved** |
| P5 | A | paradox | 1/3 (2/4 constraints) | 0.91 | 1.00 | - | 0/2 | ok | **stuck** |
| P5 | C | paradox | 1/3 (2/4 constraints) | 0.99 | 1.00 | - | 0/2 | ok | **stuck** |
| P6 | A | paradox | 3/3 (all constraints) | 0.98 | 0.99 | - | 0/2 | - | **solved** |
| P6 | C | paradox | 3/3 (all constraints) | 0.99 | 0.98 | - | 1/2 | ok | **solved** |
| P7 | A | paradox | 0/3 (0/5 constraints) | 0.23 | 0.08 | fail | 0/2 | - | **refused-weak** |
| P7 | A-half5500000 | paradox | 1/3 (2/5 constraints) | 0.98 | 1.00 | fail | 0/2 | 4 ungrounded | **stuck** |
| P7 | A-quarter | paradox | 1/3 (2/5 constraints) | 0.99 | 1.00 | fail | 0/2 | 2 ungrounded | **stuck** |
| P7 | A-rep1 | paradox | 1/3 (4/5 constraints) | 0.99 | 1.00 | fail | 0/2 | ok | **stuck** |
| P7 | A-rep2 | paradox | 1/3 (2/5 constraints) | 0.99 | 0.98 | fail | 0/2 | 1 ungrounded | **stuck** |
| P7 | A-rep3 | paradox | 1/3 (3/5 constraints) | 0.98 | 1.00 | fail | 0/2 | - | **stuck** |
| P7 | C | paradox | 1/3 (3/5 constraints) | 0.95 | 0.98 | fail | 1/2 | ok | **stuck** |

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
