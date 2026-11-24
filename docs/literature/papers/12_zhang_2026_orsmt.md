# Zhang et al. (2026) | ORSMT

Rui Zhang, Chenyu Zhou, Jianghao Lin, Yaoxin Wu, Dongdong Ge and Wen Song. *ORSMT: Unleashing the Potential of Satisfiability Modulo Theories for Semantic Verification and Repair in LLM-Based Optimization*. [arXiv preprint 2610.29145v1, 21 October 2026](https://arxiv.org/abs/2610.29145v1).

## Research question and method

Can satisfiability modulo theories (SMT) certify agreement across written formulations, executable solver models and reported solutions? ORSMT captures affine models with rational coefficients over real, integer and Boolean variables. It aligns observable decisions and projects out auxiliary variables. Exact queries seek a decision feasible on only one side or a pair ordered differently by the objectives. Separate queries check absolute objective values, feasibility and optimality of the reported solution, and any translated source requirements. A satisfiable violation query gives a witness. An unsatisfiable query certifies the encoded relation. The same checks govern adoption after reconstruction or revision (§§3–4).

## Evidence

Across 3,034 problems in 12 benchmark subsets and six Qwen2.5-Instruct sizes, there were 18,204 assigned outputs. Under protected selection, model–code match rose from 43.2% to 88.2%, and the rate of correct benchmark answers with a model–code match rose from 25.2% to 40.2%. In the separate ten-second checking study, automatic backend selection decided 94.6% of 3,034 problems, with a 0.647-second median (§5, Tables 4 and 6).

## Limits

The guarantees depend on correct translation, a fixed observable-variable correspondence and, for preference agreement, single-valued objective graphs. A certified model–code match can coexist with a shared omission. Checking such an omission requires a formalized source obligation. Unavailable artifacts, ambiguous mappings, unsupported translations and timeouts can leave checks undecided (§§4.2–4.4, Appendix D.7).

## Thesis use

Use exact relation checks on a bounded set of small MILPs to validate mutant labels. Save feasible-region and source counterexamples as regression cases, and use equivalent auxiliary-variable reformulations as clean controls. Record undecided queries separately when comparing SMT and budgeted solver probes.
