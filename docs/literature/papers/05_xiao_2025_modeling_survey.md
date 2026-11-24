# Xiao et al. (2025) | Survey of LLMs for optimization modeling

Ziyang Xiao et al. *A Survey of Optimization Modeling Meets LLMs: Progress and Future Directions*. [IJCAI 2025 Survey Track, pp. 10742–10750](https://doi.org/10.24963/ijcai.2025/1192). The project PDF is [arXiv:2508.10047v1](https://arxiv.org/abs/2508.10047v1).

## Research question and method

How do LLM-based optimization modeling methods generate, benchmark and evaluate formulations? The survey distinguishes concrete modeling with fixed input data from abstract modeling that separates reusable structure from instance data. It also distinguishes objective-wise evaluation (reference-optimum agreement) from model-wise evaluation (canonical or graph-based comparison with a reference model) (§§2–3).

## Evidence

Eleven experts audited seven benchmark datasets or splits, with at least three experts cross-validating each identified error case. Reported lower bounds on benchmark-data error rates include 26.4% for NL4Opt (289 cases), 54.0% for IndustryOR (100) and 23.7% for MAMO ComplexLP (211). Issues included inconsistent descriptions, poorly defined parameters and incorrect references. With cleaned benchmarks and `gpt-4o-2024-08-06` for training-free methods, standard prompting scored 57.7% on ComplexLP versus 42.3% for chain-of-thought (§§3.3–3.4, Tables 1–2).

## Limits

Audit rates apply to the benchmark versions reviewed. The survey's NLP4LP snapshot has 269 cases; the 2023 OptiMUS preprint used 52. The leaderboard covers a subset of methods under a common setup. Objective agreement can miss feasible-region differences, and structural differences need interpretation when formulations are equivalent.

## Thesis use

Use the evaluation taxonomy in related work. Independently verify reference models, document excluded or ambiguous cases, and report model-level error detection alongside solver and objective outcomes.
