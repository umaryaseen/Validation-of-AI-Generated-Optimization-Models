# Wang et al. (2025) | ORGEval

Zhuohan Wang et al. *ORGEval: Graph-Theoretic Evaluation of LLMs in Optimization Modeling*. [arXiv preprint 2510.27610v1, 31 October 2025](https://arxiv.org/abs/2510.27610v1).

## Research question and method

Can structural comparison evaluate LP and MILP formulations across changes in instance data? ORGEval represents a candidate and reference as weighted bipartite graphs. Nodes encode variables and constraints, with features for objective coefficients, integrality, relation signs and right-hand sides. Edges encode constraint coefficients. The comparison allows renaming and permutations of variables and rows. It combines Weisfeiler–Lehman color refinement with a symmetric decomposability check. The graph condition makes matching color distributions sufficient for isomorphism on the certified instances (§§2–3, Theorem 3.1).

## Evidence

Bench4Opt separates the problem description, parameter file and reference LP file. Section 4.1 reports 394 modeling word problems and includes structured and unstructured descriptions. On the evaluated Bench4Opt comparisons, ORGEval judgments were 100% consistent over five random parameter configurations. DeepSeek-V3 and Claude Opus 4 tied at 54.82% accuracy under direct prompting. In a separate 75-instance MIPLIB timing study, the graph check averaged 32.07 seconds for the 25 open instances (§4, Tables 1–3).

## Limits

The guarantee concerns isomorphism for instantiated models under the graph condition. Five sampled configurations provide empirical evidence about the model family. Equivalent formulations can differ structurally, for example by adding slack variables, and fail this metric. The overview also reports 209 LP/MILP instances, so keep that count distinct from the 394 word problems (§§2.3, 3.1, 4).

## Thesis use

Use reference graph comparison as a structural baseline when trusted formulations are available. Include clean controls with renamed variables and reordered rows, plus equivalent formulations with auxiliary variables, to measure which legitimate transformations the baseline accepts.
