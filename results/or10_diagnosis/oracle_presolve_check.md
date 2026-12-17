# Oracle re-check with HiGHS presolve off (OR-10 follow-up)

Archives (read-only): `results/mutants/runs.jsonl`, `results/llm_full/runs.jsonl`. Config: `configs/f1_f2_mutants.yaml`. Solver: highs-1.16.1. No API call. Generated modules ran only in the sandbox worker; trusted mutants ran in-process.

**Self-test (passed).** F2-base/A2 on F2-base/eval/R/051 under MR3_cap_monotone:

| Run | Status | Objective | Expected |
|---|---|---:|---:|
| in-process, presolve on | OPTIMAL | 5,091.54 | 5,091.54 |
| sandbox worker, presolve on | OPTIMAL | 5,091.54 | 5,091.54 |
| sandbox worker, presolve off | OPTIMAL | 4,771.22 | 4,771.22 |
| in-process, presolve off | OPTIMAL | 4,771.22 | 4,771.22 |

## Summary

118 oracle-faulty models re-checked on their first separating instance (17 s, 4 processes). Hashes matched for 118/118 (instances; for held-out candidates also the stored counterexample and the module).

| Population | python_certified | solver_status | not_reproduced | unresolved | needs_review |
|---|---:|---:|---:|---:|---:|
| held_out | 2 | 10 | 0 | 0 | 0 |
| mutant | 93 | 13 | 0 | 0 | 0 |
| **all** | 95 | 23 | 0 | 0 | 0 |

- Separation reproduced with presolve off: 118/118; same separation reasons as archived: 118/118; same candidate status: 118/118.
- Reference optimum verified in Python (V5 requirements and reference-model rows): 118/118. Largest change of the reference optimum against the archive: 0.
- Candidate optima verified feasible in their own model (Python, trusted mutants with an optimum): 92/92; not checkable because the model has variables outside the decision mapping: F1-base/B3.
- Python certificates (a model can have several): requirement violation 54, costlier than verified reference 45, objective mismatch at point 13.

## Per model

| Population | Spec | Model | Class / generator | First separator | Archived reasons | Presolve-off reasons | Python certificate | Verdict |
|---|---|---|---|---|---|---|---|---|
| mutant | F1-a | A1 | A1 | R/002 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-a | A3 | A3 | R/003 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-a | B1_impl | B1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-a | B2_link | B2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-a | C3_pair | C3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-a | D1_rev | D1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-a | D1_two | D1 | R/001 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-a | D2 | D2 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-a | D3_excl | D3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-a | E1 | E1 | R/000 | objective | objective | objective_mismatch_at_point | python_certified |
| mutant | F1-a | E2_pair | E2 | R/001 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-a | E3 | E3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-b | A1 | A1 | R/001 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-b | A2 | A2 | R/000 | status | status | — | solver_status |
| mutant | F1-b | A3 | A3 | R/003 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-b | B1_card | B1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-b | B1_min | B1 | R/024 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-b | B2_link | B2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-b | C1_card | C1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-b | C1_min | C1 | R/000 | status | status | — | solver_status |
| mutant | F1-b | C2_minrot | C2 | R/024 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-b | C3_agg | C3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-b | D2 | D2 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-b | D4_eq | D4 | R/001 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-b | E1 | E1 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F1-b | E3 | E3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-base | A1 | A1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | A2 | A2 | R/000 | status | status | — | solver_status |
| mutant | F1-base | A3 | A3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | B1_cap | B1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | B1_dem | B1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | B2_link | B2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | B3 | B3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-base | C1 | C1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | C2 | C2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | C2_rot | C2 | R/000 | objective, value | objective, value | requirement_violation, costlier_than_verified_reference | python_certified |
| mutant | F1-base | C3_agg | C3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | D2 | D2 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-base | D3 | D3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-base | E1 | E1 | R/000 | objective | objective | objective_mismatch_at_point | python_certified |
| mutant | F1-base | E2 | E2 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F1-base | E3 | E3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-c | A1_z | A1 | R/001 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-c | A3_y | A3 | R/001 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-c | B1_cap | B1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-c | B2_link | B2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-c | B3_min2 | B3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-c | C1_cap | C1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-c | C2_rot | C2 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F1-c | C3_assign | C3 | R/000 | objective, value | objective, value | requirement_violation, costlier_than_verified_reference | python_certified |
| mutant | F1-c | D4_assign | D4 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F1-c | E1 | E1 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F1-c | E2_unit | E2 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F1-c | E3 | E3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-a | A1 | A1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-a | A3_inv | A3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-a | B1_lot | B1 | R/005 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-a | B2_set | B2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-a | C1_lot | C1 | R/000 | status | status | — | solver_status |
| mutant | F2-a | C2_lot | C2 | R/000 | status | status | — | solver_status |
| mutant | F2-a | C3_I0 | C3 | R/000 | objective, value | objective, value | requirement_violation, costlier_than_verified_reference | python_certified |
| mutant | F2-a | D2_tight | D2 | R/014 | status | status | — | solver_status |
| mutant | F2-a | D3_lot | D3 | R/000 | objective, value | objective, value | requirement_violation, costlier_than_verified_reference | python_certified |
| mutant | F2-a | E1_hold | E1 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F2-a | E2_srot | E2 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F2-a | E3 | E3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-b | A1 | A1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-b | A3_inv | A3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-b | B1_inc | B1 | R/002 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-b | B2_set | B2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-b | C1_cap | C1 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-b | C2_rot | C2 | R/000 | status | status | — | solver_status |
| mutant | F2-b | C3_inc_t | C3 | R/000 | status | status | — | solver_status |
| mutant | F2-b | D2_dem | D2 | R/000 | status | status | — | solver_status |
| mutant | F2-b | D3_inc | D3 | R/000 | objective, value | objective, value | requirement_violation, costlier_than_verified_reference | python_certified |
| mutant | F2-b | D4_xor | D4 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-b | E1_setup | E1 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F2-b | E3 | E3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-base | A1 | A1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-base | A2 | A2 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-base | A3_inv | A3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-base | B1_cap | B1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-base | B2_set | B2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-base | B3_inv | B3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-base | C1_cap | C1 | R/000 | objective, value | objective, value | requirement_violation, costlier_than_verified_reference | python_certified |
| mutant | F2-base | C2_rot | C2 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-base | C3_I0 | C3 | R/000 | injection | injection | requirement_violation | python_certified |
| mutant | F2-base | C3_cap | C3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-base | C3_off | C3 | R/000 | status | status | — | solver_status |
| mutant | F2-base | D2_dem | D2 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-base | D3 | D3 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-base | E1_setup | E1 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F2-base | E2_hq | E2 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F2-base | E3 | E3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-c | A1 | A1 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-c | A2 | A2 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-c | B1_card | B1 | R/003 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-c | B2_set | B2 | R/000 | objective, value | objective, value | requirement_violation | python_certified |
| mutant | F2-c | C1_card | C1 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-c | C3_I0 | C3 | R/000 | status | status | — | solver_status |
| mutant | F2-c | C3_card | C3 | R/000 | status | status | — | solver_status |
| mutant | F2-c | D2_dem | D2 | R/000 | status | status | — | solver_status |
| mutant | F2-c | D4_eq | D4 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| mutant | F2-c | E1_hold | E1 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F2-c | E2_hq | E2 | R/000 | objective, value | objective, value | costlier_than_verified_reference, objective_mismatch_at_point | python_certified |
| mutant | F2-c | E3 | E3 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| held_out | F2-a | anthropic/F2-a/sample_03 | claude-haiku-5-5 | R/014 | status | status | — | solver_status |
| held_out | F2-a | anthropic/F2-a/sample_05 | claude-haiku-5-5 | R/014 | status | status | — | solver_status |
| held_out | F2-a | anthropic/F2-a/sample_07 | claude-haiku-5-5 | R/014 | status | status | — | solver_status |
| held_out | F2-a | anthropic/F2-a/sample_08 | claude-haiku-5-5 | R/014 | status | status | — | solver_status |
| held_out | F2-a | gemini/F2-a/sample_01 | gemini-3.5-flash-lite | P2/022 | status | status | — | solver_status |
| held_out | F2-a | gemini/F2-a/sample_03 | gemini-3.5-flash-lite | P2/022 | status | status | — | solver_status |
| held_out | F2-a | gemini/F2-a/sample_04 | gemini-3.5-flash-lite | P2/022 | status | status | — | solver_status |
| held_out | F2-a | gemini/F2-a/sample_05 | gemini-3.5-flash-lite | R/014 | status | status | — | solver_status |
| held_out | F2-a | gemini/F2-a/sample_06 | gemini-3.5-flash-lite | P2/022 | status | status | — | solver_status |
| held_out | F2-a | gemini/F2-a/sample_07 | gemini-3.5-flash-lite | P2/022 | status | status | — | solver_status |
| held_out | F2-c | anthropic/F2-c/sample_04 | claude-haiku-5-5 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |
| held_out | F2-c | anthropic/F2-c/sample_06 | claude-haiku-5-5 | R/000 | objective, value | objective, value | costlier_than_verified_reference | python_certified |

## Status separations

- F1-b A2 on F1-b/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 1,488.39 verified feasible in Python; in the candidate model the verified reference optimum violates integrality (largest gap 0.48) (Python).
- F1-b C1_min on F1-b/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 1,488.39 verified feasible in Python; in the candidate model the verified reference optimum violates row `minship_rev[j2]` by 100.52 (Python).
- F1-base A2 on F1-base/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 9,883.93 verified feasible in Python; in the candidate model the verified reference optimum violates integrality (largest gap 0.47) (Python).
- F2-a C1_lot on F2-a/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 321.332 verified feasible in Python; in the candidate model the verified reference optimum violates row `lot_rev[p2,t2]` by 92.0848 (Python).
- F2-a C2_lot on F2-a/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 321.332 verified feasible in Python; in the candidate model the verified reference optimum violates row `lot_rot[p1,t7]` by 20.27 (Python).
- F2-a D2_tight on F2-a/oracle/R/014: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 533.628 verified feasible in Python; in the candidate model the verified reference optimum violates row `set_tight[p2,t7]` by 58.4 (Python).
- F2-b C2_rot on F2-b/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 1,870.67 verified feasible in Python; in the candidate model the verified reference optimum violates row `cap_rot[t2]` by 290.792 (Python).
- F2-b C3_inc_t on F2-b/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 1,870.67 verified feasible in Python; in the candidate model the verified reference optimum violates row `inc_shift[1]` by 1 (Python).
- F2-b D2_dem on F2-b/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 1,870.67 verified feasible in Python; in the candidate model the verified reference optimum violates row `set_dem[p2,t2]` by 148.65 (Python).
- F2-base C3_off on F2-base/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 11,957.2 verified feasible in Python; in the candidate model the verified reference optimum violates row `bal_off[p3,t1]` by 822.88 (Python).
- F2-c C3_I0 on F2-c/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 3,188.76 verified feasible in Python; in the candidate model the verified reference optimum violates row `bal_noi0[p3,t1]` by 322 (Python).
- F2-c C3_card on F2-c/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 3,188.76 verified feasible in Python; in the candidate model the verified reference optimum violates row `card_all` by 5 (Python).
- F2-c D2_dem on F2-c/oracle/R/000: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 3,188.76 verified feasible in Python; in the candidate model the verified reference optimum violates row `set_dem[p3,t2]` by 475 (Python).
- F2-a full/anthropic/F2-a/sample_03 on F2-a/oracle/R/014: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 533.628 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/anthropic/F2-a/sample_05 on F2-a/oracle/R/014: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 533.628 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/anthropic/F2-a/sample_07 on F2-a/oracle/R/014: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 533.628 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/anthropic/F2-a/sample_08 on F2-a/oracle/R/014: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 533.628 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/gemini/F2-a/sample_01 on F2-a/oracle/P2/022: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 252.498 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/gemini/F2-a/sample_03 on F2-a/oracle/P2/022: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 252.498 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/gemini/F2-a/sample_04 on F2-a/oracle/P2/022: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 252.498 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/gemini/F2-a/sample_05 on F2-a/oracle/R/014: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 533.628 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/gemini/F2-a/sample_06 on F2-a/oracle/P2/022: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 252.498 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).
- F2-a full/gemini/F2-a/sample_07 on F2-a/oracle/P2/022: candidate PROVEN_INFEASIBLE with presolve off; reference optimum 252.498 verified feasible in Python; no Python check of the candidate's rows (sandboxed module).

## Conclusion

Every one of the 118 oracle-faulty labels survives the presolve-off re-check of its first separating instance: 95 separations are certified by Python checks on concrete points and 23 rest on a presolve-off status proof against a Python-verified reference optimum. No ground-truth label depends on the presolve defects documented in `report.md`. The check covers the oracle's first separator only; it does not re-check validator solves or oracle passes.
