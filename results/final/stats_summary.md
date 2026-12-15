# Pre-registered statistical and cost–recall summary

D-005 protocol-v1. Exact paired McNemar tests use model-level outcomes aggregated as any detection across registered replicates. Models sharing a specification are dependent, so results are benchmark-specific.

## Confirmatory paired tests

| Comparison | Resolved / eligible | b | c | Effect (A−B) | Exact p | Holm p |
|---|---:|---:|---:|---:|---:|---:|
| V3@10 vs V2@10, V1-pass faulty mutants | 13/13 | 1 | 0 | 0.077 | 1 | 1 |
| V5@T@5 vs V4@T@5, B2 and D1-D4 | 24/26 | 13 | 2 | 0.458 | 0.00738525 | 0.029541 |
| V6 vs V5@T@10 detection | 101/106 | 15 | 0 | 0.149 | 6.10352e-05 | 0.000305176 |
| V6 vs V5@T@10 false alarms, pooled N1-N5 controls | 33/33 | 0 | 0 | 0.000 | 1 | 1 |
| V3+XSW@10 vs V3@10, V1-pass faulty mutants | 13/13 | 1 | 0 | 0.077 | 1 | 1 |

## Cost–latency–recall–false-alarm Pareto table

Each solver row sums calls and recorded wall time over the faulty models and their four replicates. USD covers LLM API usage. Frontier comparisons require complete, comparable measures, and use each control type's strict false-alarm rate as its own dimension.

| Validator | Cohort | Budget | Detected / resolved | Recall | Strict false alarms | Region-only N3 | Solver calls | Wall time (s) | API cost (USD) | Frontier |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|
| V0 | controlled mutants | 1 | 17/106 | 0.160 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 424 | 44.86 | 0.000000 | Yes |
| V1 | controlled mutants | 1 | 93/106 | 0.877 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 848 | 111.95 | 0.000000 | Yes |
| V2 | controlled mutants | 1 | 101/106 | 0.953 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 848 | 143.88 | 0.000000 | Yes |
| V2 | controlled mutants | 5 | 104/106 | 0.981 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 4,240 | 651.29 | 0.000000 | Dominated |
| V2 | controlled mutants | 10 | 104/106 | 0.981 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 8,480 | 1291.52 | 0.000000 | Dominated |
| V2 | controlled mutants | 25 | 106/106 | 1.000 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 21,200 | 3194.70 | 0.000000 | Dominated |
| V3 | controlled mutants | 1 | 99/106 | 0.934 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 848 | 132.03 | 0.000000 | Yes |
| V3 | controlled mutants | 5 | 104/106 | 0.981 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 4,240 | 585.17 | 0.000000 | Yes |
| V3 | controlled mutants | 10 | 105/106 | 0.991 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 8,480 | 1122.61 | 0.000000 | Yes |
| V3 | controlled mutants | 25 | 106/106 | 1.000 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 21,200 | 2894.86 | 0.000000 | Dominated |
| V2+X | controlled mutants | 10 | 104/106 | 0.981 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 10,710 | 1399.34 | 0.000000 | Dominated |
| V2+XSW | controlled mutants | 10 | 106/106 | 1.000 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 1 | 21,299 | 2176.37 | 0.000000 | Dominated |
| V3+X | controlled mutants | 10 | 106/106 | 1.000 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 1 | 10,662 | 1223.09 | 0.000000 | Yes |
| V3+XSW | controlled mutants | 10 | 106/106 | 1.000 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 1 | 20,899 | 1925.38 | 0.000000 | Dominated |
| V3 + W (OR) | controlled mutants | 10 | 105/106 | 0.991 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 1 | 15,139 | 1531.69 | 0.000000 | Dominated |
| V4 | controlled mutants | 5 | 32/106 | 0.302 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 17,968 | 706.80 | 0.000000 | Dominated |
| V4 | controlled mutants | 10 | 33/106 | 0.311 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 35,995 | 1395.16 | 0.000000 | Dominated |
| V5 | controlled mutants | 5 | 86/100 | 0.860 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 3,881 | 127.70 | 0.000000 | — |
| V5 | controlled mutants | 10 | 86/101 | 0.851 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | 0 | 7,775 | 252.28 | 0.000000 | — |
| V6 | controlled mutants | — | 106/106 | 1.000 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | — | 0 | — | 1.416192 | — |
| V5 + V6 (OR gate) | controlled mutants | — | 101/101 | 1.000 | REF 0/8 · N1 0/8 · N2 0/8 · N3 0/1 · N4 0/8 · N5 0/8 | — | 7,775 | — | 0.219536 | — |
| V6 | faulty LLM candidates | — | 12/12 | 1.000 | Oracle-equivalent 0/101 | — | 0 | — | 0.356958 | — |
| V5 + V6 (OR gate) | faulty LLM candidates | — | 12/12 | 1.000 | Oracle-equivalent 0/101 | — | 930 | — | 0.356958 | — |

The full V6 batch took 313.173 s at the provider. The API supplies elapsed time for the batch as a whole.

## Additional comparisons outside the Holm family

| Comparison | n | b | c | Effect (A−B) | Exact p |
|---|---:|---:|---:|---:|---:|
| V2@5 vs V1 | 106 | 11 | 0 | 0.104 | 0.000976562 |
| V3@5 vs V2@5 | 106 | 0 | 0 | 0.000 | 1 |
| V3@5 vs V2@5, V0-passing faulty LLM candidates | 12 | 0 | 0 | 0.000 | — |
| V5@T@10 vs V4@T@10, B2 and D1-D4 | 24 | 13 | 2 | 0.458 | 0.00738525 |

## Natural LLM cohort

Among the V0 passes, the oracle found 12 faulty candidates and 101 provisionally equivalent candidates. V0 failed for 15 candidates. The oracle left 0 unresolved. The JSON reports model-level rates and Wilson 95% intervals.

## V6 pooled LLM results

| Label | k/n | Wilson 95% | Vote split disagreement |
|---|---:|---:|---:|
| oracle_faulty | 12/12 | [0.758, 1.000] | 0/12 |
| oracle_equivalent | 0/101 | [0.000, 0.037] | 1/101 |

## H2c incremental probe results

At N=10, X/S/W added 1 detected mutant model and 7 detected candidate-replicate suites. Across the paired suites, the probes added 39,789 solver calls and 2785.95 recorded wall seconds. The JSON lists each control's strict and region-only counts.

## V6 status

available
