# Pre-registered statistical and cost–recall summary

D-005 protocol-v1. Exact paired McNemar tests use model-level outcomes aggregated as any detection across registered replicates. Models sharing a specification are dependent, so results are benchmark-specific.

## Confirmatory paired tests

Working-model analyses: each test treats the paired model outcomes as exchangeable. Models of one specification share its specification, template and reference, so the conditional binomial law is a working assumption (see the specification-level sensitivity below).

| Row | Comparison | Resolved / eligible | b | c | Effect (A−B) | Exact p | Holm p |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | V3@10 vs V2@10, V1-pass faulty mutants | 13/13 | 1 | 0 | 0.077 | 1 | 1 |
| 2 | V5@T@5 vs V4@T@5, B2 and D1-D4 | 24/26 | 13 | 2 | 0.458 | 0.00738525 | 0.029541 |
| 3 | V6 vs V5@T@10 detection | 101/106 | 15 | 0 | 0.149 | 6.10352e-05 | 0.000305176 |
| 4 | V6 vs V5@T@10 false alarms, pooled N1-N5 controls | 33/33 | 0 | 0 | 0.000 | 1 | 1 |
| 5 | V3+XSW@10 vs V3@10, V1-pass faulty mutants | 13/13 | 1 | 0 | 0.077 | 1 | 1 |

### Specification-level sensitivity (exploratory)

Net discordant difference b − c per specification and an exact two-sided sign-flip test over the 8 specifications (256 sign assignments), Holm-adjusted over the five rows. It assumes independent, sign-symmetric specification effects with eight deliberately chosen specifications, and illustrates the dependence on the unit of analysis; it does not replace the tests above and supports no population inference.

| Row | F1-base | F1-a | F1-b | F1-c | F2-base | F2-a | F2-b | F2-c | Σ | Sign-flip p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 256/256 = 1 | 1 |
| 2 | 2 | 1 | 1 | 2 | 2 | 1 | 2 | 0 | 11 | 4/256 = 0.015625 | 0.0625 |
| 3 | 3 | 2 | 2 | 1 | 3 | 1 | 1 | 2 | 15 | 2/256 = 0.0078125 | 0.0390625 |
| 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 256/256 = 1 | 1 |
| 5 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 256/256 = 1 | 1 |

## Additional comparisons outside the Holm family

| Row | Comparison | n | b | c | Effect (A−B) | Exact p |
|---|---|---:|---:|---:|---:|---:|
| E1 | V2@5 vs V1 | 106 | 11 | 0 | 0.104 | 0.000976562 |
| E2 | V3@5 vs V2@5 | 106 | 0 | 0 | 0.000 | 1 |
| D | V3@5 vs V2@5, V0-passing faulty LLM candidates | 12 | 0 | 0 | 0.000 | — |
| E3 | V5@T@10 vs V4@T@10, B2 and D1-D4 | 24 | 13 | 2 | 0.458 | 0.00738525 |

## Cost–recall frontier

Registered search space: V0 at N=1, V1, V2 and V3 at N in {1, 5, 10, 25}, V2/V3 with X or XSW at N in {1, 5, 10} (the protocol caps probes at 10), the derived V3+W (OR) at N=10, and V4 and V5 on the targeted arm at N in {5, 10}. Probe-only rows (X, S, W alone) are excluded because the probes run only where the value comparison passes, so they are not stand-alone validators. V6 and the V5->V6 cascade are listed with their API cost but not ranked: their time is provider batch time, not solver compute, and the cascade's coverage is conditional on V5. Extended sensitivity: V0 at N in {5, 10, 25} and V4/V5 on both arms at the other budgets.

Draft: Calls = logged candidate plus reference solves per instance comparison (one each, even on cache hits); seconds = logged times summed, including the reference time reused from the cache. Warm: Calls = physical candidate solves (integer polishing included) plus online probe or V4 solves; the reference cache is prebuilt, so reference lookups cost nothing. Seconds = summed compute time of those solves (solve wall time plus model build). Cold: Warm plus building, once per specification and instance, every reference-cache entry the configuration reads (reference optima for value comparisons, polished optima for X, witnesses for W). Summed compute time is not end-to-end latency; per-configuration elapsed time is not identifiable because configurations share solves inside one parallel run.

Primary frontiers do not treat N3 region-only alerts as an objective: D-005 reports region-only discrepancies in their own column, not as false alarms. The '+r.o.' frontiers add the N3 region-only model alert as one more objective to minimise.

Frontier comparisons stay within one cohort and denominator, require complete coverage (resolved = eligible) and resolved control outcomes, and minimise calls, seconds, API cost, 1 − recall and each control type's strict false-alarm rate. n.r. = not ranked.

### Solver configurations, controlled mutants (106 faulty models × 4 replicates; 41 control models)

| Configuration | Det. / res. / elig. | Recall | Strict FA | N3 r.o. | Logical | Draft calls | Draft s | Physical cand. | Online extra | Ref. lookups (hits) | Cache entries / solves | Warm calls | Warm s | Cold calls | Cold s | Frontier draft · warm · cold · warm+r.o. · cold+r.o. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| V0 R@1 | 17/106/106 | 0.160 | 0/41 | 0 | 424 | 424 | 44.86 | 776 | 0 | 0 (0) | 0 / 0 | 776 | 44.86 | 776 | 44.86 | yes · – · yes · – · yes |
| V1 nominal | 93/106/106 | 0.877 | 0/41 | 0 | 424 | 848 | 111.95 | 784 | 0 | 424 (392) | 32 / 64 | 784 | 46.30 | 848 | 51.33 | yes · – · – · – · – |
| V2 R@1 | 101/106/106 | 0.953 | 0/41 | 0 | 424 | 848 | 143.88 | 776 | 0 | 424 (392) | 32 / 64 | 776 | 44.86 | 840 | 52.58 | yes · yes · yes · yes · yes |
| V2 R@5 | 104/106/106 | 0.981 | 0/41 | 0 | 2,120 | 4,240 | 651.29 | 3,891 | 0 | 2,120 (1,960) | 160 / 320 | 3,891 | 212.61 | 4,211 | 246.05 | – · – · – · – · – |
| V2 R@10 | 104/106/106 | 0.981 | 0/41 | 0 | 4,240 | 8,480 | 1291.52 | 7,792 | 0 | 4,240 (3,920) | 320 / 640 | 7,792 | 426.54 | 8,432 | 492.61 | – · – · – · – · – |
| V2 R@25 | 106/106/106 | 1.000 | 0/41 | 0 | 10,600 | 21,200 | 3194.70 | 19,509 | 0 | 10,600 (9,800) | 800 / 1,600 | 19,509 | 1050.19 | 21,109 | 1212.14 | – · – · – · – · – |
| V3 T@1 | 99/106/106 | 0.934 | 0/41 | 0 | 424 | 848 | 132.03 | 778 | 0 | 424 (392) | 32 / 64 | 778 | 41.89 | 842 | 48.80 | yes · yes · yes · yes · yes |
| V3 T@5 | 104/106/106 | 0.981 | 0/41 | 0 | 2,120 | 4,240 | 585.17 | 3,881 | 0 | 2,120 (1,960) | 160 / 320 | 3,881 | 206.78 | 4,201 | 235.55 | – · – · – · yes · yes |
| V3 T@10 | 105/106/106 | 0.991 | 0/41 | 0 | 4,240 | 8,480 | 1122.61 | 7,775 | 0 | 4,240 (3,920) | 320 / 640 | 7,775 | 411.48 | 8,415 | 465.33 | – · – · – · yes · yes |
| V3 T@25 | 106/106/106 | 1.000 | 0/41 | 0 | 10,600 | 21,200 | 2894.86 | 19,432 | 0 | 10,600 (9,800) | 800 / 1,600 | 19,432 | 1034.65 | 21,032 | 1173.93 | – · – · – · yes · yes |
| V2+X R@1 | 101/106/106 | 0.953 | 0/41 | 0 | 424 | 1,042 | 152.74 | 776 | 194 | 489 (431) | 58 / 116 | 970 | 53.71 | 1,086 | 63.48 | – · – · – · – · – |
| V2+X R@5 | 104/106/106 | 0.981 | 0/41 | 0 | 2,120 | 5,274 | 702.02 | 3,891 | 1,034 | 2,468 (2,166) | 302 / 604 | 4,925 | 263.34 | 5,529 | 307.60 | – · – · – · – · – |
| V2+X R@10 | 104/106/106 | 0.981 | 0/41 | 0 | 4,240 | 10,710 | 1399.34 | 7,792 | 2,230 | 4,990 (4,390) | 600 / 1,200 | 10,022 | 534.35 | 11,222 | 622.25 | – · – · – · – · – |
| V2+XSW R@1 | 106/106/106 | 1.000 | 0/41 | 1 | 424 | 1,984 | 218.55 | 776 | 1,136 | 814 (626) | 188 / 376 | 1,912 | 119.52 | 2,288 | 135.44 | yes · yes · yes · yes · yes |
| V2+XSW R@5 | 106/106/106 | 1.000 | 0/41 | 1 | 2,120 | 10,208 | 1067.44 | 3,891 | 5,968 | 4,208 (3,196) | 1,012 / 2,024 | 9,859 | 628.76 | 11,883 | 708.19 | – · – · – · – · – |
| V2+XSW R@10 | 106/106/106 | 1.000 | 0/41 | 1 | 4,240 | 21,299 | 2176.37 | 7,792 | 12,819 | 8,740 (6,740) | 2,000 / 4,000 | 20,611 | 1311.38 | 24,611 | 1471.83 | – · – · – · – · – |
| V3+X T@1 | 99/106/106 | 0.934 | 0/41 | 0 | 424 | 1,043 | 143.85 | 778 | 195 | 489 (429) | 60 / 120 | 973 | 53.72 | 1,093 | 63.59 | – · – · – · – · – |
| V3+X T@5 | 106/106/106 | 1.000 | 0/41 | 1 | 2,120 | 5,314 | 635.66 | 3,881 | 1,074 | 2,483 (2,184) | 299 / 598 | 4,955 | 257.28 | 5,553 | 298.90 | – · – · – · – · – |
| V3+X T@10 | 106/106/106 | 1.000 | 0/41 | 1 | 4,240 | 10,662 | 1223.09 | 7,775 | 2,182 | 4,978 (4,380) | 598 / 1,196 | 9,957 | 511.96 | 11,153 | 588.13 | – · – · – · – · – |
| V3+XSW T@1 | 104/106/106 | 0.981 | 0/41 | 1 | 424 | 1,953 | 216.48 | 778 | 1,105 | 814 (614) | 200 / 400 | 1,883 | 126.34 | 2,283 | 144.04 | yes · yes · yes · yes · yes |
| V3+XSW T@5 | 106/106/106 | 1.000 | 0/41 | 1 | 2,120 | 10,348 | 981.92 | 3,881 | 6,108 | 4,298 (3,304) | 994 / 1,988 | 9,989 | 603.53 | 11,977 | 684.68 | – · – · – · – · – |
| V3+XSW T@10 | 106/106/106 | 1.000 | 0/41 | 1 | 4,240 | 20,899 | 1925.38 | 7,775 | 12,419 | 8,668 (6,680) | 1,988 / 3,976 | 20,194 | 1214.26 | 24,170 | 1361.76 | – · – · – · – · – |
| V3+W (OR) T@10 | 105/106/106 | 0.991 | 0/41 | 1 | 4,240 | 15,139 | 1531.69 | 7,775 | 6,659 | 7,930 (6,220) | 1,710 / 3,420 | 14,434 | 820.57 | 17,854 | 945.75 | – · – · – · – · – |
| V4 T@5 | 32/106/106 | 0.302 | 0/41 | 0 | 2,120 | 17,968 | 706.80 | 3,881 | 14,087 | 0 (0) | 0 / 0 | 17,968 | 670.37 | 17,968 | 670.37 | – · – · – · – · – |
| V4 T@10 | 33/106/106 | 0.311 | 0/41 | 0 | 4,240 | 35,995 | 1395.16 | 7,775 | 28,220 | 0 (0) | 0 / 0 | 35,995 | 1320.29 | 35,995 | 1320.29 | – · – · – · – · – |
| V5 T@5 | 86/100/106 | 0.860 | 0/41 | 0 | 2,120 | 3,881 | 127.70 | 3,881 | 0 | 0 (0) | 0 / 0 | 3,881 | 120.03 | 3,881 | 120.03 | n.r. · n.r. · n.r. · n.r. · n.r. |
| V5 T@10 | 86/101/106 | 0.851 | 0/41 | 0 | 4,240 | 7,775 | 252.28 | 7,775 | 0 | 0 (0) | 0 / 0 | 7,775 | 236.74 | 7,775 | 236.74 | n.r. · n.r. · n.r. · n.r. · n.r. |

### Critic and cascade (API cost)

| Configuration | Cohort | Det. / res. / elig. | Strict FA | V5 solver calls | V6 requests | API (USD) | Note |
|---|---|---:|---:|---:|---:|---:|---|
| V6 | controlled mutants | 106/106/106 | 0/41 | 0 | 530 | 1.4161922 | Per-model API usage priced at the batch list rates. |
| V5+V6 (OR gate) | controlled mutants | 101/101/106 | 0/41 | 7,775 | 75 | 0.2195357 | Routed API cost estimated from the observed V6 usage of V5 passes; coverage is conditional on V5 resolving the model. |
| V6 | faulty LLM candidates | 12/12/12 | eq. 0/101 | 0 | 60 | 0.3569580 | Per-model API usage priced at the batch list rates. |
| V5+V6 (OR gate) | faulty LLM candidates | 12/12/12 | eq. 0/101 | 930 | 60 | 0.3569580 | Routed API cost estimated from the observed V6 usage of V5 passes; coverage is conditional on V5 resolving the model. |

### Frontier membership

| Convention | Registered search space | Adding the extended rows |
|---|---|---|
| draft | V0 R@1, V1 nominal, V2 R@1, V3 T@1, V2+XSW R@1, V3+XSW T@1 | unchanged |
| warm | V2 R@1, V3 T@1, V2+XSW R@1, V3+XSW T@1 | unchanged |
| cold | V0 R@1, V2 R@1, V3 T@1, V2+XSW R@1, V3+XSW T@1 | unchanged |
| warm+r.o. | V2 R@1, V3 T@1, V3 T@5, V3 T@10, V3 T@25, V2+XSW R@1, V3+XSW T@1 | unchanged |
| cold+r.o. | V0 R@1, V2 R@1, V3 T@1, V3 T@5, V3 T@10, V3 T@25, V2+XSW R@1, V3+XSW T@1 | unchanged |

Extended rows (executed, outside the registered grid; V4 R-arm rows use the archived outcomes, see OR-10):

| Configuration | Det. / res. / elig. | Recall | Strict FA | N3 r.o. | Logical | Draft calls | Draft s | Physical cand. | Online extra | Ref. lookups (hits) | Cache entries / solves | Warm calls | Warm s | Cold calls | Cold s | Frontier draft · warm · cold · warm+r.o. · cold+r.o. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| V0 R@5 | 23/106/106 | 0.217 | 0/41 | 0 | 2,120 | 2,120 | 212.61 | 3,891 | 0 | 0 (0) | 0 / 0 | 3,891 | 212.61 | 3,891 | 212.61 | – · – · – · – · – |
| V0 R@10 | 24/106/106 | 0.226 | 0/41 | 0 | 4,240 | 4,240 | 426.54 | 7,792 | 0 | 0 (0) | 0 / 0 | 7,792 | 426.54 | 7,792 | 426.54 | – · – · – · – · – |
| V0 R@25 | 28/106/106 | 0.264 | 0/41 | 0 | 10,600 | 10,600 | 1050.19 | 19,509 | 0 | 0 (0) | 0 / 0 | 19,509 | 1050.19 | 19,509 | 1050.19 | – · – · – · – · – |
| V4 R@1 | 26/106/106 | 0.245 | 0/41 | 0 | 424 | 3,555 | 266.16 | 776 | 2,779 | 0 (0) | 0 / 0 | 3,555 | 170.38 | 3,555 | 170.38 | – · – · – · – · – |
| V4 R@5 | 33/106/106 | 0.311 | 0/41 | 0 | 2,120 | 17,872 | 866.16 | 3,891 | 13,981 | 0 (0) | 0 / 0 | 17,872 | 739.96 | 17,872 | 739.96 | – · – · – · – · – |
| V4 R@10 | 33/106/106 | 0.311 | 0/41 | 0 | 4,240 | 35,773 | 1598.64 | 7,792 | 27,981 | 0 (0) | 0 / 0 | 35,773 | 1435.01 | 35,773 | 1435.01 | – · – · – · – · – |
| V4 R@25 | 34/106/106 | 0.321 | 0/41 | 0 | 10,600 | 89,644 | 3772.96 | 19,509 | 70,135 | 0 (0) | 0 / 0 | 89,644 | 3495.42 | 89,644 | 3495.42 | – · – · – · – · – |
| V4 T@1 | 28/106/106 | 0.264 | 0/41 | 0 | 424 | 3,622 | 144.01 | 778 | 2,844 | 0 (0) | 0 / 0 | 3,622 | 136.82 | 3,622 | 136.82 | – · – · – · – · – |
| V4 T@25 | 34/106/106 | 0.321 | 0/41 | 0 | 10,600 | 90,055 | 3514.12 | 19,432 | 70,623 | 0 (0) | 0 / 0 | 90,055 | 3324.95 | 90,055 | 3324.95 | – · – · – · – · – |
| V5 R@1 | 76/94/106 | 0.809 | 0/41 | 0 | 424 | 776 | 141.56 | 776 | 0 | 0 (0) | 0 / 0 | 776 | 51.43 | 776 | 51.43 | n.r. · n.r. · n.r. · n.r. · n.r. |
| V5 R@5 | 82/98/106 | 0.837 | 0/41 | 0 | 2,120 | 3,891 | 248.66 | 3,891 | 0 | 0 (0) | 0 / 0 | 3,891 | 152.06 | 3,891 | 152.06 | n.r. · n.r. · n.r. · n.r. · n.r. |
| V5 R@10 | 84/102/106 | 0.824 | 0/41 | 0 | 4,240 | 7,792 | 384.22 | 7,792 | 0 | 0 (0) | 0 / 0 | 7,792 | 279.40 | 7,792 | 279.40 | n.r. · n.r. · n.r. · n.r. · n.r. |
| V5 R@25 | 86/103/106 | 0.835 | 0/41 | 0 | 10,600 | 19,509 | 782.60 | 19,509 | 0 | 0 (0) | 0 / 0 | 19,509 | 652.92 | 19,509 | 652.92 | n.r. · n.r. · n.r. · n.r. · n.r. |
| V5 T@1 | 76/94/106 | 0.809 | 0/41 | 0 | 424 | 778 | 26.18 | 778 | 0 | 0 (0) | 0 / 0 | 778 | 24.74 | 778 | 24.74 | n.r. · n.r. · n.r. · n.r. · n.r. |
| V5 T@25 | 86/103/106 | 0.835 | 0/41 | 0 | 10,600 | 19,432 | 638.08 | 19,432 | 0 | 0 (0) | 0 / 0 | 19,432 | 597.97 | 19,432 | 597.97 | n.r. · n.r. · n.r. · n.r. · n.r. |

H2c increment on the mutant cohort (V3+XSW T@10 − V3 T@10): 12,419 calls and 802.78 s under the draft convention; physically 12,419 online probe solves and 802.78 s of probe compute, plus 3,336 probe-reference cache solves under a cold cache. 106 faulty mutants x 4 replicates (424 suites); the draft's H2c totals cover 588 suites including the reference and control models.

The full V6 batch took 313.173 s at the provider. The API supplies elapsed time for the batch as a whole; it is not solver compute.

## Cascade savings (V5@T@10 → V6)

Retrospective projection from observed per-model V6 usage at batch list rates, assuming unchanged cache pricing. V5 is V5@T@10.

| Comparison | Coverage | V6 alone (USD) | Cascade (USD) | Saving |
|---|---:|---:|---:|---:|
| Published (cross-denominator) | 101 vs 106 | 1.4161922 | 0.2195357 | 84.498% |
| Matched, 101 models V5 resolves | 101/106 | 1.3467347 | 0.2195357 | 83.699% |
| Matched, all 106 (V5-unresolved routed to V6) | 106/106 | 1.4161922 | 0.2889932 | 79.594% |
| 106 mutants + 41 routed controls | 147 models | 2.0116787 | 0.8844797 | 56.033% |
| Held-out, all 113 V0 passes | 113 routed | 2.2039595 | 2.2039595 | 0.000% |

On the mutants V5 flags 86, passes 15 and leaves 5 unresolved, with 7,775 V5 solver calls. On the held-out cohort V5 flags 0 of the 12 faults and 0 of the 101 provisional negatives, so every V0 pass is routed to V6: the cascade adds 9,010 V5 calls (930 on the faults, 8,080 on the negatives) and saves no API cost. The 12-fault slice alone costs 0.356958 USD plus 930 V5 calls.

## V5 yield per scheduled pair (faulty mutants)

Scheduled yield = alerts / scheduled pairs; auditable yield = alerts / (alerts + passes). A skip leaves no optimal decision to audit. Models: flag in any replicate = detected; no flag and a skipped or unresolved suite = unavailable to paired comparisons.

| Arm@N | Scheduled | Flag | Pass | Skip | Unres. | Scheduled yield | Auditable yield | Models flag / pass / unavailable |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| R@1 | 424 | 256 | 124 | 44 | 0 | 60.38% | 67.37% | 76 / 18 / 12 |
| R@5 | 424 | 307 | 92 | 25 | 0 | 72.41% | 76.94% | 82 / 16 / 8 |
| R@10 | 424 | 324 | 83 | 17 | 0 | 76.42% | 79.61% | 84 / 18 / 4 |
| R@25 | 424 | 335 | 75 | 14 | 0 | 79.01% | 81.71% | 86 / 17 / 3 |
| T@1 | 424 | 269 | 113 | 42 | 0 | 63.44% | 70.42% | 76 / 18 / 12 |
| T@5 | 424 | 327 | 75 | 22 | 0 | 77.12% | 81.34% | 86 / 14 / 6 |
| T@10 | 424 | 334 | 75 | 15 | 0 | 78.77% | 81.66% | 86 / 15 / 5 |
| T@25 | 424 | 340 | 75 | 9 | 0 | 80.19% | 81.93% | 86 / 17 / 3 |

Skips at T@25 by class: C1 4, C3 3, D2 2. Per-class auditable yield at T@25: A1 32/32, A2 0/16, A3 28/28, B1 38/40, B2 32/32, B3 0/12, C1 28/28, C2 26/28, C3 40/41, D1 4/8, D2 0/26, D3 20/20, D4 4/16, E1 32/32, E2 24/24, E3 32/32.

SQ3 classes (B2, D1, D2, D3, D4) at T@5: 60/104 scheduled (57.7%), 60/100 auditable (60.0%), 4 skips.

Held-out V5 (pairs): oracle_faulty:R@1 0 flags, 42/48 auditable; oracle_faulty:T@1 0 flags, 46/48 auditable; every other held-out V5 cell is fully auditable with zero alerts.

## Natural LLM cohort

Of 128 generated candidates, 113 were solved to optimality on the nominal instance. 14 failed during loading or execution (CONTRACT_FAIL): 9 runtime failures, 3 prohibited imports and 2 missing imported names. The solver proved 1 further candidate infeasible. Among the V0 passes the oracle found 12 faulty and 101 provisionally equivalent candidates; it left 0 unresolved.

Unconditional denominators: every pair-level row uses all 404 negative pairs (101 provisional negatives × 4 replicates); strict and region-only alerts are separate columns on that denominator. The last column is the draft's conditional denominator (404 minus region-only pairs), kept for traceability.

| Validator | Faulty pairs | Faulty models | Strict pairs | Region-only pairs | Strict models | Region-only models | Draft conditional n |
|---|---:|---:|---:|---:|---:|---:|---:|
| V1 | 8/48 | 2/12 | 0/404 | 0/404 | 0/101 | 0/101 | 404 |
| V2@10:R | 21/48 | 7/12 | 0/404 | 0/404 | 0/101 | 0/101 | 404 |
| V3@10:T | 27/48 | 7/12 | 0/404 | 0/404 | 0/101 | 0/101 | 404 |
| V2+XSW@1:R | 38/48 | 12/12 | 0/404 | 147/404 | 0/101 | 37/101 | 257 |
| V3+XSW@1:T | 48/48 | 12/12 | 0/404 | 145/404 | 0/101 | 37/101 | 259 |
| W@T@10:T | 48/48 | 12/12 | 0/404 | 148/404 | 0/101 | 37/101 | 256 |
| V4@25:T | 0/48 | 0/12 | 0/404 | 0/404 | 0/101 | 0/101 | 404 |
| V5@25:T | 0/48 | 0/12 | 0/404 | 0/404 | 0/101 | 0/101 | 404 |
| V6 (models) | — | 12/12 | — | — | 0/101 | — | — |

Review workload of W@T@10 at model level: 49 models to review (12 oracle-faulty, 37 provisional negatives); observed precision 12/49 = 24.5% [14.6, 38.1]; workload among provisional negatives 37/101 = 36.6% [27.9, 46.4].

### V6 pooled LLM results

| Label | k/n | Wilson 95% | Vote split disagreement |
|---|---:|---:|---:|
| oracle_faulty | 12/12 | [0.758, 1.000] | 0/12 |
| oracle_equivalent | 0/101 | [0.000, 0.037] | 1/101 |

## Probe alerts on baseline-passing instances (instance level)

Of 8,480 comparisons eligible by position, 6,992 failed the value comparison and received no probes. Of the 1,488 passes, 66 (4.4%) returned a candidate optimum that failed injection into the reference (direct X_c2r witness); 1,016 (68.3%) raised another probe alert without that direct witness; 406 (27.3%) raised none; 0 probes were unresolved. Alerts by probe: X 80 (c2r 66, r2c 50, both 36), S 857, W 416. 188 passes have only a W infeasibility alert and 28 only W alerts with a cost sub-check; neither proves a violation of the specification. Model-level scoring by oracle label is separate from this instance-level count.

## Model-level detection per class with Wilson 95% intervals

Working assumption: models are treated as independent within a class; models of one specification share its template and reference, so the intervals describe this benchmark only.

| Class | m | V1 | V2@5 | V3@5 | V2+XSW@5 | V3+XSW@5 | V4@T@25 | V5@T@25 | V6 |
|---|---:|---|---|---|---|---|---|---|---|
| A1 | 8 | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 0/8 [0.0, 32.4] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] |
| A2 | 4 | 0/4 [0.0, 49.0] | 4/4 [51.0, 100.0] | 4/4 [51.0, 100.0] | 4/4 [51.0, 100.0] | 4/4 [51.0, 100.0] | 0/4 [0.0, 49.0] | 0/4 [0.0, 49.0] | 4/4 [51.0, 100.0] |
| A3 | 7 | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 3/7 [15.8, 75.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] |
| B1 | 10 | 8/10 [49.0, 94.3] | 9/10 [59.6, 98.2] | 9/10 [59.6, 98.2] | 10/10 [72.2, 100.0] | 10/10 [72.2, 100.0] | 0/10 [0.0, 27.8] | 10/10 [72.2, 100.0] | 10/10 [72.2, 100.0] |
| B2 | 8 | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 0/8 [0.0, 32.4] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] |
| B3 | 3 | 2/3 [20.8, 93.9] | 3/3 [43.9, 100.0] | 3/3 [43.9, 100.0] | 3/3 [43.9, 100.0] | 3/3 [43.9, 100.0] | 1/3 [6.1, 79.2] | 0/3 [0.0, 56.1] | 3/3 [43.9, 100.0] |
| C1 | 8 | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 5/8 [30.6, 86.3] | 7/7 [64.6, 100.0] (1 unav.) | 8/8 [67.6, 100.0] |
| C2 | 7 | 4/7 [25.0, 84.2] | 6/7 [48.7, 97.4] | 6/7 [48.7, 97.4] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] |
| C3 | 11 | 9/11 [52.3, 94.9] | 11/11 [74.1, 100.0] | 11/11 [74.1, 100.0] | 11/11 [74.1, 100.0] | 11/11 [74.1, 100.0] | 2/11 [5.1, 47.7] | 10/10 [72.2, 100.0] (1 unav.) | 11/11 [74.1, 100.0] |
| D1 | 2 | 2/2 [34.2, 100.0] | 2/2 [34.2, 100.0] | 2/2 [34.2, 100.0] | 2/2 [34.2, 100.0] | 2/2 [34.2, 100.0] | 2/2 [34.2, 100.0] | 1/2 [9.5, 90.5] | 2/2 [34.2, 100.0] |
| D2 | 7 | 6/7 [48.7, 97.4] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 7/7 [64.6, 100.0] | 0/7 [0.0, 35.4] | 0/6 [0.0, 39.0] (1 unav.) | 7/7 [64.6, 100.0] |
| D3 | 5 | 5/5 [56.6, 100.0] | 5/5 [56.6, 100.0] | 5/5 [56.6, 100.0] | 5/5 [56.6, 100.0] | 5/5 [56.6, 100.0] | 1/5 [3.6, 62.4] | 5/5 [56.6, 100.0] | 5/5 [56.6, 100.0] |
| D4 | 4 | 4/4 [51.0, 100.0] | 4/4 [51.0, 100.0] | 4/4 [51.0, 100.0] | 4/4 [51.0, 100.0] | 4/4 [51.0, 100.0] | 2/4 [15.0, 85.0] | 1/4 [4.6, 69.9] | 4/4 [51.0, 100.0] |
| E1 | 8 | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 0/8 [0.0, 32.4] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] |
| E2 | 6 | 6/6 [61.0, 100.0] | 6/6 [61.0, 100.0] | 6/6 [61.0, 100.0] | 6/6 [61.0, 100.0] | 6/6 [61.0, 100.0] | 3/6 [18.8, 81.2] | 6/6 [61.0, 100.0] | 6/6 [61.0, 100.0] |
| E3 | 8 | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] | 8/8 [67.6, 100.0] |
| all | 106 | 93/106 [80.1, 92.7] | 104/106 [93.4, 99.5] | 104/106 [93.4, 99.5] | 106/106 [96.5, 100.0] | 106/106 [96.5, 100.0] | 34/106 [24.0, 41.5] | 86/103 [75.1, 89.4] (3 unav.) | 106/106 [96.5, 100.0] |

## H2c incremental probe results

At N=10, X/S/W added 1 detected mutant model and 7 detected candidate-replicate suites. Across the paired suites (mutants, references and controls), the probes added 39,789 solver calls and 2785.95 recorded seconds under the draft convention. The JSON lists each control's strict and region-only counts.

## OR-10 adjudication of three V4 subchecks (post-freeze, reported separately)

Archived outcomes stay the reported values under protocol-v1; adjudicated values are shown alongside where they differ. Source: results/or10_diagnosis/report.json (6,969 archived V4 flags re-checked with presolve off; complete scan: True). Certified solver artefacts: F2-b/C1_cap on F2-b/eval/P6/008 (MR2_cost_scale); F1-c/C3_assign on F1-c/eval/R/073 (MR2_cost_scale); F2-base/A2 on F2-base/eval/R/051 (MR3_cap_monotone).

V4 flags per relation, archived → adjudicated: MR1_relabel 950 → 950; MR2_cost_scale 34 → 32; MR3_cap_monotone 1,869 → 1,868; MR4_cost_monotone 601 → 601; MR5_lp_bound 645 → 645; MR6_zero_demand 419 → 419; MR7_dominated_option 2,451 → 2,451. Changed counts (arms R; control outcomes changed: 0): pairs R@10 120 → 119; pairs R@25 129 → 128; pairs R@5 113 → 112; models R@10 33 → 32; models R@25 34 → 33; models R@5 33 → 32; class A2 R@10 1/16 → 0/16; class A2 R@25 1/16 → 0/16; class A2 R@5 1/16 → 0/16.

## V6 status

available
