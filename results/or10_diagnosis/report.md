# OR-10 diagnosis: contradictory V4 subchecks

Archive: `results/ref_free_mutants/runs.jsonl` (read-only, run `20261213T235514Z-91171a20`, highs-1.16.1). Diagnosis solver: highs-1.16.1. No API call; trusted mutants run in-process.

## F2-base/A2 on F2-base/eval/R/051 under MR3_cap_monotone

Referee: the archived base plan stays feasible at 1.5x capacity and costs 5,015.2961; the archived MR3 optimum is 5,091.5361.

- Archived: flag, `transformed objective 5091.5361, expected <= 5015.2961 (tol 0.0509)`. Transformed solve OPTIMAL 5,091.5361 (dual bound 5,091.5361).
- Reproduced in-process with the archived settings: identical (base 5,015.2961, transformed 5,091.5361).
- Transformation: changed keys and ratios {'C': [1.5]} (registered: C (F2) or u (F1) x 1.5).
- Mutant vs reference on the transformed data: rows removed [], rows added [], domain changes {'NonNegativeReals -> NonNegativeIntegers': 24} on ['q'].

| Certificate (Python evaluation) | Max row violation | Worst row | Integrality gap | Objective | Verified |
|---|---:|---|---:|---:|---|
| base plan in the original model | 2.84217e-14 | bal[p3,t4] | 0 | 5,015.2961 | True |
| base plan in the enlarged model | 2.84217e-14 | bal[p3,t4] | 0 | 5,015.2961 | True |
| presolve-off optimum of the enlarged model | 2.59237e-14 | bal[p2,t5] | 2.92079e-13 | 4,771.2161 | True |

Minimum capacity slack, base plan in the original model: 1.09; base plan in the enlarged model: 195.855.

| Solver variant | Status | Objective / distance | Dual bound | Nodes |
|---|---|---:|---:|---:|
| archived settings (presolve on) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve off | OPTIMAL | 4,771.2161 | 4,771.2161 | 7 |
| mip_rel_gap = mip_abs_gap = 0 | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| random_seed = 1 | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| random_seed = 2 | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| random_seed = 3 | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| random_seed = 4 | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| random_seed = 5 | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| mip_allow_restart = false | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| mip_detect_symmetry = false | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 5 (Dominated column) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 6 (Forcing row) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 7 (Forcing column) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 8 (Free column substitution) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 9 (Doubleton equation) | OPTIMAL | 4,771.2161 | 4,771.2161 | 1 |
| presolve_rule_off bit 10 (Dependent equations) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 11 (Dependent free columns) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 12 (Aggregator) | OPTIMAL | 4,771.2161 | 4,771.2161 | 1 |
| presolve_rule_off bit 13 (Parallel rows and columns) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 14 (Sparsify) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 15 (Probing) | OPTIMAL | 4,771.2161 | 4,771.2161 | 5 |
| presolve_rule_off bit 16 (Enumeration) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 17 (Dual fixing) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 18 (Zero cost singleton) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 19 (Column stuffing) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 20 (Dual-fixing probing) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |
| presolve_rule_off bit 21 (Initial sweep) | OPTIMAL | 5,091.5361 | 5,091.5361 | 1 |

**Root cause.** Solver defect. HiGHS highs-1.16.1 with presolve on reports OPTIMAL 5091.5361 with dual bound 5091.5361 for the enlarged model. The archived base plan is feasible there (max row violation 2.84e-14, integrality gap 0.00e+00) at cost 5015.2961, and the presolve-off optimum 4771.2161 is verified feasible as well (max row violation 2.59e-14). The reported dual bound is therefore invalid by at least 320.3200. The transformation changes only C, by the registered factor, and the mutant differs from the reference only in the domain of q. Variants that reproduce the wrong value: 23 of 27; presolve off and single presolve rules switched off (presolve_rule_off bit 9 (Doubleton equation), presolve_rule_off bit 12 (Aggregator), presolve_rule_off bit 15 (Probing)) restore a value at or below the witness cost.

## F1-c/C3_assign on F1-c/eval/R/073 under MR2_cost_scale

Referee: the base decisions cost exactly 2.5 x 1,732 = 4,330 in the scaled model, equal to the scaled optimum.

- Archived: flag, `base decisions have no witness in the scaled optimal objective band`. Transformed solve OPTIMAL 4,330 (dual bound 4,330). Witness: PROVEN_INFEASIBLE at node 0.
- Reproduced in-process with the archived settings: identical (base 1,732, transformed 4,330, witness PROVEN_INFEASIBLE).
- Transformation: changed keys and ratios {'c': [2.5], 'f': [2.5]} (registered: cost keys x 2.5).
- Mutant vs reference on the transformed data: rows removed ['asg'], rows added ['asg_j'], domain changes {} on [].

| Certificate (Python evaluation) | Max row violation | Worst row | Integrality gap | Objective | Verified |
|---|---:|---|---:|---:|---|
| base decisions in the scaled model | 0 | — | 0 | 4,330 | True |

Objective band: bound 4,330.0433, base-point cost 4,330, slack 0.0433; scaled optimum 4,330 = 2.5 x base 4,330.

| Solver variant | Status | Objective / distance | Dual bound | Nodes |
|---|---|---:|---:|---:|
| injection without the objective band (presolve on) | OPTIMAL | 0 | — | — |
| archived settings (presolve on) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve off | OPTIMAL | 0 | — | 1 |
| mip_rel_gap = mip_abs_gap = 0 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 1 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 2 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 3 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 4 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 5 | PROVEN_INFEASIBLE | — | — | 0 |
| mip_allow_restart = false | PROVEN_INFEASIBLE | — | — | 0 |
| mip_detect_symmetry = false | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 5 (Dominated column) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 6 (Forcing row) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 7 (Forcing column) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 8 (Free column substitution) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 9 (Doubleton equation) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 10 (Dependent equations) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 11 (Dependent free columns) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 12 (Aggregator) | OPTIMAL | 0 | — | 0 |
| presolve_rule_off bit 13 (Parallel rows and columns) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 14 (Sparsify) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 15 (Probing) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 16 (Enumeration) | OPTIMAL | 0 | — | 0 |
| presolve_rule_off bit 17 (Dual fixing) | OPTIMAL | 0 | — | 0 |
| presolve_rule_off bit 18 (Zero cost singleton) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 19 (Column stuffing) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 20 (Dual-fixing probing) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 21 (Initial sweep) | PROVEN_INFEASIBLE | — | — | 0 |

**Root cause.** Solver defect. The injection model (candidate rows of the scaled model, objective band <= 4330.043300, distance rows) contains the base decisions: max row violation 0.00e+00, integrality gap 0.00e+00, scaled cost 4330.00000000 with band slack 0.043300. HiGHS highs-1.16.1 with presolve on nevertheless returns PROVEN_INFEASIBLE at node 0. With presolve off the probe finds the point at distance 0.0. Without the band the probe accepts the point with presolve on. The transformation scales only the registered cost keys by 2.5. Rules whose removal alone restores feasibility: presolve_rule_off bit 12 (Aggregator), presolve_rule_off bit 16 (Enumeration), presolve_rule_off bit 17 (Dual fixing).

## F2-b/C1_cap on F2-b/eval/P6/008 under MR2_cost_scale

Referee: the base decisions cost 2.5 x 34,797.25381039 = 86,993.13452597 in the scaled model, equal to the scaled optimum.

- Archived: flag, `base decisions have no witness in the scaled optimal objective band`. Transformed solve OPTIMAL 86,993.1345 (dual bound 86,993.1345). Witness: PROVEN_INFEASIBLE at node 0.
- Reproduced in-process with the archived settings: identical (base 34,797.2538, transformed 86,993.1345, witness PROVEN_INFEASIBLE).
- Transformation: changed keys and ratios {'h': [2.5], 's': [2.5]} (registered: cost keys x 2.5).
- Mutant vs reference on the transformed data: rows removed ['cap'], rows added ['cap_rev'], domain changes {} on [].

| Certificate (Python evaluation) | Max row violation | Worst row | Integrality gap | Objective | Verified |
|---|---:|---|---:|---:|---|
| base decisions in the scaled model | 2.84217e-14 | bal[p2,t5] | 0 | 86,993.1345 | True |

Objective band: bound 86,994.0045, base-point cost 86,993.1345, slack 0.8699; scaled optimum 86,993.1345 = 2.5 x base 86,993.1345.

| Solver variant | Status | Objective / distance | Dual bound | Nodes |
|---|---|---:|---:|---:|
| injection without the objective band (presolve on) | OPTIMAL | 0 | — | — |
| archived settings (presolve on) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve off | OPTIMAL | 0 | — | 1 |
| mip_rel_gap = mip_abs_gap = 0 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 1 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 2 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 3 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 4 | PROVEN_INFEASIBLE | — | — | 0 |
| random_seed = 5 | PROVEN_INFEASIBLE | — | — | 0 |
| mip_allow_restart = false | PROVEN_INFEASIBLE | — | — | 0 |
| mip_detect_symmetry = false | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 5 (Dominated column) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 6 (Forcing row) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 7 (Forcing column) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 8 (Free column substitution) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 9 (Doubleton equation) | OPTIMAL | 0 | — | 1 |
| presolve_rule_off bit 10 (Dependent equations) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 11 (Dependent free columns) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 12 (Aggregator) | OPTIMAL | 0 | — | 0 |
| presolve_rule_off bit 13 (Parallel rows and columns) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 14 (Sparsify) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 15 (Probing) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 16 (Enumeration) | OPTIMAL | 3.97805e-17 | — | 0 |
| presolve_rule_off bit 17 (Dual fixing) | OPTIMAL | 0 | — | 0 |
| presolve_rule_off bit 18 (Zero cost singleton) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 19 (Column stuffing) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 20 (Dual-fixing probing) | PROVEN_INFEASIBLE | — | — | 0 |
| presolve_rule_off bit 21 (Initial sweep) | PROVEN_INFEASIBLE | — | — | 0 |

**Root cause.** Solver defect. The injection model (candidate rows of the scaled model, objective band <= 86994.004457, distance rows) contains the base decisions: max row violation 2.84e-14, integrality gap 0.00e+00, scaled cost 86993.13452597 with band slack 0.869931. HiGHS highs-1.16.1 with presolve on nevertheless returns PROVEN_INFEASIBLE at node 0. With presolve off the probe finds the point at distance 0.0. Without the band the probe accepts the point with presolve on. The transformation scales only the registered cost keys by 2.5. Rules whose removal alone restores feasibility: presolve_rule_off bit 9 (Doubleton equation), presolve_rule_off bit 12 (Aggregator), presolve_rule_off bit 16 (Enumeration), presolve_rule_off bit 17 (Dual fixing).

## Scan of every archived V4 flag with presolve off

6,969 flags re-run through the unchanged V4 code with HiGHS presolve off (105 s on 4 processes). The suite reconstruction reproduced all 4,704 archived V4 suite rows first.

| Relation | certified artefact | persists |
|---|---:|---:|
| MR1_relabel | 0 | 950 |
| MR2_cost_scale | 2 | 32 |
| MR3_cap_monotone | 1 | 1868 |
| MR4_cost_monotone | 0 | 601 |
| MR5_lp_bound | 0 | 645 |
| MR6_zero_demand | 0 | 419 |
| MR7_dominated_option | 0 | 2451 |
| **all** | 3 | 6966 |

Certified artefacts:

- F2-b/C1_cap F2-b/eval/P6/008 MR2_cost_scale → pass: archived witness infeasibility refuted: base decisions verified inside the band
- F1-c/C3_assign F1-c/eval/R/073 MR2_cost_scale → pass: archived witness infeasibility refuted: base decisions verified inside the band
- F2-base/A2 F2-base/eval/R/051 MR3_cap_monotone → pass: archived transformed optimum 5091.54 refuted by a verified point of cost 4771.22

Suite impact without certified artefacts: 3 V4 suite rows change.

- F2-base/A2 arm R N=5 replicate 2: flag → pass
- F2-base/A2 arm R N=10 replicate 2: flag → pass
- F2-base/A2 arm R N=25 replicate 2: flag → pass
Mutant pair and model counts that change: R@5: pairs 113→112; R@10: pairs 120→119; R@25: pairs 129→128; R@5: models 33→32; R@10: models 33→32; R@25: models 34→33.
Class-level pair counts that change: A2 R@5: 1/16 → 0/16; A2 R@10: 1/16 → 0/16; A2 R@25: 1/16 → 0/16.

Suite impact without every presolve-sensitive flag: 3 V4 suite rows change.

- F2-base/A2 arm R N=5 replicate 2: flag → pass
- F2-base/A2 arm R N=10 replicate 2: flag → pass
- F2-base/A2 arm R N=25 replicate 2: flag → pass
Mutant pair and model counts that change: R@5: pairs 113→112; R@10: pairs 120→119; R@25: pairs 129→128; R@5: models 33→32; R@10: models 33→32; R@25: models 34→33.
Class-level pair counts that change: A2 R@5: 1/16 → 0/16; A2 R@10: 1/16 → 0/16; A2 R@25: 1/16 → 0/16.

V4 flags per relation, archived → adjudicated: MR1_relabel 950 → 950; MR2_cost_scale 34 → 32; MR3_cap_monotone 1,869 → 1,868; MR4_cost_monotone 601 → 601; MR5_lp_bound 645 → 645; MR6_zero_demand 419 → 419; MR7_dominated_option 2,451 → 2,451.

## Recommendation

All three contradictions are HiGHS presolve defects, not errors in the V4 transformations or the mutant builders: each record reproduces exactly, the transformed data and the mutant structure are as registered, a point verified in Python refutes the archived solver claim, and the claim disappears with presolve off. The exhaustive scan re-ran all 6,969 archived V4 flags with presolve off: exactly the three named subchecks are certified artefacts and every other flag persists. Removing the artefacts changes 3 V4 suite row(s), on arm(s) R, and no control outcome. Quarantine is the cleaner choice under the frozen protocol: keep the archive and the solver configuration, report the three subchecks as solver artefacts in a labelled post-freeze note with this report, and print the archived and adjudicated counts side by side where they appear (V4 relation totals and the random-arm V4 counts). No targeted-arm, control, Holm-family, Table 9 or Table 13 number changes, so a code fix and V4 rerun would alter the frozen configuration without changing a reported result. The scan itself is the targeted offline re-run. Residual risk: the scan re-checks flags only. A presolve defect that hides a violation (a false pass) or distorts a solve used by V0-V3, V5 or the oracle is not covered; a presolve-off re-check of the oracle's first separator per faulty model would bound that risk cheaply.
