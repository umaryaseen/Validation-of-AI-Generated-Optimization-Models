# F1 + F2 mutant run `20261213T231257Z-a7f7676d`

Config `configs/f1_f2_mutants.yaml` (hash `a7f7676dfe3a6bae`), highs-1.16.1, time limit 5.0s, MIP gap 1e-06; specs F1-base, F1-a, F1-b, F1-c, F2-base, F2-a, F2-b, F2-c; budgets [1, 5, 10, 25], 4 replicates (V3 start profile rotated per replicate over each spec's applicable P1-P7); probes X, S, W on at N <= 10 (5 witnesses; only on value-passing instances: True); execution: sandbox subprocess, jobs=8. Wall time 1957s (references and witnesses 9s, candidates 1939s).

## Checks (134/134 pass)

- [x] 1. F1-base: dev/oracle/eval pools disjoint (seed + SHA-256): dev=80, oracle=220, eval=204
- [x] 1. F1-base: every instance valid and feasible by construction (certificate): 504 instances
- [x] 1. F1-base: oracle pool >= 200 instances: 220
- [x] 1. F1-a: dev/oracle/eval pools disjoint (seed + SHA-256): dev=90, oracle=250, eval=224
- [x] 1. F1-a: every instance valid and feasible by construction (certificate): 564 instances
- [x] 1. F1-a: oracle pool >= 200 instances: 250
- [x] 1. F1-b: dev/oracle/eval pools disjoint (seed + SHA-256): dev=90, oracle=250, eval=224
- [x] 1. F1-b: every instance valid and feasible by construction (certificate): 564 instances
- [x] 1. F1-b: oracle pool >= 200 instances: 250
- [x] 1. F1-c: dev/oracle/eval pools disjoint (seed + SHA-256): dev=80, oracle=220, eval=204
- [x] 1. F1-c: every instance valid and feasible by construction (certificate): 504 instances
- [x] 1. F1-c: oracle pool >= 200 instances: 220
- [x] 1. F2-base: dev/oracle/eval pools disjoint (seed + SHA-256): dev=90, oracle=250, eval=224
- [x] 1. F2-base: every instance valid and feasible by construction (certificate): 564 instances
- [x] 1. F2-base: oracle pool >= 200 instances: 250
- [x] 1. F2-a: dev/oracle/eval pools disjoint (seed + SHA-256): dev=90, oracle=250, eval=224
- [x] 1. F2-a: every instance valid and feasible by construction (certificate): 564 instances
- [x] 1. F2-a: oracle pool >= 200 instances: 250
- [x] 1. F2-b: dev/oracle/eval pools disjoint (seed + SHA-256): dev=100, oracle=280, eval=216
- [x] 1. F2-b: every instance valid and feasible by construction (certificate): 596 instances
- [x] 1. F2-b: oracle pool >= 200 instances: 280
- [x] 1. F2-c: dev/oracle/eval pools disjoint (seed + SHA-256): dev=100, oracle=280, eval=216
- [x] 1. F2-c: every instance valid and feasible by construction (certificate): 596 instances
- [x] 1. F2-c: oracle pool >= 200 instances: 280
- [x] 2. F1-base: every reference OPTIMAL: 504 references
- [x] 2. F1-base: reference CPU time < 1.5 s (parallel precompute, 8 workers): worst 0.265s
- [x] 2. F1-a: every reference OPTIMAL: 564 references
- [x] 2. F1-a: reference CPU time < 1.5 s (parallel precompute, 8 workers): worst 0.406s
- [x] 2. F1-b: every reference OPTIMAL: 564 references
- [x] 2. F1-b: reference CPU time < 1.5 s (parallel precompute, 8 workers): worst 0.238s
- [x] 2. F1-c: every reference OPTIMAL: 504 references
- [x] 2. F1-c: reference CPU time < 1.5 s (parallel precompute, 8 workers): worst 0.875s
- [x] 2. F2-base: every reference OPTIMAL: 564 references
- [x] 2. F2-base: reference CPU time < 1.5 s (parallel precompute, 8 workers): worst 0.766s
- [x] 2. F2-a: every reference OPTIMAL: 564 references
- [x] 2. F2-a: reference CPU time < 1.5 s (parallel precompute, 8 workers): worst 1.039s
- [x] 2. F2-b: every reference OPTIMAL: 596 references
- [x] 2. F2-b: reference CPU time < 1.5 s (parallel precompute, 8 workers): worst 0.473s
- [x] 2. F2-c: every reference OPTIMAL: 596 references
- [x] 2. F2-c: reference CPU time < 1.5 s (parallel precompute, 8 workers): worst 0.383s
- [x] 3. F1-base/REF: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-base/REF: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-base/N1: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-base/N1: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-base/N2: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-base/N2: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-base/N4: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-base/N4: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-base/N5: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-base/N5: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 5. F1-base: every mutant separated by the oracle pool: 16/16 separated
- [x] 5. guard F1-base/B2_cap_only equivalent as expected: 0/220 separating
- [x] 3. F1-a/REF: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-a/REF: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-a/N1: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-a/N1: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-a/N2: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-a/N2: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-a/N4: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-a/N4: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-a/N5: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-a/N5: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 5. F1-a: every mutant separated by the oracle pool: 12/12 separated
- [x] 3. F1-b/REF: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-b/REF: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-b/N1: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-b/N1: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-b/N2: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-b/N2: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-b/N4: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-b/N4: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-b/N5: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F1-b/N5: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 5. F1-b: every mutant separated by the oracle pool: 14/14 separated
- [x] 3. F1-c/REF: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-c/REF: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-c/N1: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-c/N1: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-c/N2: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-c/N2: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-c/N4: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-c/N4: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F1-c/N5: 0 oracle false alarms: 0/220 separating, 0 unresolved
- [x] 4. F1-c/N5: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 5. F1-c: every mutant separated by the oracle pool: 12/12 separated
- [x] 5. guard F1-c/A1_y_lnk equivalent as expected: 0/220 separating
- [x] 3. F2-base/REF: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-base/REF: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-base/N1: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-base/N1: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-base/N2: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-base/N2: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-base/N3: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-base/N3: region-only flags expected (W), none on V0-V3: region-only 82 ({'W.infeasible': 80, 'X.r2c_infeasible': 2}), strict 0
- [x] 3. F2-base/N4: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-base/N4: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-base/N5: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-base/N5: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 5. F2-base: every mutant separated by the oracle pool: 16/16 separated
- [x] 3. F2-a/REF: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-a/REF: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-a/N1: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-a/N1: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-a/N2: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-a/N2: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-a/N4: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-a/N4: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-a/N5: 0 oracle false alarms: 0/250 separating, 0 unresolved
- [x] 4. F2-a/N5: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 5. F2-a: every mutant separated by the oracle pool: 12/12 separated
- [x] 3. F2-b/REF: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-b/REF: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-b/N1: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-b/N1: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-b/N2: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-b/N2: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-b/N4: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-b/N4: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-b/N5: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-b/N5: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 5. F2-b: every mutant separated by the oracle pool: 12/12 separated
- [x] 3. F2-c/REF: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-c/REF: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-c/N1: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-c/N1: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-c/N2: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-c/N2: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-c/N4: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-c/N4: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 3. F2-c/N5: 0 oracle false alarms: 0/280 separating, 0 unresolved
- [x] 4. F2-c/N5: 0 strict false alarms (V0-V3, X, S, W): validators {'V0@25': [0, 4], 'V1': [0, 4], 'V2@25': [0, 4], 'V3@25': [0, 4]}, probes {'X': [0, 80, 0], 'S': [0, 80, 0], 'W': [0, 80, 0]}
- [x] 5. F2-c: every mutant separated by the oracle pool: 12/12 separated
- [x] 6. F2-a D2_tight (demand-tightened constant) is a real D2 error: 53/250 separating ({'status': 12, 'value': 41, 'objective': 41})
- [x] 7. no reference re-solves in candidate runs (cache misses): misses=0, hits=105202

## Oracle separation (ground truth, decision equivalence, D-003)

| spec | oracle n | mutants | separated | equivalent on pool | median sep. share | lowest sep. share | controls oracle-clean | guards as expected |
|---|---|---|---|---|---|---|---|---|
| F1-base | 220 | 16 | 16/16 | none | 94% | A3 64.5% | 5/5 | 1/1 |
| F1-a | 250 | 12 | 12/12 | none | 66% | B1_impl 34.0% | 5/5 | - |
| F1-b | 250 | 14 | 14/14 | none | 74% | B1_min 5.2% | 5/5 | - |
| F1-c | 220 | 12 | 12/12 | none | 98% | B3_min2 14.1% | 5/5 | 1/1 |
| F2-base | 250 | 16 | 16/16 | none | 99% | C3_I0 48.4% | 6/6 | - |
| F2-a | 250 | 12 | 12/12 | none | 100% | D2_tight 21.2% | 5/5 | - |
| F2-b | 280 | 12 | 12/12 | none | 100% | B1_inc 46.8% | 5/5 | - |
| F2-c | 280 | 12 | 12/12 | none | 99% | B1_card 33.2% | 5/5 | - |

Separation share = separating oracle instances / oracle pool size. Full per-candidate table at the end.

## Detection by class, F1 (mutant x replicate pairs flagged / pairs; value comparison)

| class | faulty mutants | V1 | V2@1 | V2@5 | V2@10 | V2@25 | V3@1 | V3@5 | V3@10 | V3@25 |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 4 | 16/16 | 13/16 | 16/16 | 16/16 | 16/16 | 13/16 | 16/16 | 16/16 | 16/16 |
| A2 | 2 | 0/8 | 8/8 | 8/8 | 8/8 | 8/8 | 7/8 | 8/8 | 8/8 | 8/8 |
| A3 | 4 | 12/16 | 7/16 | 13/16 | 16/16 | 16/16 | 10/16 | 16/16 | 16/16 | 16/16 |
| B1 | 6 | 13/24 | 13/24 | 17/24 | 19/24 | 23/24 | 15/24 | 19/24 | 20/24 | 22/24 |
| B2 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| B3 | 2 | 3/8 | 5/8 | 7/8 | 7/8 | 7/8 | 4/8 | 5/8 | 6/8 | 8/8 |
| C1 | 4 | 13/16 | 14/16 | 16/16 | 16/16 | 16/16 | 14/16 | 16/16 | 16/16 | 16/16 |
| C2 | 4 | 11/16 | 12/16 | 12/16 | 12/16 | 15/16 | 12/16 | 12/16 | 13/16 | 15/16 |
| C3 | 4 | 12/16 | 13/16 | 16/16 | 16/16 | 16/16 | 14/16 | 16/16 | 16/16 | 16/16 |
| D1 | 2 | 2/8 | 7/8 | 8/8 | 8/8 | 8/8 | 5/8 | 7/8 | 8/8 | 8/8 |
| D2 | 3 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| D3 | 2 | 8/8 | 6/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| D4 | 2 | 5/8 | 6/8 | 8/8 | 8/8 | 8/8 | 6/8 | 8/8 | 8/8 | 8/8 |
| E1 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| E2 | 3 | 9/12 | 11/12 | 12/12 | 12/12 | 12/12 | 10/12 | 12/12 | 12/12 | 12/12 |
| E3 | 4 | 16/16 | 15/16 | 16/16 | 16/16 | 16/16 | 15/16 | 16/16 | 16/16 | 16/16 |
| **all** | 54 | **164/216 (76%)** | **174/216 (81%)** | **201/216 (93%)** | **206/216 (95%)** | **213/216 (99%)** | **177/216 (82%)** | **203/216 (94%)** | **207/216 (96%)** | **213/216 (99%)** |

## Detection by class, F2 (mutant x replicate pairs flagged / pairs; value comparison)

| class | faulty mutants | V1 | V2@1 | V2@5 | V2@10 | V2@25 | V3@1 | V3@5 | V3@10 | V3@25 |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| A2 | 2 | 0/8 | 8/8 | 8/8 | 8/8 | 8/8 | 6/8 | 8/8 | 8/8 | 8/8 |
| A3 | 3 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| B1 | 4 | 8/16 | 7/16 | 15/16 | 16/16 | 16/16 | 6/16 | 16/16 | 16/16 | 16/16 |
| B2 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| B3 | 1 | 3/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| C1 | 4 | 15/16 | 15/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| C2 | 3 | 3/12 | 8/12 | 12/12 | 12/12 | 12/12 | 8/12 | 12/12 | 12/12 | 12/12 |
| C3 | 7 | 20/28 | 25/28 | 28/28 | 28/28 | 28/28 | 22/28 | 28/28 | 28/28 | 28/28 |
| D2 | 4 | 12/16 | 12/16 | 13/16 | 15/16 | 16/16 | 12/16 | 13/16 | 16/16 | 16/16 |
| D3 | 3 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| D4 | 2 | 6/8 | 7/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| E1 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| E2 | 3 | 12/12 | 11/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| E3 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| **all** | 52 | **167/208 (80%)** | **185/208 (89%)** | **204/208 (98%)** | **207/208 (100%)** | **208/208 (100%)** | **182/208 (88%)** | **205/208 (99%)** | **208/208 (100%)** | **208/208 (100%)** |

## Detection by class, F1 + F2 (mutant x replicate pairs flagged / pairs; value comparison)

| class | faulty mutants | V1 | V2@1 | V2@5 | V2@10 | V2@25 | V3@1 | V3@5 | V3@10 | V3@25 |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 8 | 32/32 | 29/32 | 32/32 | 32/32 | 32/32 | 29/32 | 32/32 | 32/32 | 32/32 |
| A2 | 4 | 0/16 | 16/16 | 16/16 | 16/16 | 16/16 | 13/16 | 16/16 | 16/16 | 16/16 |
| A3 | 7 | 24/28 | 19/28 | 25/28 | 28/28 | 28/28 | 22/28 | 28/28 | 28/28 | 28/28 |
| B1 | 10 | 21/40 | 20/40 | 32/40 | 35/40 | 39/40 | 21/40 | 35/40 | 36/40 | 38/40 |
| B2 | 8 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 |
| B3 | 3 | 6/12 | 9/12 | 11/12 | 11/12 | 11/12 | 8/12 | 9/12 | 10/12 | 12/12 |
| C1 | 8 | 28/32 | 29/32 | 32/32 | 32/32 | 32/32 | 30/32 | 32/32 | 32/32 | 32/32 |
| C2 | 7 | 14/28 | 20/28 | 24/28 | 24/28 | 27/28 | 20/28 | 24/28 | 25/28 | 27/28 |
| C3 | 11 | 32/44 | 38/44 | 44/44 | 44/44 | 44/44 | 36/44 | 44/44 | 44/44 | 44/44 |
| D1 | 2 | 2/8 | 7/8 | 8/8 | 8/8 | 8/8 | 5/8 | 7/8 | 8/8 | 8/8 |
| D2 | 7 | 24/28 | 24/28 | 25/28 | 27/28 | 28/28 | 24/28 | 25/28 | 28/28 | 28/28 |
| D3 | 5 | 20/20 | 18/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| D4 | 4 | 11/16 | 13/16 | 16/16 | 16/16 | 16/16 | 14/16 | 16/16 | 16/16 | 16/16 |
| E1 | 8 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 |
| E2 | 6 | 21/24 | 22/24 | 24/24 | 24/24 | 24/24 | 22/24 | 24/24 | 24/24 | 24/24 |
| E3 | 8 | 32/32 | 31/32 | 32/32 | 32/32 | 32/32 | 31/32 | 32/32 | 32/32 | 32/32 |
| **all** | 106 | **331/424 (78%)** | **359/424 (85%)** | **405/424 (96%)** | **413/424 (97%)** | **421/424 (99%)** | **359/424 (85%)** | **408/424 (96%)** | **415/424 (98%)** | **421/424 (99%)** |

## Probe increment by class, F1 (value comparison alone vs. with X, and with X, S, W; probes incremental, on value-passing instances only)

| class | faulty | V2@1 | V2+X@1 (incr.) | V2+XSW@1 (incr.) | V3@1 | V3+X@1 (incr.) | V3+XSW@1 (incr.) | V2@5 | V2+X@5 (incr.) | V2+XSW@5 (incr.) | V3@5 | V3+X@5 (incr.) | V3+XSW@5 (incr.) | V2@10 | V2+X@10 (incr.) | V2+XSW@10 (incr.) | V3@10 | V3+X@10 (incr.) | V3+XSW@10 (incr.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 4 | 13/16 | 13/16 | 15/16 | 13/16 | 13/16 | 15/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| A2 | 2 | 8/8 | 8/8 | 8/8 | 7/8 | 7/8 | 7/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| A3 | 4 | 7/16 | 7/16 | 15/16 | 10/16 | 10/16 | 15/16 | 13/16 | 13/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| B1 | 6 | 13/24 | 13/24 | 20/24 | 15/24 | 15/24 | 19/24 | 17/24 | 17/24 | 24/24 | 19/24 | 20/24 | 23/24 | 19/24 | 19/24 | 24/24 | 20/24 | 21/24 | 24/24 |
| B2 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| B3 | 2 | 5/8 | 5/8 | 5/8 | 4/8 | 4/8 | 4/8 | 7/8 | 7/8 | 7/8 | 5/8 | 5/8 | 5/8 | 7/8 | 7/8 | 7/8 | 6/8 | 6/8 | 6/8 |
| C1 | 4 | 14/16 | 14/16 | 16/16 | 14/16 | 14/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| C2 | 4 | 12/16 | 12/16 | 15/16 | 12/16 | 12/16 | 14/16 | 12/16 | 12/16 | 16/16 | 12/16 | 13/16 | 16/16 | 12/16 | 12/16 | 16/16 | 13/16 | 14/16 | 16/16 |
| C3 | 4 | 13/16 | 13/16 | 15/16 | 14/16 | 14/16 | 14/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| D1 | 2 | 7/8 | 7/8 | 8/8 | 5/8 | 5/8 | 5/8 | 8/8 | 8/8 | 8/8 | 7/8 | 7/8 | 7/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| D2 | 3 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| D3 | 2 | 6/8 | 6/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| D4 | 2 | 6/8 | 6/8 | 6/8 | 6/8 | 6/8 | 6/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| E1 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| E2 | 3 | 11/12 | 11/12 | 12/12 | 10/12 | 10/12 | 11/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| E3 | 4 | 15/16 | 15/16 | 15/16 | 15/16 | 15/16 | 15/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| **all** | 54 | **174/216 (81%)** | **174/216 (81%)** | **202/216 (94%)** | **177/216 (82%)** | **177/216 (82%)** | **193/216 (89%)** | **201/216 (93%)** | **201/216 (93%)** | **215/216 (100%)** | **203/216 (94%)** | **205/216 (95%)** | **211/216 (98%)** | **206/216 (95%)** | **206/216 (95%)** | **215/216 (100%)** | **207/216 (96%)** | **209/216 (97%)** | **214/216 (99%)** |

## Probe increment by class, F2 (value comparison alone vs. with X, and with X, S, W; probes incremental, on value-passing instances only)

| class | faulty | V2@1 | V2+X@1 (incr.) | V2+XSW@1 (incr.) | V3@1 | V3+X@1 (incr.) | V3+XSW@1 (incr.) | V2@5 | V2+X@5 (incr.) | V2+XSW@5 (incr.) | V3@5 | V3+X@5 (incr.) | V3+XSW@5 (incr.) | V2@10 | V2+X@10 (incr.) | V2+XSW@10 (incr.) | V3@10 | V3+X@10 (incr.) | V3+XSW@10 (incr.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| A2 | 2 | 8/8 | 8/8 | 8/8 | 6/8 | 6/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| A3 | 3 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| B1 | 4 | 7/16 | 7/16 | 16/16 | 6/16 | 6/16 | 16/16 | 15/16 | 15/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| B2 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| B3 | 1 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| C1 | 4 | 15/16 | 15/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| C2 | 3 | 8/12 | 8/12 | 12/12 | 8/12 | 8/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| C3 | 7 | 25/28 | 26/28 | 26/28 | 22/28 | 22/28 | 22/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 |
| D2 | 4 | 12/16 | 12/16 | 16/16 | 12/16 | 12/16 | 16/16 | 13/16 | 13/16 | 16/16 | 13/16 | 13/16 | 16/16 | 15/16 | 15/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| D3 | 3 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| D4 | 2 | 7/8 | 7/8 | 7/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| E1 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| E2 | 3 | 11/12 | 11/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| E3 | 4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| **all** | 52 | **185/208 (89%)** | **186/208 (89%)** | **205/208 (99%)** | **182/208 (88%)** | **182/208 (88%)** | **202/208 (97%)** | **204/208 (98%)** | **204/208 (98%)** | **208/208 (100%)** | **205/208 (99%)** | **205/208 (99%)** | **208/208 (100%)** | **207/208 (100%)** | **207/208 (100%)** | **208/208 (100%)** | **208/208 (100%)** | **208/208 (100%)** | **208/208 (100%)** |

## Probe increment by class, F1 + F2 (value comparison alone vs. with X, and with X, S, W; probes incremental, on value-passing instances only)

| class | faulty | V2@1 | V2+X@1 (incr.) | V2+XSW@1 (incr.) | V3@1 | V3+X@1 (incr.) | V3+XSW@1 (incr.) | V2@5 | V2+X@5 (incr.) | V2+XSW@5 (incr.) | V3@5 | V3+X@5 (incr.) | V3+XSW@5 (incr.) | V2@10 | V2+X@10 (incr.) | V2+XSW@10 (incr.) | V3@10 | V3+X@10 (incr.) | V3+XSW@10 (incr.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 8 | 29/32 | 29/32 | 31/32 | 29/32 | 29/32 | 31/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 |
| A2 | 4 | 16/16 | 16/16 | 16/16 | 13/16 | 13/16 | 15/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| A3 | 7 | 19/28 | 19/28 | 27/28 | 22/28 | 22/28 | 27/28 | 25/28 | 25/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 | 28/28 |
| B1 | 10 | 20/40 | 20/40 | 36/40 | 21/40 | 21/40 | 35/40 | 32/40 | 32/40 | 40/40 | 35/40 | 36/40 | 39/40 | 35/40 | 35/40 | 40/40 | 36/40 | 37/40 | 40/40 |
| B2 | 8 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 |
| B3 | 3 | 9/12 | 9/12 | 9/12 | 8/12 | 8/12 | 8/12 | 11/12 | 11/12 | 11/12 | 9/12 | 9/12 | 9/12 | 11/12 | 11/12 | 11/12 | 10/12 | 10/12 | 10/12 |
| C1 | 8 | 29/32 | 29/32 | 32/32 | 30/32 | 30/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 |
| C2 | 7 | 20/28 | 20/28 | 27/28 | 20/28 | 20/28 | 26/28 | 24/28 | 24/28 | 28/28 | 24/28 | 25/28 | 28/28 | 24/28 | 24/28 | 28/28 | 25/28 | 26/28 | 28/28 |
| C3 | 11 | 38/44 | 39/44 | 41/44 | 36/44 | 36/44 | 36/44 | 44/44 | 44/44 | 44/44 | 44/44 | 44/44 | 44/44 | 44/44 | 44/44 | 44/44 | 44/44 | 44/44 | 44/44 |
| D1 | 2 | 7/8 | 7/8 | 8/8 | 5/8 | 5/8 | 5/8 | 8/8 | 8/8 | 8/8 | 7/8 | 7/8 | 7/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| D2 | 7 | 24/28 | 24/28 | 28/28 | 24/28 | 24/28 | 28/28 | 25/28 | 25/28 | 28/28 | 25/28 | 25/28 | 28/28 | 27/28 | 27/28 | 28/28 | 28/28 | 28/28 | 28/28 |
| D3 | 5 | 18/20 | 18/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| D4 | 4 | 13/16 | 13/16 | 13/16 | 14/16 | 14/16 | 14/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| E1 | 8 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 |
| E2 | 6 | 22/24 | 22/24 | 24/24 | 22/24 | 22/24 | 23/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 |
| E3 | 8 | 31/32 | 31/32 | 31/32 | 31/32 | 31/32 | 31/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 |
| **all** | 106 | **359/424 (85%)** | **360/424 (85%)** | **407/424 (96%)** | **359/424 (85%)** | **359/424 (85%)** | **395/424 (93%)** | **405/424 (96%)** | **405/424 (96%)** | **423/424 (100%)** | **408/424 (96%)** | **410/424 (97%)** | **419/424 (99%)** | **413/424 (97%)** | **413/424 (97%)** | **423/424 (100%)** | **415/424 (98%)** | **417/424 (98%)** | **422/424 (100%)** |

**Probe columns are incremental.** X, S and W run only on instances where the value comparison passes (`probes.only_on_value_pass`); instances already flagged by the value comparison are not probed. +X / +XSW columns therefore show value comparison OR probe on the same N instances, and probe-only counts (`by X/S/W`, `X@R`, ...) are increments over the value comparison, not stand-alone detection rates.

## Detection by specification

| spec | faulty | V1 | V2@1 | V2@5 | V2@10 | V3@1 | V3@5 | V3@10 | V2+XSW@1 | V3+XSW@1 | V3+XSW@10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F1-base | 16 | 56/64 (88%) | 62/64 (97%) | 64/64 (100%) | 64/64 (100%) | 63/64 (98%) | 64/64 (100%) | 64/64 (100%) | 64/64 (100%) | 63/64 (98%) | 64/64 (100%) |
| F1-a | 12 | 32/48 (67%) | 38/48 (79%) | 47/48 (98%) | 48/48 (100%) | 37/48 (77%) | 47/48 (98%) | 48/48 (100%) | 47/48 (98%) | 42/48 (88%) | 48/48 (100%) |
| F1-b | 14 | 33/56 (59%) | 33/56 (59%) | 43/56 (77%) | 47/56 (84%) | 34/56 (61%) | 47/56 (84%) | 49/56 (88%) | 46/56 (82%) | 44/56 (79%) | 56/56 (100%) |
| F1-c | 12 | 43/48 (90%) | 41/48 (85%) | 47/48 (98%) | 47/48 (98%) | 43/48 (90%) | 45/48 (94%) | 46/48 (96%) | 45/48 (94%) | 44/48 (92%) | 46/48 (96%) |
| F2-base | 16 | 51/64 (80%) | 60/64 (94%) | 64/64 (100%) | 64/64 (100%) | 58/64 (91%) | 64/64 (100%) | 64/64 (100%) | 62/64 (97%) | 60/64 (94%) | 64/64 (100%) |
| F2-a | 12 | 37/48 (77%) | 37/48 (77%) | 45/48 (94%) | 47/48 (98%) | 37/48 (77%) | 45/48 (94%) | 48/48 (100%) | 48/48 (100%) | 46/48 (96%) | 48/48 (100%) |
| F2-b | 12 | 40/48 (83%) | 45/48 (94%) | 48/48 (100%) | 48/48 (100%) | 43/48 (90%) | 48/48 (100%) | 48/48 (100%) | 48/48 (100%) | 48/48 (100%) | 48/48 (100%) |
| F2-c | 12 | 39/48 (81%) | 43/48 (90%) | 47/48 (98%) | 48/48 (100%) | 44/48 (92%) | 48/48 (100%) | 48/48 (100%) | 47/48 (98%) | 48/48 (100%) | 48/48 (100%) |

V1 = one `nominal` instance per replicate; V2 = N random (R) eval instances; V3 = N targeted eval instances (round-robin over the spec's applicable P1-P7, rotated start); V2/V3 compare status, own objective (unit-normalized) and recomputed cost. +X / +XSW: flagged if the value comparison or the probe(s) flag any of the same N instances. Equivalent mutants are excluded from every rate.

## False alarms: reference and negative controls

| spec | control | oracle | V0@25 | V1 | V2@25 | V3@25 | X (value-pass inst.) | S (value-pass inst.) | W (value-pass inst.) | strict false alarms | region-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F1-base | REF | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-base | N1 | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-base | N2 | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-base | N4 | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-base | N5 | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-a | REF | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-a | N1 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-a | N2 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-a | N4 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-a | N5 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-b | REF | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-b | N1 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-b | N2 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-b | N4 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-b | N5 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-c | REF | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-c | N1 | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-c | N2 | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-c | N4 | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F1-c | N5 | 0/220 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-base | REF | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-base | N1 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-base | N2 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-base | N3 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 2/80 | 0/80 | 80/80 | 0 | 82 (W.infeasible 80, X.r2c_infeasible 2) |
| F2-base | N4 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-base | N5 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-a | REF | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-a | N1 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-a | N2 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-a | N4 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-a | N5 | 0/250 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-b | REF | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-b | N1 | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-b | N2 | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-b | N4 | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-b | N5 | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-c | REF | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-c | N1 | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-c | N2 | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-c | N4 | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |
| F2-c | N5 | 0/280 | 0/4 | 0/4 | 0/4 | 0/4 | 0/80 | 0/80 | 0/80 | 0 | 0 |

V0-V3 cells: replicates flagged / replicates. Probe cells: eval instances flagged / instances probed, i.e. value-passing instances (all of them for REF and N1-N5, which pass the value comparison) (first 10 of the R and V3 suites of each replicate; (uK) = K unresolved). Strict false alarms: any flag on REF, N1, N2, N4, N5. Region-only (D-003, RT-2): probe flags on N3, which is decision-equivalent but has a smaller feasible region by design; neither detections nor false alarms. Sub-checks in parentheses.

## Miss attribution, F1 (faulty mutants, eval probe instances; probe columns incremental, value-passing instances only)

| class | probe instances | value-flagged (not probed) | value-pass | exposed_value_blind | by X (incr.) | by S (incr.) | by W (incr.) | masked_by_instance | unresolved |
|---|---|---|---|---|---|---|---|---|---|
| A1 | 320 | 230 | 90 | 86 | 0 | 86 | 0 | 4 | 0 |
| A2 | 160 | 144 | 16 | 7 | 1 | 0 | 7 | 9 | 0 |
| A3 | 320 | 176 | 144 | 138 | 0 | 138 | 0 | 6 | 0 |
| B1 | 480 | 259 | 221 | 153 | 1 | 153 | 0 | 68 | 0 |
| B2 | 320 | 312 | 8 | 8 | 8 | 8 | 0 | 0 | 0 |
| B3 | 160 | 71 | 89 | 14 | 0 | 0 | 14 | 75 | 0 |
| C1 | 320 | 297 | 23 | 17 | 0 | 17 | 4 | 6 | 0 |
| C2 | 320 | 222 | 98 | 77 | 3 | 75 | 35 | 21 | 0 |
| C3 | 320 | 229 | 91 | 72 | 3 | 68 | 29 | 19 | 0 |
| D1 | 160 | 78 | 82 | 45 | 0 | 19 | 40 | 37 | 0 |
| D2 | 240 | 235 | 5 | 5 | 1 | 0 | 5 | 0 | 0 |
| D3 | 160 | 130 | 30 | 30 | 4 | 25 | 30 | 0 | 0 |
| D4 | 160 | 127 | 33 | 4 | 0 | 0 | 4 | 29 | 0 |
| E1 | 320 | 311 | 9 | 0 | 0 | 0 | 0 | 9 | 0 |
| E2 | 240 | 199 | 41 | 21 | 0 | 0 | 21 | 20 | 0 |
| E3 | 320 | 316 | 4 | 0 | 0 | 0 | 0 | 4 | 0 |
| **all** | 4320 | 3336 | 984 | 677 | 21 | 589 | 189 | 307 | 0 |

## Miss attribution, F2 (faulty mutants, eval probe instances; probe columns incremental, value-passing instances only)

| class | probe instances | value-flagged (not probed) | value-pass | exposed_value_blind | by X (incr.) | by S (incr.) | by W (incr.) | masked_by_instance | unresolved |
|---|---|---|---|---|---|---|---|---|---|
| A1 | 320 | 319 | 1 | 1 | 0 | 1 | 0 | 0 | 0 |
| A2 | 160 | 150 | 10 | 10 | 1 | 0 | 10 | 0 | 0 |
| A3 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B1 | 320 | 148 | 172 | 153 | 11 | 153 | 0 | 19 | 0 |
| B2 | 320 | 319 | 1 | 1 | 1 | 1 | 0 | 0 | 0 |
| B3 | 80 | 72 | 8 | 8 | 3 | 0 | 8 | 0 | 0 |
| C1 | 320 | 315 | 5 | 5 | 3 | 5 | 4 | 0 | 0 |
| C2 | 240 | 169 | 71 | 71 | 6 | 51 | 71 | 0 | 0 |
| C3 | 560 | 433 | 127 | 55 | 30 | 55 | 33 | 72 | 0 |
| D2 | 320 | 249 | 71 | 71 | 1 | 0 | 71 | 0 | 0 |
| D3 | 240 | 238 | 2 | 2 | 2 | 2 | 2 | 0 | 0 |
| D4 | 160 | 131 | 29 | 21 | 1 | 0 | 21 | 8 | 0 |
| E1 | 320 | 320 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| E2 | 240 | 233 | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| E3 | 320 | 320 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **all** | 4160 | 3656 | 504 | 405 | 59 | 268 | 227 | 99 | 0 |

## Miss attribution, F1 + F2 (faulty mutants, eval probe instances; probe columns incremental, value-passing instances only)

| class | probe instances | value-flagged (not probed) | value-pass | exposed_value_blind | by X (incr.) | by S (incr.) | by W (incr.) | masked_by_instance | unresolved |
|---|---|---|---|---|---|---|---|---|---|
| A1 | 640 | 549 | 91 | 87 | 0 | 87 | 0 | 4 | 0 |
| A2 | 320 | 294 | 26 | 17 | 2 | 0 | 17 | 9 | 0 |
| A3 | 560 | 416 | 144 | 138 | 0 | 138 | 0 | 6 | 0 |
| B1 | 800 | 407 | 393 | 306 | 12 | 306 | 0 | 87 | 0 |
| B2 | 640 | 631 | 9 | 9 | 9 | 9 | 0 | 0 | 0 |
| B3 | 240 | 143 | 97 | 22 | 3 | 0 | 22 | 75 | 0 |
| C1 | 640 | 612 | 28 | 22 | 3 | 22 | 8 | 6 | 0 |
| C2 | 560 | 391 | 169 | 148 | 9 | 126 | 106 | 21 | 0 |
| C3 | 880 | 662 | 218 | 127 | 33 | 123 | 62 | 91 | 0 |
| D1 | 160 | 78 | 82 | 45 | 0 | 19 | 40 | 37 | 0 |
| D2 | 560 | 484 | 76 | 76 | 2 | 0 | 76 | 0 | 0 |
| D3 | 400 | 368 | 32 | 32 | 6 | 27 | 32 | 0 | 0 |
| D4 | 320 | 258 | 62 | 25 | 1 | 0 | 25 | 37 | 0 |
| E1 | 640 | 631 | 9 | 0 | 0 | 0 | 0 | 9 | 0 |
| E2 | 480 | 432 | 48 | 28 | 0 | 0 | 28 | 20 | 0 |
| E3 | 640 | 636 | 4 | 0 | 0 | 0 | 0 | 4 | 0 |
| **all** | 8480 | 6992 | 1488 | 1082 | 80 | 857 | 416 | 406 | 0 |

Replicate level, F1:

| suite | N | faulty pairs | missed by value comparison | caught by +X (incr.) | caught by +XSW (incr.) |
|---|---|---|---|---|---|
| V2 | 1 | 216 | 42 | 0 | 28 |
| V2 | 5 | 216 | 15 | 0 | 14 |
| V2 | 10 | 216 | 10 | 0 | 9 |
| V3 | 1 | 216 | 39 | 0 | 16 |
| V3 | 5 | 216 | 13 | 2 | 8 |
| V3 | 10 | 216 | 9 | 2 | 7 |

Replicate level, F2:

| suite | N | faulty pairs | missed by value comparison | caught by +X (incr.) | caught by +XSW (incr.) |
|---|---|---|---|---|---|
| V2 | 1 | 208 | 23 | 1 | 20 |
| V2 | 5 | 208 | 4 | 0 | 4 |
| V2 | 10 | 208 | 1 | 0 | 1 |
| V3 | 1 | 208 | 26 | 0 | 20 |
| V3 | 5 | 208 | 3 | 0 | 3 |
| V3 | 10 | 208 | 0 | 0 | 0 |

Replicate level, F1 + F2:

| suite | N | faulty pairs | missed by value comparison | caught by +X (incr.) | caught by +XSW (incr.) |
|---|---|---|---|---|---|
| V2 | 1 | 424 | 65 | 1 | 48 |
| V2 | 5 | 424 | 19 | 0 | 18 |
| V2 | 10 | 424 | 11 | 0 | 10 |
| V3 | 1 | 424 | 65 | 0 | 36 |
| V3 | 5 | 424 | 16 | 2 | 11 |
| V3 | 10 | 424 | 9 | 2 | 7 |

*exposed_value_blind*: the value comparison passes on the instance but X, S or W flags it; *masked_by_instance*: no probe flags it either (an upper bound, W is a sample). Value-flagged instances are not probed (`only_on_value_pass`).

## Early K2 signal (D-001)

- F1: faulty pairs 216; blind share (pass V1 on `nominal`) 52/216 = 24.1% (by class: A2 8, A3 4, B1 11, B3 5, C1 3, C2 5, C3 4, D1 6, D4 3, E2 3); V2@5 201/216 = 93.1%; K2 early signal **does not fire** (blind share < 10% AND V2@5 >= 95%)
- F2: faulty pairs 208; blind share (pass V1 on `nominal`) 41/208 = 19.7% (by class: A2 8, B1 8, B3 1, C1 1, C2 9, C3 8, D2 4, D4 2); V2@5 204/208 = 98.1%; K2 early signal **does not fire** (blind share < 10% AND V2@5 >= 95%)

## Formulation quality on the oracle pool (not errors; REF, N1, N2)

| spec | model | n | mean LP gap | max LP gap | mean B&B nodes | mean CPU s | max CPU s |
|---|---|---|---|---|---|---|---|
| F1-base | REF | 220 | 0.0756 | 0.5132 | 1.0 | 0.040 | 0.239 |
| F1-base | N1 | 220 | 0.0756 | 0.5132 | 0.9 | 0.037 | 0.248 |
| F1-base | N2 | 220 | 0.1200 | 0.5158 | 1.1 | 0.040 | 0.210 |
| F1-a | REF | 250 | 0.0895 | 0.6559 | 1.0 | 0.044 | 0.296 |
| F1-a | N1 | 250 | 0.0895 | 0.6559 | 1.0 | 0.040 | 0.205 |
| F1-a | N2 | 250 | 0.1353 | 0.6574 | 1.0 | 0.040 | 0.198 |
| F1-b | REF | 250 | 0.0720 | 0.6959 | 1.0 | 0.039 | 0.172 |
| F1-b | N1 | 250 | 0.0720 | 0.6959 | 1.0 | 0.038 | 0.181 |
| F1-b | N2 | 250 | 0.1252 | 0.7018 | 1.0 | 0.037 | 0.181 |
| F1-c | REF | 220 | 0.1388 | 0.9069 | 0.9 | 0.043 | 0.899 |
| F1-c | N1 | 220 | 0.1388 | 0.9069 | 0.9 | 0.054 | 1.987 |
| F1-c | N2 | 220 | 0.1774 | 0.9069 | 0.9 | 0.040 | 0.351 |
| F2-base | REF | 250 | 0.4924 | 0.9222 | 1.1 | 0.079 | 0.731 |
| F2-base | N1 | 250 | 0.4924 | 0.9222 | 1.4 | 0.116 | 0.904 |
| F2-base | N2 | 250 | 0.5494 | 0.9456 | 1.1 | 0.079 | 0.732 |
| F2-a | REF | 250 | 0.5389 | 0.9589 | 1.1 | 0.096 | 0.478 |
| F2-a | N1 | 250 | 0.5389 | 0.9589 | 1.5 | 0.121 | 0.886 |
| F2-a | N2 | 250 | 0.6130 | 0.9696 | 1.3 | 0.100 | 2.052 |
| F2-b | REF | 280 | 0.4776 | 0.9479 | 1.1 | 0.075 | 0.397 |
| F2-b | N1 | 280 | 0.4776 | 0.9479 | 1.4 | 0.093 | 0.623 |
| F2-b | N2 | 280 | 0.5665 | 0.9583 | 1.0 | 0.069 | 0.344 |
| F2-c | REF | 280 | 0.4821 | 0.9216 | 1.1 | 0.064 | 0.279 |
| F2-c | N1 | 280 | 0.4821 | 0.9216 | 1.3 | 0.076 | 1.894 |
| F2-c | N2 | 280 | 0.5737 | 0.9421 | 1.1 | 0.056 | 0.220 |

## Runtime per check

| validator (probes: value-pass inst. only) | N | candidate-side solves / check | mean wall s / check | checks |
|---|---|---|---|---|
| V0 | 1 | 1.0 | 0.115 | 588 |
| V0 | 5 | 5.0 | 0.561 | 588 |
| V0 | 10 | 10.0 | 1.127 | 588 |
| V0 | 25 | 25.0 | 2.775 | 588 |
| V1 | 1 | 1.0 | 0.272 | 588 |
| V2 | 1 | 1.0 | 0.351 | 588 |
| V2 | 5 | 5.0 | 1.601 | 588 |
| V2 | 10 | 10.0 | 3.175 | 588 |
| V2 | 25 | 25.0 | 7.844 | 588 |
| V3 | 1 | 1.0 | 0.324 | 588 |
| V3 | 5 | 5.0 | 1.431 | 588 |
| V3 | 10 | 10.0 | 2.739 | 588 |
| V3 | 25 | 25.0 | 7.074 | 588 |
| X@R | 1 | 1.2 | 0.057 | 588 |
| X@R | 5 | 5.9 | 0.288 | 588 |
| X@R | 10 | 12.2 | 0.585 | 588 |
| S@R | 1 | 1.6 | 0.181 | 588 |
| S@R | 5 | 8.3 | 0.887 | 588 |
| S@R | 10 | 17.0 | 1.770 | 588 |
| W@R | 1 | 3.8 | 0.244 | 588 |
| W@R | 5 | 19.2 | 1.278 | 588 |
| W@R | 10 | 39.2 | 2.596 | 588 |
| X@T | 1 | 1.2 | 0.060 | 588 |
| X@T | 5 | 6.0 | 0.286 | 588 |
| X@T | 10 | 12.1 | 0.568 | 588 |
| S@T | 1 | 1.6 | 0.183 | 588 |
| S@T | 5 | 8.3 | 0.865 | 588 |
| S@T | 10 | 16.7 | 1.700 | 588 |
| W@T | 1 | 3.8 | 0.248 | 588 |
| W@T | 5 | 19.4 | 1.230 | 588 |
| W@T | 10 | 38.9 | 2.470 | 588 |

Probe rows (X@R, S@T, ...) count candidate-side solves per check, on value-passing instances only (incremental cost; instances flagged by the value comparison are not probed). Reference-side solves for witnesses and polished optima are cached and done once per instance in step 2.

## Oracle verdicts, all candidates

| spec | candidate | kind | class | oracle label | separating | reasons | unresolved |
|---|---|---|---|---|---|---|---|
| F1-base | REF | reference | - | equivalent_on_pool | 0/220 | - | 0 |
| F1-base | N1 | control | N1 | equivalent_on_pool | 0/220 | - | 0 |
| F1-base | N2 | control | N2 | equivalent_on_pool | 0/220 | - | 0 |
| F1-base | N4 | control | N4 | equivalent_on_pool | 0/220 | - | 0 |
| F1-base | N5 | control | N5 | equivalent_on_pool | 0/220 | - | 0 |
| F1-base | A1 | mutant | A1 | faulty | 160/220 | objective 160, value 160 | 0 |
| F1-base | A2 | mutant | A2 | faulty | 172/220 | objective 15, status 157, value 15 | 0 |
| F1-base | A3 | mutant | A3 | faulty | 142/220 | integrality 2, objective 140, value 140 | 0 |
| F1-base | B1_cap | mutant | B1 | faulty | 193/220 | injection 2, objective 191, value 191 | 0 |
| F1-base | B1_dem | mutant | B1 | faulty | 220/220 | objective 220, value 220 | 0 |
| F1-base | B2_link | mutant | B2 | faulty | 220/220 | injection 12, objective 208, value 208 | 0 |
| F1-base | B3 | mutant | B3 | faulty | 157/220 | objective 127, status 30, value 127 | 0 |
| F1-base | C1 | mutant | C1 | faulty | 220/220 | objective 218, status 2, value 218 | 0 |
| F1-base | C2 | mutant | C2 | faulty | 205/220 | objective 183, status 22, value 183 | 0 |
| F1-base | C2_rot | mutant | C2 | faulty | 196/220 | injection 5, objective 190, status 1, value 190 | 0 |
| F1-base | C3_agg | mutant | C3 | faulty | 165/220 | injection 5, objective 160, value 160 | 0 |
| F1-base | D2 | mutant | D2 | faulty | 213/220 | objective 195, status 18, value 195 | 0 |
| F1-base | D3 | mutant | D3 | faulty | 220/220 | injection 12, objective 208, value 208 | 0 |
| F1-base | E1 | mutant | E1 | faulty | 208/220 | objective 208, value 180 | 0 |
| F1-base | E2 | mutant | E2 | faulty | 220/220 | objective 216, value 199 | 0 |
| F1-base | E3 | mutant | E3 | faulty | 220/220 | objective 220, value 220 | 0 |
| F1-base | B2_cap_only | guard | B2 | equivalent_on_pool | 0/220 | - | 0 |
| F1-a | REF | reference | - | equivalent_on_pool | 0/250 | - | 0 |
| F1-a | N1 | control | N1 | equivalent_on_pool | 0/250 | - | 0 |
| F1-a | N2 | control | N2 | equivalent_on_pool | 0/250 | - | 0 |
| F1-a | N4 | control | N4 | equivalent_on_pool | 0/250 | - | 0 |
| F1-a | N5 | control | N5 | equivalent_on_pool | 0/250 | - | 0 |
| F1-a | A1 | mutant | A1 | faulty | 195/250 | integrality 1, objective 194, value 194 | 0 |
| F1-a | A3 | mutant | A3 | faulty | 129/250 | integrality 3, objective 126, value 126 | 0 |
| F1-a | B1_impl | mutant | B1 | faulty | 85/250 | objective 85, value 85 | 0 |
| F1-a | B2_link | mutant | B2 | faulty | 250/250 | injection 7, objective 243, value 243 | 0 |
| F1-a | C3_pair | mutant | C3 | faulty | 110/250 | objective 110, value 110 | 0 |
| F1-a | D1_rev | mutant | D1 | faulty | 147/250 | objective 147, value 147 | 0 |
| F1-a | D1_two | mutant | D1 | faulty | 92/250 | objective 92, value 92 | 0 |
| F1-a | D2 | mutant | D2 | faulty | 241/250 | objective 225, status 16, value 225 | 0 |
| F1-a | D3_excl | mutant | D3 | faulty | 184/250 | objective 146, status 38, value 146 | 0 |
| F1-a | E1 | mutant | E1 | faulty | 243/250 | objective 243, value 197 | 0 |
| F1-a | E2_pair | mutant | E2 | faulty | 140/250 | objective 139, value 71 | 0 |
| F1-a | E3 | mutant | E3 | faulty | 250/250 | objective 250, value 250 | 0 |
| F1-b | REF | reference | - | equivalent_on_pool | 0/250 | - | 0 |
| F1-b | N1 | control | N1 | equivalent_on_pool | 0/250 | - | 0 |
| F1-b | N2 | control | N2 | equivalent_on_pool | 0/250 | - | 0 |
| F1-b | N4 | control | N4 | equivalent_on_pool | 0/250 | - | 0 |
| F1-b | N5 | control | N5 | equivalent_on_pool | 0/250 | - | 0 |
| F1-b | A1 | mutant | A1 | faulty | 182/250 | objective 182, value 182 | 0 |
| F1-b | A2 | mutant | A2 | faulty | 197/250 | objective 32, status 165, value 32 | 0 |
| F1-b | A3 | mutant | A3 | faulty | 126/250 | integrality 2, objective 124, value 124 | 0 |
| F1-b | B1_card | mutant | B1 | faulty | 30/250 | objective 30, value 30 | 0 |
| F1-b | B1_min | mutant | B1 | faulty | 13/250 | injection 2, objective 11, value 11 | 0 |
| F1-b | B2_link | mutant | B2 | faulty | 250/250 | injection 2, objective 248, value 248 | 0 |
| F1-b | C1_card | mutant | C1 | faulty | 140/250 | objective 140, value 140 | 0 |
| F1-b | C1_min | mutant | C1 | faulty | 250/250 | status 250 | 0 |
| F1-b | C2_minrot | mutant | C2 | faulty | 13/250 | objective 13, value 13 | 0 |
| F1-b | C3_agg | mutant | C3 | faulty | 187/250 | injection 4, objective 183, value 183 | 0 |
| F1-b | D2 | mutant | D2 | faulty | 247/250 | objective 196, status 51, value 196 | 0 |
| F1-b | D4_eq | mutant | D4 | faulty | 110/250 | objective 110, value 110 | 0 |
| F1-b | E1 | mutant | E1 | faulty | 239/250 | objective 239, value 122 | 0 |
| F1-b | E3 | mutant | E3 | faulty | 238/250 | objective 238, value 238 | 0 |
| F1-c | REF | reference | - | equivalent_on_pool | 0/220 | - | 0 |
| F1-c | N1 | control | N1 | equivalent_on_pool | 0/220 | - | 0 |
| F1-c | N2 | control | N2 | equivalent_on_pool | 0/220 | - | 0 |
| F1-c | N4 | control | N4 | equivalent_on_pool | 0/220 | - | 0 |
| F1-c | N5 | control | N5 | equivalent_on_pool | 0/220 | - | 0 |
| F1-c | A1_z | mutant | A1 | faulty | 161/220 | integrality 1, objective 160, value 160 | 0 |
| F1-c | A3_y | mutant | A3 | faulty | 153/220 | integrality 1, objective 152, value 152 | 0 |
| F1-c | B1_cap | mutant | B1 | faulty | 197/220 | injection 1, objective 196, value 196 | 0 |
| F1-c | B2_link | mutant | B2 | faulty | 220/220 | injection 10, objective 210, value 210 | 0 |
| F1-c | B3_min2 | mutant | B3 | faulty | 31/220 | objective 31, value 31 | 0 |
| F1-c | C1_cap | mutant | C1 | faulty | 220/220 | objective 218, status 2, value 218 | 0 |
| F1-c | C2_rot | mutant | C2 | faulty | 203/220 | injection 1, objective 202, value 202 | 0 |
| F1-c | C3_assign | mutant | C3 | faulty | 220/220 | objective 208, status 12, value 208 | 0 |
| F1-c | D4_assign | mutant | D4 | faulty | 220/220 | objective 220, value 220 | 0 |
| F1-c | E1 | mutant | E1 | faulty | 210/220 | objective 210, value 174 | 0 |
| F1-c | E2_unit | mutant | E2 | faulty | 220/220 | objective 220, value 77 | 0 |
| F1-c | E3 | mutant | E3 | faulty | 220/220 | objective 220, value 220 | 0 |
| F1-c | A1_y_lnk | guard | A1 | equivalent_on_pool | 0/220 | - | 0 |
| F2-base | REF | reference | - | equivalent_on_pool | 0/250 | - | 0 |
| F2-base | N1 | control | N1 | equivalent_on_pool | 0/250 | - | 0 |
| F2-base | N2 | control | N2 | equivalent_on_pool | 0/250 | - | 0 |
| F2-base | N3 | control | N3 | equivalent_on_pool | 0/250 | - | 0 |
| F2-base | N4 | control | N4 | equivalent_on_pool | 0/250 | - | 0 |
| F2-base | N5 | control | N5 | equivalent_on_pool | 0/250 | - | 0 |
| F2-base | A1 | mutant | A1 | faulty | 248/250 | objective 248, value 248 | 0 |
| F2-base | A2 | mutant | A2 | faulty | 210/250 | objective 177, status 33, value 177 | 0 |
| F2-base | A3_inv | mutant | A3 | faulty | 250/250 | injection 1, objective 249, value 249 | 0 |
| F2-base | B1_cap | mutant | B1 | faulty | 164/250 | injection 8, objective 156, value 156 | 0 |
| F2-base | B2_set | mutant | B2 | faulty | 250/250 | injection 2, objective 248, value 248 | 0 |
| F2-base | B3_inv | mutant | B3 | faulty | 213/250 | objective 175, status 38, value 175 | 0 |
| F2-base | C1_cap | mutant | C1 | faulty | 249/250 | injection 7, objective 242, value 242 | 0 |
| F2-base | C2_rot | mutant | C2 | faulty | 152/250 | injection 3, objective 111, status 38, value 111 | 0 |
| F2-base | C3_off | mutant | C3 | faulty | 250/250 | injection 10, objective 14, status 226, value 14 | 0 |
| F2-base | C3_I0 | mutant | C3 | faulty | 121/250 | injection 37, objective 71, status 13, value 71 | 0 |
| F2-base | C3_cap | mutant | C3 | faulty | 166/250 | injection 10, objective 156, value 156 | 0 |
| F2-base | D2_dem | mutant | D2 | faulty | 246/250 | objective 141, status 105, value 141 | 0 |
| F2-base | D3 | mutant | D3 | faulty | 250/250 | injection 2, objective 248, value 248 | 0 |
| F2-base | E1_setup | mutant | E1 | faulty | 250/250 | objective 248, value 248 | 0 |
| F2-base | E2_hq | mutant | E2 | faulty | 249/250 | objective 249, value 229 | 0 |
| F2-base | E3 | mutant | E3 | faulty | 250/250 | objective 250, value 250 | 0 |
| F2-a | REF | reference | - | equivalent_on_pool | 0/250 | - | 0 |
| F2-a | N1 | control | N1 | equivalent_on_pool | 0/250 | - | 0 |
| F2-a | N2 | control | N2 | equivalent_on_pool | 0/250 | - | 0 |
| F2-a | N4 | control | N4 | equivalent_on_pool | 0/250 | - | 0 |
| F2-a | N5 | control | N5 | equivalent_on_pool | 0/250 | - | 0 |
| F2-a | A1 | mutant | A1 | faulty | 249/250 | objective 249, value 249 | 0 |
| F2-a | A3_inv | mutant | A3 | faulty | 249/250 | objective 249, value 249 | 0 |
| F2-a | B1_lot | mutant | B1 | faulty | 165/250 | injection 8, objective 157, value 157 | 0 |
| F2-a | B2_set | mutant | B2 | faulty | 250/250 | injection 1, objective 249, value 249 | 0 |
| F2-a | C1_lot | mutant | C1 | faulty | 250/250 | objective 23, status 227, value 23 | 0 |
| F2-a | C2_lot | mutant | C2 | faulty | 209/250 | injection 5, objective 138, status 66, value 138 | 0 |
| F2-a | C3_I0 | mutant | C3 | faulty | 122/250 | injection 31, objective 72, status 19, value 72 | 0 |
| F2-a | D2_tight | mutant | D2 | faulty | 53/250 | objective 41, status 12, value 41 | 0 |
| F2-a | D3_lot | mutant | D3 | faulty | 250/250 | injection 2, objective 248, value 248 | 0 |
| F2-a | E1_hold | mutant | E1 | faulty | 249/250 | objective 243, value 235 | 0 |
| F2-a | E2_srot | mutant | E2 | faulty | 229/250 | objective 228, value 176 | 0 |
| F2-a | E3 | mutant | E3 | faulty | 250/250 | objective 250, value 250 | 0 |
| F2-b | REF | reference | - | equivalent_on_pool | 0/280 | - | 0 |
| F2-b | N1 | control | N1 | equivalent_on_pool | 0/280 | - | 0 |
| F2-b | N2 | control | N2 | equivalent_on_pool | 0/280 | - | 0 |
| F2-b | N4 | control | N4 | equivalent_on_pool | 0/280 | - | 0 |
| F2-b | N5 | control | N5 | equivalent_on_pool | 0/280 | - | 0 |
| F2-b | A1 | mutant | A1 | faulty | 279/280 | objective 279, value 279 | 0 |
| F2-b | A3_inv | mutant | A3 | faulty | 280/280 | objective 280, value 280 | 0 |
| F2-b | B1_inc | mutant | B1 | faulty | 131/280 | injection 16, objective 115, value 115 | 0 |
| F2-b | B2_set | mutant | B2 | faulty | 280/280 | injection 1, objective 279, value 279 | 0 |
| F2-b | C1_cap | mutant | C1 | faulty | 280/280 | injection 1, objective 279, value 279 | 0 |
| F2-b | C2_rot | mutant | C2 | faulty | 140/280 | injection 3, objective 96, status 41, value 96 | 0 |
| F2-b | C3_inc_t | mutant | C3 | faulty | 269/280 | injection 12, objective 206, status 51, value 206 | 0 |
| F2-b | D2_dem | mutant | D2 | faulty | 279/280 | objective 11, status 268, value 11 | 0 |
| F2-b | D3_inc | mutant | D3 | faulty | 279/280 | injection 7, objective 272, value 272 | 0 |
| F2-b | D4_xor | mutant | D4 | faulty | 200/280 | objective 200, value 200 | 0 |
| F2-b | E1_setup | mutant | E1 | faulty | 279/280 | objective 279, value 248 | 0 |
| F2-b | E3 | mutant | E3 | faulty | 280/280 | objective 280, value 280 | 0 |
| F2-c | REF | reference | - | equivalent_on_pool | 0/280 | - | 0 |
| F2-c | N1 | control | N1 | equivalent_on_pool | 0/280 | - | 0 |
| F2-c | N2 | control | N2 | equivalent_on_pool | 0/280 | - | 0 |
| F2-c | N4 | control | N4 | equivalent_on_pool | 0/280 | - | 0 |
| F2-c | N5 | control | N5 | equivalent_on_pool | 0/280 | - | 0 |
| F2-c | A1 | mutant | A1 | faulty | 278/280 | objective 278, value 278 | 0 |
| F2-c | A2 | mutant | A2 | faulty | 236/280 | objective 210, status 26, value 210 | 0 |
| F2-c | B1_card | mutant | B1 | faulty | 93/280 | injection 17, objective 76, value 76 | 0 |
| F2-c | B2_set | mutant | B2 | faulty | 280/280 | injection 2, objective 278, value 278 | 0 |
| F2-c | C1_card | mutant | C1 | faulty | 259/280 | injection 12, objective 247, value 247 | 0 |
| F2-c | C3_card | mutant | C3 | faulty | 279/280 | objective 4, status 275, value 4 | 0 |
| F2-c | C3_I0 | mutant | C3 | faulty | 236/280 | injection 14, objective 46, status 176, value 46 | 0 |
| F2-c | D2_dem | mutant | D2 | faulty | 277/280 | objective 92, status 185, value 92 | 0 |
| F2-c | D4_eq | mutant | D4 | faulty | 205/280 | objective 205, value 205 | 0 |
| F2-c | E1_hold | mutant | E1 | faulty | 278/280 | objective 273, value 260 | 0 |
| F2-c | E2_hq | mutant | E2 | faulty | 278/280 | objective 278, value 262 | 0 |
| F2-c | E3 | mutant | E3 | faulty | 280/280 | objective 280, value 280 | 0 |

Raw records: `results/mutants/runs.jsonl` (gitignored). Summary: `results/mutants/summary.md`, `results/mutants/summary.json`.
