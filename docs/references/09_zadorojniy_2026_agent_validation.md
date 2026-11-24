# Zadorojniy et al. (2026 revision) | Agent-based model validation

Alexander Zadorojniy, Segev Wasserkrug and Eitan Farchi. *An Agent-Based Framework for the Automatic Validation of Mathematical Optimization Models*. arXiv preprint, first posted November 2025. The project PDF is the [5 April 2026 revision, 2511.16383v2](https://arxiv.org/abs/2511.16383v2).

## Research question and method

Can LLMs generate tests that validate an optimization model against business requirements, and can mutations measure test-suite quality? Four agents derive a business interface from the text, generate scenario tests from that interface and specification, build an auxiliary optimization model, and mutate that model. The test generator receives the specification and interface. The auxiliary modeler sees the tests, and the pipeline reruns until the auxiliary model passes or reaches a budget. For an external model, an adjuster adapts the tests to its API. Mutation coverage is the fraction of injected mutants that fail at least one test (§§2–4).

## Evidence

- The authors sampled 100 NLP4LP problems and excluded three ambiguous descriptions. Using Pyomo and CPLEX, the single-mutation kill ratio was 76% (142/188) with all o1-preview agents and 69% (131/189) with GPT-4o as auxiliary modeler and o1-preview elsewhere (§5, Figure 6a).
- In a targeted transfer check on nine models from the alternate agent pipeline, the tests flagged both defective models (reversed inequality and relaxed integer domain) and two of the seven judged correct. The nine were selected for disagreement with benchmark reference solutions (§5.1, Table 1).

## Limits

The LP-focused theoretical bounds rely on assumptions about whether tests observe changes caused by mutations of binding constraints. The argument for nondecreasing kill probability assumes additional edits cannot mask a prior failure. Empirical coverage depends on the sampled operators and test suite. An auxiliary model passing tests it was given during generation is limited evidence of correctness, and the nine-model transfer study is a small, selected sample (§§2.2, 5–5.1).

## Thesis use

This is direct prior work on mutation-tested optimization validation. A follow-up can compare pre-specified solver-grounded checks, LLM-generated tests and their combination on independently verified MILPs. Keep fixed mutation operators and clean controls, then report detection by operator and test transfer to held-out formulations.
