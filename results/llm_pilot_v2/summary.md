# LLM candidate evaluation (pilot_v2)

Candidates: 16
Generation records captured: 16
Observed cohort list-price estimate: $0.030410
Wall time: 691.1 s

## V0 pass rate by generator

| Generator | Pass | Other V0 outcomes |
|---|---:|---|
| claude-haiku-5-5 | 100.0% (8/8) | None |
| gemini-3.5-flash-lite | 87.5% (7/8) | 1 runtime error |

## Oracle labels by generator

| Generator | Faulty | Equivalent | Unresolved | V0 passing |
|---|---:|---:|---:|---:|
| claude-haiku-5-5 | 1 (12.5%) | 7 | 0 | 8 |
| gemini-3.5-flash-lite | 1 (14.3%) | 6 | 0 | 7 |

## Validator rates per candidate and replicate

| Validator | Raw flags | Faulty detection | Strict false alarms | Region only | Unresolved |
|---|---:|---:|---:|---:|---:|
| S@R@10:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| S@R@1:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| S@R@5:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| S@T@10:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| S@T@1:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| S@T@5:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V0@10:R | 2 | 25.0% (2/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V0@1:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V0@1:nominal | 1 | 0.0% (0/2) | 0.0% (0/13) | 0 | 0 (0 records) |
| V0@25:R | 2 | 25.0% (2/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V0@5:R | 1 | 12.5% (1/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V1 | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V2+X@10:R | 4 | 50.0% (4/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V2+X@1:R | 2 | 25.0% (2/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V2+X@5:R | 4 | 50.0% (4/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V2+XSW@10:R | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| V2+XSW@1:R | 30 | 75.0% (6/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| V2+XSW@5:R | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| V2@10:R | 4 | 50.0% (4/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V2@1:R | 2 | 25.0% (2/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V2@25:R | 4 | 50.0% (4/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V2@5:R | 4 | 50.0% (4/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V3+X@10:T | 11 | 50.0% (4/8) | 0.0% (0/45) | 7 | 0 (0 records) |
| V3+X@1:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V3+X@5:T | 10 | 50.0% (4/8) | 0.0% (0/46) | 6 | 0 (0 records) |
| V3+XSW@10:T | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| V3+XSW@1:T | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| V3+XSW@5:T | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| V3@10:T | 4 | 50.0% (4/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V3@1:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V3@25:T | 4 | 50.0% (4/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V3@5:T | 4 | 50.0% (4/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V4@10:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V4@10:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V4@1:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V4@1:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V4@25:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V4@25:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V4@5:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V4@5:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V5@10:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V5@10:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V5@1:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V5@1:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V5@25:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V5@25:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V5@5:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| V5@5:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| W@R@10:R | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| W@R@1:R | 28 | 50.0% (4/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| W@R@5:R | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| W@T@10:T | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| W@T@1:T | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| W@T@5:T | 32 | 100.0% (8/8) | 0.0% (0/28) | 24 | 0 (0 records) |
| X_c2r@R@10:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_c2r@R@1:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_c2r@R@5:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_c2r@T@10:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_c2r@T@1:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_c2r@T@5:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_r2c@R@10:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_r2c@R@1:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_r2c@R@5:R | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_r2c@T@10:T | 8 | 12.5% (1/8) | 0.0% (0/45) | 7 | 0 (0 records) |
| X_r2c@T@1:T | 0 | 0.0% (0/8) | 0.0% (0/52) | 0 | 0 (0 records) |
| X_r2c@T@5:T | 7 | 12.5% (1/8) | 0.0% (0/46) | 6 | 0 (0 records) |

## G3 Pilot Gate Checks

- K2 F1 **not_evaluable** (V1 pass n/a, V2@5 detection n/a)
- K2 F2 **does_not_fire** (V1 pass 8/8, V2@5 detection 4/8)
- Pooled early K2 signal **does_not_fire** (V1 pass 8/8, V2@5 detection 4/8)
- K3 natural faulty candidates: **2**, with a 25-candidate threshold
- K3 gate status: **pilot_sample_only** (insufficient_pilot_sample)
- Projected faulty candidates across full-run generator strata: 16.0 of 128, pilot extrapolation
- Early K3 V4/V5 equivalent-candidate false alarms at N=25: **evaluable** (V4_R 0/52, V4_T 0/52, V5_R 0/52, V5_T 0/52)

## Measured and projected costs

- Observed cohort list-price estimate: $0.030410 across 16/16 completed records, including cached outputs
- Cohort tokens: input 10269, output 27174, thinking 0
- Newly incurred calls: 16 records, 16 attempts, estimated $0.030410
- Projected cost for 128 candidates (complete_cohort_projection): $0.243282
- Projected cost for 1375 critic Batch calls under configured token and price assumptions: $2.337500

List-price usage estimates are not account billing. Cached cohort records are included in observed cohort cost and latency, then excluded from newly incurred cost.
Cohort generation latency totals 130.8 s over completed records, including cached outputs. Mean 8.2 s per record.
