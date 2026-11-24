# AhmadiTeshnizi et al. (2023) | OptiMUS preprint

Ali AhmadiTeshnizi, Wenzhi Gao and Madeleine Udell. *OptiMUS: Optimization Modeling Using MIP Solvers and Large Language Models*. [Project PDF version, arXiv:2310.06116v2](https://arxiv.org/abs/2310.06116v2). A later paper has its own title and evaluation. [OptiMUS at ICML 2024](https://proceedings.mlr.press/v235/ahmaditeshnizi24a.html).

## Research question and method

Can an LLM formulate, implement and solve LPs and MILPs from structured natural language? OptiMUS separates the Structured Natural Language Optimization Problem (SNOP) description from instance data in JSON. It creates a formulation and Python solver code (Gurobi or CVXPY), then uses runtime errors and unit-test failures for repair. Tests inspect the returned output's format, constraint satisfaction and consistency. Tests can be generated, expert-edited or human-authored. The full pipeline also retries with rephrased problems (§3).

## Evidence

The preprint evaluates GPT-3.5 and GPT-4 on 52 NLP4LP problems (41 LP, 11 MILP). It distinguishes execution rate from success rate, which requires a feasible and optimal solution. The authors report a 91% relative solve-rate improvement over direct prompting for the full approach. Generated tests improved GPT-4 success after debugging but reduced GPT-3.5 performance because some tests were misleading (§§1, 4–5, Figure 6).

## Limits

The input is already structured and the benchmark includes known optima and supervised tests. Tests observe returned solutions. A missing bound can escape detection if another condition keeps that solution within the intended limit.

## Thesis use

Use the preprint as prior work for solver and test feedback during generation. Measure execution, returned-solution validity and detection of formulation faults as distinct outcomes. Cross-check generated tests against independently verified requirements.
