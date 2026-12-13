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

*Revised 2026-12-05:* the structural baseline is not built (D-005). Its verdict on the controls N1–N5 follows from its definition and is cited together with ORSMT's measurement (Table 42).

## PDF check of 2026-12-05 (Opus 5.5; text extraction of arXiv v1, figures not inspected)

The summary above matches the PDF. Details added for the thesis:
- **Definitions (§2, pp. 3–5).** A model is a map from parameters to instances (Def. 2). Model-lossless reduction (Def. 3) asks for a decision map under which optimal solutions of one model are optimal in the other for every parameter, with infeasibility or unboundedness carried over; it is close to the decision equivalence of D-003. Model isomorphism (Def. 5) is stricter and implies mutual reducibility.
- **Stance on reformulations (§3.1, p. 5).** Only renaming and permutation are allowed. Slack variables or a different formulation strength count as a different formulation, which the authors call stricter than is usual in OR.
- **Solver baseline (§4.2, Table 2, p. 8).** More than 60% of the models could not be evaluated because random configurations were infeasible; 5.89% of the remaining pairs gave inconsistent verdicts across five configurations. Table 2 averages: feasibility consistency 35.62%, solver consistency 94.11%, ORGEval 100%.
- **Problem classes (Table 4, p. 13).** LP: diet, transportation, blending, production planning, network flow, portfolio, cutting stock, staff scheduling. MILP: knapsack, TSP, VRP, bin packing, set covering, capacitated facility location, capital budgeting, assignment.
- **Counts.** The rates in Table 3 are multiples of 1/197 per description style and of 1/394 overall (for example 125/197 = 63.45%, 91/197 = 46.19%, 216/394 = 54.82%), consistent with 197 problems in two description styles. This is our arithmetic, not a statement of the paper. The 209 instances of §4 remain unexplained.
- **Illustrations (App. D.1, pp. 26–27; Fig. 12, p. 30).** A spurious constraint that one configuration hides (Example 1, our class B3), a constant objective (Example 2), infeasible configurations (Example 3) and a verdict that flips between configurations (Example 7).
- **Availability.** No code or data link in the v1 text. *Correction 2026-12-13:* the 13 Dec audit reports that Bench4Opt is publicly available (official repository and 394-row CC BY 4.0 dataset); URL and license text not yet recorded here (TODO verify). No integration planned.
