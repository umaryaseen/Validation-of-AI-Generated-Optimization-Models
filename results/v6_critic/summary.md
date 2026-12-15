# V6 critic — full

`protocol-v1` • `claude-sonnet-5-5` • 260 models • 1300 planned votes

## Mutant detection

| Group | Flags / resolved | Cohort size | Unresolved | Wilson 95% CI |
|---|---|---|---|---|
| A1 | 8/8 | 8 | 0 | 67.6%–100.0% |
| A2 | 4/4 | 4 | 0 | 51.0%–100.0% |
| A3 | 7/7 | 7 | 0 | 64.6%–100.0% |
| B1 | 10/10 | 10 | 0 | 72.2%–100.0% |
| B2 | 8/8 | 8 | 0 | 67.6%–100.0% |
| B3 | 3/3 | 3 | 0 | 43.9%–100.0% |
| C1 | 8/8 | 8 | 0 | 67.6%–100.0% |
| C2 | 7/7 | 7 | 0 | 64.6%–100.0% |
| C3 | 11/11 | 11 | 0 | 74.1%–100.0% |
| D1 | 2/2 | 2 | 0 | 34.2%–100.0% |
| D2 | 7/7 | 7 | 0 | 64.6%–100.0% |
| D3 | 5/5 | 5 | 0 | 56.6%–100.0% |
| D4 | 4/4 | 4 | 0 | 51.0%–100.0% |
| E1 | 8/8 | 8 | 0 | 67.6%–100.0% |
| E2 | 6/6 | 6 | 0 | 61.0%–100.0% |
| E3 | 8/8 | 8 | 0 | 67.6%–100.0% |

Top-1 class localization matched **84/106** detected mutants. 0 had tied class votes.

## Control false alarms

| Group | Flags / resolved | Cohort size | Unresolved | Wilson 95% CI |
|---|---|---|---|---|
| REF | 0/8 | 8 | 0 | 0.0%–32.4% |
| N1 | 0/8 | 8 | 0 | 0.0%–32.4% |
| N2 | 0/8 | 8 | 0 | 0.0%–32.4% |
| N3 | 0/1 | 1 | 0 | 0.0%–79.3% |
| N4 | 0/8 | 8 | 0 | 0.0%–32.4% |
| N5 | 0/8 | 8 | 0 | 0.0%–32.4% |

## Held-out LLM candidates

| Group | Flags / resolved | Cohort size | Unresolved | Wilson 95% CI |
|---|---|---|---|---|
| Fault detection | 12/12 | 12 | 0 | 75.8%–100.0% |
| Equivalent false alarms | 0/101 | 101 | 0 | 0.0%–3.7% |

## Votes

1 split 3–2, 0 split 4–1, 259 unanimous and 0 had fewer than five valid votes. Disagreement occurred on 1/260 models with five valid votes. Vote slots included valid 1300.

## Usage, cost and latency

Anthropic returned 1,938,845 uncached input tokens, 986 cache-write tokens, 1,280,814 cache-read tokens and 442,304 output tokens. 1299/1300 responses with usage recorded a cache hit.

Observed token usage at configured list prices totaled **$4.21563820**. Provider batch elapsed time was **313.173 s**. The API reports latency at batch level.
