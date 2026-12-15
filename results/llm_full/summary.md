# LLM candidate evaluation (full)

Candidates: 128
Generation records captured: 128
Observed cohort list-price estimate: $0.240584
Wall time: 6070.6 s

## V0 pass rate by generator

| Generator | Pass | Other V0 outcomes |
|---|---:|---|
| claude-haiku-5-5 | 98.4% (63/64) | 1 infeasible |
| gemini-3.5-flash-lite | 78.1% (50/64) | 9 runtime error, 5 sandbox import fail |

## Oracle labels by generator

| Generator | Faulty | Equivalent | Unresolved | V0 passing |
|---|---:|---:|---:|---:|
| claude-haiku-5-5 | 6 (9.5%) | 57 | 0 | 63 |
| gemini-3.5-flash-lite | 6 (12.0%) | 44 | 0 | 50 |

## Validator rates per candidate and replicate

| Validator | Raw flags | Faulty detection | Strict false alarms | Region only | Unresolved |
|---|---:|---:|---:|---:|---:|
| S@R@10:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| S@R@1:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| S@R@5:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| S@T@10:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| S@T@1:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| S@T@5:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V0@10:R | 8 | 16.7% (8/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V0@1:R | 6 | 12.5% (6/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V0@1:nominal | 15 | 0.0% (0/12) | 0.0% (0/101) | 0 | 0 (0 records) |
| V0@25:R | 18 | 37.5% (18/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V0@5:R | 8 | 16.7% (8/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V1 | 8 | 16.7% (8/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V2+X@10:R | 21 | 43.8% (21/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V2+X@1:R | 8 | 16.7% (8/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V2+X@5:R | 12 | 25.0% (12/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V2+XSW@10:R | 196 | 100.0% (48/48) | 0.0% (0/256) | 148 | 0 (0 records) |
| V2+XSW@1:R | 185 | 79.2% (38/48) | 0.0% (0/257) | 147 | 0 (0 records) |
| V2+XSW@5:R | 196 | 100.0% (48/48) | 0.0% (0/256) | 148 | 0 (0 records) |
| V2@10:R | 21 | 43.8% (21/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V2@1:R | 8 | 16.7% (8/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V2@25:R | 28 | 58.3% (28/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V2@5:R | 12 | 25.0% (12/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V3+X@10:T | 75 | 58.3% (28/48) | 0.0% (0/357) | 47 | 0 (0 records) |
| V3+X@1:T | 8 | 16.7% (8/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V3+X@5:T | 57 | 25.0% (12/48) | 0.0% (0/359) | 45 | 0 (0 records) |
| V3+XSW@10:T | 196 | 100.0% (48/48) | 0.0% (0/256) | 148 | 0 (0 records) |
| V3+XSW@1:T | 193 | 100.0% (48/48) | 0.0% (0/259) | 145 | 0 (0 records) |
| V3+XSW@5:T | 196 | 100.0% (48/48) | 0.0% (0/256) | 148 | 0 (0 records) |
| V3@10:T | 27 | 56.2% (27/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V3@1:T | 8 | 16.7% (8/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V3@25:T | 28 | 58.3% (28/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V3@5:T | 12 | 25.0% (12/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V4@10:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V4@10:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V4@1:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V4@1:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V4@25:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V4@25:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V4@5:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V4@5:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V5@10:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V5@10:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V5@1:R | 0 | 0.0% (0/42) | 0.0% (0/404) | 0 | 0 (0 records) |
| V5@1:T | 0 | 0.0% (0/46) | 0.0% (0/404) | 0 | 0 (0 records) |
| V5@25:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V5@25:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V5@5:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| V5@5:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| W@R@10:R | 196 | 100.0% (48/48) | 0.0% (0/256) | 148 | 0 (0 records) |
| W@R@1:R | 177 | 62.5% (30/48) | 0.0% (0/257) | 147 | 0 (0 records) |
| W@R@5:R | 192 | 91.7% (44/48) | 0.0% (0/256) | 148 | 0 (0 records) |
| W@T@10:T | 196 | 100.0% (48/48) | 0.0% (0/256) | 148 | 0 (0 records) |
| W@T@1:T | 185 | 83.3% (40/48) | 0.0% (0/259) | 145 | 0 (0 records) |
| W@T@5:T | 192 | 91.7% (44/48) | 0.0% (0/256) | 148 | 0 (0 records) |
| X_c2r@R@10:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_c2r@R@1:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_c2r@R@5:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_c2r@T@10:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_c2r@T@1:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_c2r@T@5:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_r2c@R@10:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_r2c@R@1:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_r2c@R@5:R | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_r2c@T@10:T | 54 | 14.6% (7/48) | 0.0% (0/357) | 47 | 0 (0 records) |
| X_r2c@T@1:T | 0 | 0.0% (0/48) | 0.0% (0/404) | 0 | 0 (0 records) |
| X_r2c@T@5:T | 45 | 0.0% (0/48) | 0.0% (0/359) | 45 | 0 (0 records) |

## G3 Pilot Gate Checks

- K2 F1 **not_evaluable** (V1 pass n/a, V2@5 detection n/a)
- K2 F2 **does_not_fire** (V1 pass 40/48, V2@5 detection 12/48)
- Pooled early K2 signal **does_not_fire** (V1 pass 40/48, V2@5 detection 12/48)
- K3 natural faulty candidates: **12**, with a 25-candidate threshold
- K3 gate status: **below_threshold** (use_mutant_evaluation_as_primary)
- Projected faulty candidates across full-run generator strata: 12.0 of 128, pilot extrapolation
- Early K3 V4/V5 equivalent-candidate false alarms at N=25: **evaluable** (V4_R 0/404, V4_T 0/404, V5_R 0/404, V5_T 0/404)

## Measured and projected costs

- Observed cohort list-price estimate: $0.240584 across 128/128 completed records, including cached outputs
- Cohort tokens: input 82152, output 220267, thinking 0
- Newly incurred calls: 128 records, 163 attempts, estimated $0.240584
- Projected cost for 128 candidates (complete_cohort_projection): $0.240584
- Projected cost for 1375 critic Batch calls under configured token and price assumptions: $11.000000

List-price usage estimates are not account billing. Cached cohort records are included in observed cohort cost and latency, then excluded from newly incurred cost.
Cohort generation latency totals 1537.0 s over completed records, including cached outputs. Mean 12.0 s per record.
