# Li & Hai (2026) | Falsification-based verification

Haifeng Li and Mo Hai. *Falsification-Based Verification of LLM-Generated Optimization Models: Sound Test Batteries and Their Detection Limits*. [arXiv preprint 2607.16646v2, 22 August 2026](https://arxiv.org/abs/2607.16646v2).

## Research question and method

Can necessary behavior implied by a problem description expose silent errors in a generated LP or MILP without knowing the correct objective value? The system binds typed numeric slots (capacity, requirement, cost, rate, ratio) to a structured, parametric model. It perturbs slots and checks solver statuses and values against properties such as monotonicity, exchange symmetry and LP-relaxation curvature. A crush test can expose a missing required row by moving its bound to a value independently certified to make the intended model infeasible. A separate set of mathematical coherence checks targets solver-interface errors (§§3–4, Table 1).

## Evidence

The authors used HiGHS, 326 finite-optimum NL4Opt seeds, 6,947 single-error mutants across 11 operators, synthetic families, and generated candidates on NL4Opt, MAMO EasyLP/ComplexLP and IndustryOR (Qwen2.5-7B-Instruct and DeepSeek-V4-flash). The battery raised zero flags on the 326 faithful seeds versus 54.9% for the reimplemented threshold detector. In annotated mode, detection was 70.0% on the certified subset of conditional-class mutants and 40.4% among the 1,321 mutants whose nominal optimum matched the reference. On the same mutant set, pooled detection went from 44.5% with declared structure to 29.2% with deployment information (§7, Table 2, Figure 3).

## Limits

A flag falsifies a stated property under its certified assumptions. Deployment guarantees depend on the accuracy of extracted roles and bindings. Tested omissions had 42.9% detection in annotated mode and 0% in deployment mode, where the removed row was absent from the candidate-side evidence. Uniform positive objective scaling and rows redundant across all probed instances are invisible to the studied battery. A pass leaves semantic correctness unresolved (§§5–7).

## Thesis use

Use certified monotonicity and crush probes as a solver-grounded baseline. Record the role assertion, precondition, transformed instance and solver outcome. Report detection by operator and by availability of independently verified structure, with ineligible probes tracked as inconclusive.
