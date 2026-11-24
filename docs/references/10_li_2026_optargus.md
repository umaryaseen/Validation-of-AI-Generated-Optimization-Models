# Zhong Li et al. (2026) | OptArgus

Zhong Li et al. *OptArgus: A Multi-Agent System to Detect Hallucinations in LLM-based Optimization Modeling*. [arXiv preprint 2605.11738v1, 12 May 2026](https://arxiv.org/abs/2605.11738v1).

## Research question and method

Can specialist LLM auditors detect and localize semantic errors across the problem description, symbolic formulation and solver code? OptArgus distinguishes text-to-formulation fidelity from formulation-to-code fidelity. Its taxonomy defines 83 error types across objectives, variables, constraints and implementation. A conductor routes cases to specialists. The system merges duplicate findings, ranks evidence and abstains when no finding survives (§§3–4, Appendix D).

## Evidence

The study uses 484 expert-validated clean references from five benchmark families, 1,266 controlled single-error artifacts and 6,292 naturally generated artifacts from 13 generators. With the same DeepSeek-V3.2 backbone as the single-agent detector, OptArgus increased the empty-report rate on clean cases from 48.3% to 85.3%, improved top-1 specific error-type accuracy on injected cases from 33.9% to 40.3%, and raised artifact-level F1 on natural cases from 0.521 to 0.617. In the natural set, up to 31.1% of a generator's value-matching artifacts still contained an annotated error (§§5–6, Tables 1–2 and 4).

## Limits

The injected evaluation covers 58 of the 83 error types supported by the taxonomy. The natural data have artifact and broad category labels, with interacting errors and uneven class support. The study measures detection and localization. Automatic repair was outside the evaluation, and the v1 manuscript states that benchmark artifacts and code were unreleased (§5, Appendix E).

## Thesis use

Use the taxonomy to refine MILP mutation operators and distinguish modeling errors from implementation errors. Evaluate clean controls, injected faults and naturally erroneous outputs separately. The matched single-agent critique gives a practical baseline for comparing LLM review with solver-grounded checks.
