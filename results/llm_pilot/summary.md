# LLM candidate evaluation (pilot)

Candidates: 16
Generation records captured: 16
Observed cohort list-price estimate: $0.167722
Wall time: 101.2 s

## V0 pass rate by generator

| Generator | Pass | Other V0 outcomes |
|---|---:|---|
| claude-sonnet-5-5 | 50.0% (4/8) | 4 contract index fail |
| gemini-3.5-flash-lite | 87.5% (7/8) | 1 contract index fail |

## Oracle labels by generator

| Generator | Faulty | Equivalent | Unresolved | V0 passing |
|---|---:|---:|---:|---:|
| claude-sonnet-5-5 | 1 (25.0%) | 3 | 0 | 4 |
| gemini-3.5-flash-lite | 1 (14.3%) | 6 | 0 | 7 |

## Validator rates per candidate and replicate

| Validator | Raw flags | Faulty detection | Equivalent false alarms | Region only | Unresolved |
|---|---:|---:|---:|---:|---:|
| S@R@10:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| S@R@1:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| S@R@5:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| S@T@10:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| S@T@1:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| S@T@5:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V0@10:R | 2 | 25.0% (2/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V0@1:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V0@1:nominal | 5 | 0.0% (0/2) | 0.0% (0/9) | 0 | 0 (0 records) |
| V0@25:R | 2 | 25.0% (2/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V0@5:R | 1 | 12.5% (1/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V1 | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V2+X@10:R | 4 | 50.0% (4/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V2+X@1:R | 2 | 25.0% (2/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V2+X@5:R | 4 | 50.0% (4/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V2+XSW@10:R | 24 | 100.0% (8/8) | 0.0% (0/20) | 16 | 0 (0 records) |
| V2+XSW@1:R | 22 | 75.0% (6/8) | 0.0% (0/20) | 16 | 0 (0 records) |
| V2+XSW@5:R | 24 | 100.0% (8/8) | 0.0% (0/20) | 16 | 0 (0 records) |
| V2@10:R | 4 | 50.0% (4/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V2@1:R | 2 | 25.0% (2/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V2@25:R | 4 | 50.0% (4/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V2@5:R | 4 | 50.0% (4/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V3+X@10:T | 10 | 50.0% (4/8) | 16.7% (6/36) | 0 | 0 (0 records) |
| V3+X@1:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V3+X@5:T | 10 | 50.0% (4/8) | 16.7% (6/36) | 0 | 0 (0 records) |
| V3+XSW@10:T | 24 | 100.0% (8/8) | 23.1% (6/26) | 10 | 0 (0 records) |
| V3+XSW@1:T | 23 | 100.0% (8/8) | 0.0% (0/21) | 15 | 0 (0 records) |
| V3+XSW@5:T | 24 | 100.0% (8/8) | 23.1% (6/26) | 10 | 0 (0 records) |
| V3@10:T | 4 | 50.0% (4/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V3@1:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V3@25:T | 4 | 50.0% (4/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V3@5:T | 4 | 50.0% (4/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V4@10:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V4@10:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V4@1:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V4@1:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V4@25:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V4@25:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V4@5:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V4@5:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V5@10:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V5@10:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V5@1:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V5@1:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V5@25:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V5@25:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V5@5:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| V5@5:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| W@R@10:R | 24 | 100.0% (8/8) | 0.0% (0/20) | 16 | 0 (0 records) |
| W@R@1:R | 20 | 50.0% (4/8) | 0.0% (0/20) | 16 | 0 (0 records) |
| W@R@5:R | 24 | 100.0% (8/8) | 0.0% (0/20) | 16 | 0 (0 records) |
| W@T@10:T | 24 | 100.0% (8/8) | 0.0% (0/20) | 16 | 0 (0 records) |
| W@T@1:T | 23 | 100.0% (8/8) | 0.0% (0/21) | 15 | 0 (0 records) |
| W@T@5:T | 24 | 100.0% (8/8) | 0.0% (0/20) | 16 | 0 (0 records) |
| X@R@10:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| X@R@1:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| X@R@5:R | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| X@T@10:T | 7 | 12.5% (1/8) | 16.7% (6/36) | 0 | 0 (0 records) |
| X@T@1:T | 0 | 0.0% (0/8) | 0.0% (0/36) | 0 | 0 (0 records) |
| X@T@5:T | 7 | 12.5% (1/8) | 16.7% (6/36) | 0 | 0 (0 records) |

## G3 Pilot Gate Checks

- K2 F1 **not_evaluable** (V1 pass n/a, V2@5 detection n/a)
- K2 F2 **does_not_fire** (V1 pass 8/8, V2@5 detection 4/8)
- Pooled early K2 signal **does_not_fire** (V1 pass 8/8, V2@5 detection 4/8)
- K3 natural faulty candidates: **2**, with a 25-candidate threshold
- K3 gate status: **pilot_sample_only** (insufficient_pilot_sample)
- Projected faulty candidates across full-run generator strata: 16.0 of 128, pilot extrapolation
- Early K3 V4/V5 equivalent-candidate false alarms at N=25: **evaluable** (V4_R 0/36, V4_T 0/36, V5_R 0/36, V5_T 0/36)

## Measured and projected costs

- Observed cohort list-price estimate: $0.167722 across 16/16 completed records, including cached outputs
- Cohort tokens: input 9637, output 20465, thinking 0
- Newly incurred calls: 0 records, 0 attempts, estimated $0.000000
- Projected cost for 128 candidates (complete_cohort_projection): $1.341774
- Projected cost for 1375 critic Batch calls under configured token and price assumptions: $2.337500

List-price usage estimates are not account billing. Cached cohort records are included in observed cohort cost and latency, then excluded from newly incurred cost.
Cohort generation latency totals 277.7 s over completed records, including cached outputs. Mean 17.4 s per record.
