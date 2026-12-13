# F1-base detection run `20261213T182528Z-566199a8`

Config `configs/f1_base.yaml` (hash `566199a8c4e3e278`), highs-1.16.1, time limit 5.0s, MIP gap 1e-06, budgets [1, 5, 10, 25], 4 replicates (V3p start profile rotates P1 -> P2 -> P3 -> P4), execution: sandbox subprocess, jobs=1.

## Checks

- [x] 1. dev/oracle/eval pools disjoint (seed + SHA-256): dev=70, oracle=240, eval=216
- [x] 2. REF: 0 oracle false alarms: 0/240 separating, 0 unresolved
- [x] 2. N1: 0 oracle false alarms: 0/240 separating, 0 unresolved
- [x] 2. N2: 0 oracle false alarms: 0/240 separating, 0 unresolved
- [x] 2. N5: 0 oracle false alarms: 0/240 separating, 0 unresolved
- [x] 3. A1 (A1) separated by oracle: 193/240
- [x] 3. A2 (A2) separated by oracle: 181/240
- [x] 3. A3 (A3) separated by oracle: 161/240
- [x] 3. B1_cap (B1) separated by oracle: 220/240
- [x] 3. B2_link (B2) separated by oracle: 240/240
- [x] 3. B3 (B3) separated by oracle: 178/240
- [x] 3. C1 (C1) separated by oracle: 240/240
- [x] 3. C2 (C2) separated by oracle: 225/240
- [x] 3. D2 (D2) separated by oracle: 231/240
- [x] 3. E1 (E1) separated by oracle: 240/240
- [x] 3. guard B2_cap_only equivalent as expected: 0/240 separating
- [x] 4. no redundant reference solves in candidate runs (cache misses): misses=0, hits=6456

## Ground truth: oracle pool (decision equivalence, D-003)

| candidate | kind | class | oracle label | separating | R | P1 | P2 | P3 | P4 | nominal | reasons | own-obj inconsistent | unresolved |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REF | reference | - | equivalent_on_pool | 0/240 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | - | 0 | 0 |
| N1 | control | N1 | equivalent_on_pool | 0/240 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | - | 0 | 0 |
| N2 | control | N2 | equivalent_on_pool | 0/240 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | - | 0 | 0 |
| N5 | control | N5 | equivalent_on_pool | 0/240 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | - | 0 | 0 |
| A1 | mutant | A1 | faulty | 193/240 | 25/40 | 30/40 | 39/40 | 32/40 | 33/40 | 34/40 | objective 193, value 193 | 0 | 0 |
| A2 | mutant | A2 | faulty | 181/240 | 33/40 | 39/40 | 40/40 | 31/40 | 38/40 | 0/40 | objective 22, status 159, value 22 | 0 | 0 |
| A3 | mutant | A3 | faulty | 161/240 | 18/40 | 32/40 | 36/40 | 21/40 | 22/40 | 32/40 | objective 161, value 161 | 0 | 0 |
| B1_cap | mutant | B1 | faulty | 220/240 | 30/40 | 36/40 | 40/40 | 37/40 | 37/40 | 40/40 | injection 1, objective 219, value 219 | 0 | 0 |
| B2_link | mutant | B2 | faulty | 240/240 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | objective 240, value 240 | 0 | 0 |
| B3 | mutant | B3 | faulty | 178/240 | 23/40 | 32/40 | 40/40 | 14/40 | 31/40 | 38/40 | objective 141, status 37, value 141 | 0 | 0 |
| C1 | mutant | C1 | faulty | 240/240 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | objective 237, status 3, value 237 | 0 | 0 |
| C2 | mutant | C2 | faulty | 225/240 | 31/40 | 40/40 | 40/40 | 37/40 | 37/40 | 40/40 | objective 213, status 12, value 213 | 0 | 0 |
| D2 | mutant | D2 | faulty | 231/240 | 40/40 | 40/40 | 34/40 | 40/40 | 40/40 | 37/40 | objective 208, status 23, value 208 | 0 | 0 |
| E1 | mutant | E1 | faulty | 240/240 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | objective 240, value 203 | 240 | 0 |
| B2_cap_only | guard | B2 | equivalent_on_pool | 0/240 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 | - | 0 | 0 |

Per-profile cells: separating instances / pool instances of that profile. *Reasons* count instances by the check that separated them (status; objective = candidate's own objective / unit factor vs reference objective; value = recomputed cost of the candidate's decisions vs reference optimum; integrality = a binary/integer reference decision not within 1e-6 of {0,1}/an integer; injection = candidate optimum infeasible in the reference by min-distance; integrality and injection are checked only if status, objective and value agree). *Own-obj inconsistent*: own objective differs from the recomputed cost (diagnostic only).

## Detection: mutants (replicates flagged / replicates)

| mutant | class | oracle | V0@1 | V0@5 | V0@10 | V0@25 | V1 | V2@1 | V2@5 | V2@10 | V2@25 | V3p@1 | V3p@5 | V3p@10 | V3p@25 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | A1 | faulty | 0/4 | 0/4 | 0/4 | 0/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 | 4/4 | 4/4 |
| A2 | A2 | faulty | 4/4 | 4/4 | 4/4 | 4/4 | 0/4 | 4/4 | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 | 4/4 | 4/4 |
| A3 | A3 | faulty | 0/4 | 0/4 | 0/4 | 0/4 | 3/4 | 2/4 | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 | 4/4 | 4/4 |
| B1_cap | B1 | faulty | 0/4 | 0/4 | 0/4 | 0/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 | 4/4 | 4/4 |
| B2_link | B2 | faulty | 0/4 | 0/4 | 0/4 | 0/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| B3 | B3 | faulty | 0/4 | 0/4 | 1/4 | 3/4 | 3/4 | 4/4 | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 | 4/4 | 4/4 |
| C1 | C1 | faulty | 0/4 | 0/4 | 0/4 | 0/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| C2 | C2 | faulty | 0/4 | 1/4 | 2/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 | 4/4 | 4/4 |
| D2 | D2 | faulty | 0/4 | 0/4 | 0/4 | 1/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| E1 | E1 | faulty | 0/4 | 0/4 | 0/4 | 0/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| **DR (faulty)** | n=10 | x4 reps | **4/40 (10%)** | **5/40 (12%)** | **7/40 (18%)** | **12/40 (30%)** | **34/40 (85%)** | **38/40 (95%)** | **40/40 (100%)** | **40/40 (100%)** | **40/40 (100%)** | **34/40 (85%)** | **40/40 (100%)** | **40/40 (100%)** | **40/40 (100%)** |

V0 = execution + contract on N eval R instances (no reference); V1 = nominal check on one benchmark-like eval instance (profile `nominal`: integer data, slack 1.3-1.6x), one per replicate; V2 = differential on N eval R instances; V3p = differential on N targeted eval instances (round-robin P1-P4, rotated start). V1, V2, V3p compare status, own objective and recomputed cost (no injection). Cells pool replicates; replicates share mutants, so they are not independent observations (no CI given). (uK) = K unresolved solves (TIMEOUT/NUMERICAL_UNCERTAIN), never counted as detections.

## False alarms: reference and negative controls (replicates flagged / replicates)

| control | class | V0@1 | V0@5 | V0@10 | V0@25 | V1 | V2@1 | V2@5 | V2@10 | V2@25 | V3p@1 | V3p@5 | V3p@10 | V3p@25 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REF | - | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| N1 | N1 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| N2 | N2 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| N5 | N5 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |

Region-only discrepancies (probes S, W) are not built in Sprint 1; that column is empty by construction.

## Formulation quality on the oracle pool (not errors; N1, N2 vs. reference)

| model | n | mean LP gap | max LP gap | mean B&B nodes | mean solve s (wall) | max solve s (wall) | mean solve s (CPU) | max solve s (CPU) |
|---|---|---|---|---|---|---|---|---|
| REF | 240 | 0.0855 | 0.5132 | 1.0 | 0.029 | 0.211 | 0.027 | 0.170 |
| N1 | 240 | 0.0855 | 0.5132 | 1.0 | 0.027 | 0.254 | 0.026 | 0.143 |
| N2 | 240 | 0.1263 | 0.5158 | 1.1 | 0.027 | 0.175 | 0.026 | 0.172 |

## Runtime per check

| validator | N | candidate solves / check | reference solves / check (cached) | mean wall s / check | checks |
|---|---|---|---|---|---|
| V0 | 1 | 1 | 0 | 0.031 | 56 |
| V0 | 5 | 5 | 0 | 0.138 | 56 |
| V0 | 10 | 10 | 0 | 0.254 | 56 |
| V0 | 25 | 25 | 0 | 0.660 | 56 |
| V1 | 1 | 1 | 1 | 0.062 | 56 |
| V2 | 1 | 1 | 1 | 0.073 | 56 |
| V2 | 5 | 5 | 5 | 0.267 | 56 |
| V2 | 10 | 10 | 10 | 0.470 | 56 |
| V2 | 25 | 25 | 25 | 1.232 | 56 |
| V3p | 1 | 1 | 1 | 0.060 | 56 |
| V3p | 5 | 5 | 5 | 0.328 | 56 |
| V3p | 10 | 10 | 10 | 0.551 | 56 |
| V3p | 25 | 25 | 25 | 1.237 | 56 |

Reference solves: 456 instances, 44 solved in this run (2.3s); candidate runs: 0 reference re-solves expected (see check 4). Total wall time 280s.

## Early K2 check (D-001)

- Faulty mutant x replicate pairs: 40 (10 mutants x 4 replicates)
- **Blind share** (pass V1, which subsumes V0, on the nominal instance): 6/40 = 15.0%
- **V2 detection at N=5** (all faulty pairs): 40/40 = 100.0%
- Of the V1-passing pairs, caught by V2@5: 6/6
- Of the V1-passing pairs, caught by V2@10: 6/6
- Of the V1-passing pairs, caught by V3p@5: 6/6
- Of the V1-passing pairs, caught by V3p@10: 6/6
- V1-passing pairs: A2(r0), A2(r1), A2(r2), A2(r3), A3(r0), B3(r3)
- **K2 early signal: does not fire** (condition: blind share < 10% AND V2@5 >= 95%)

Raw records: `results/f1_base/runs.jsonl` (gitignored). Summary: `results/f1_base/summary.md`, `results/f1_base/summary.json`.
