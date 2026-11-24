# Wasserkrug et al. (2024) | Decision Optimization CoPilot

Segev Wasserkrug et al. *From Large Language Models and Optimization to Decision Optimization CoPilot: A Research Manifesto*. [arXiv preprint 2402.16269v1](https://arxiv.org/abs/2402.16269v1).

## Research question and method

What should an optimization copilot do for a business user? The manifesto identifies three requirements: translate a business problem into a mathematical model, let the user verify correctness, and produce a computationally efficient formulation. The authors review prior work and run illustrative ChatGPT-4 experiments for each requirement (§§3–4).

## Evidence

- In the bike-hub example, the assistants selected a MILP but misrepresented demand and omitted coverage relationships. They then asked a non-expert to verify the equations directly (§4.2.1).
- On precisely specified vaccination-clinic and radiotherapy tasks, four of five runs were judged correct for each task. The clinic error omitted population weights from the objective. The radiotherapy error introduced a nonlinear expression where linearity was required. A separate attempt to simplify the bike-hub formulation preserved correctness in one of five runs (§§4.2.2–4.2.3).

## Limits

These are small demonstrations. The paper proposes what-if analysis, checks against reference constraints and objective quality, and user feedback as research directions. It reports no systematic detector-accuracy experiment (§5).

## Thesis use

Ground validation in business rules a domain expert can inspect. Use the examples to motivate missing-link, missing-objective-term and invalid-linearization mutations. Treat interpretation of ambiguous requirements as an upstream source of error when defining labels.
