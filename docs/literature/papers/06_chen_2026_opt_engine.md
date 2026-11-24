# Chen et al. (2026) | OPT-Engine

Yitian Chen, Cheng Cheng, Yinan Sun, Zi Ling and Dongdong Ge. *OPT-Engine: Benchmarking the Limits of LLMs in Optimization Modeling via Complexity Scaling*. [ICML 2026, PMLR 306, pp. 13807–13834](https://proceedings.mlr.press/v306/chen26o.html). Results below use the project PDF, [arXiv:2601.19924v2](https://arxiv.org/abs/2601.19924v2).

## Research question and method

How does LLM optimization performance change as numerical and formulation complexity increase? OPT-Engine procedurally generates instances across ten LP and MIP classes. Solver templates provide reference optima, and an LLM judge and rules check rephrased descriptions. The authors compare pure-text reasoning, text with general computational tools, and solver-integrated reasoning. The primary metric, avg@10, averages objective-value accuracy within a relative tolerance over ten distinct instances per class and difficulty level (§§3–4).

## Evidence

Solver-integrated reasoning scaled better for DeepSeek-V3.2 and GPT-5.1. On hard traveling-salesman instances with DeepSeek-V3.2, objective accuracy was 2% with pure text, 44% with computational tools and 80% with a solver (Table 2). In controlled experiments, rewording and a constant objective shift had comparatively little effect. Adding a few side constraints without new variables reduced accuracy, including for solver-integrated reasoning. Failure traces included omitted constraints (§5, Figures 6–8).

## Limits

The objective perturbation only adds a constant, preserving the optimizer. It provides limited evidence about missing weights or objective terms. Reference-objective accuracy can miss incorrect constraints that leave the nominal optimum unchanged.

## Thesis use

Generate controlled, solver-verified instances and pair base problems with side-constraint variants. Use those variants to test whether a validator detects specific omitted rules, and distinguish that detection outcome from the paper's end-to-end solving metric.
