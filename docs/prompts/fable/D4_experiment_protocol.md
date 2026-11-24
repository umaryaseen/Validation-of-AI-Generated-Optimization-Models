# D4: Validator suite, baselines, metrics, statistics

**Prerequisites:** D-001 to D-004 are accepted.

1. **Validators.** Group them by layer: static/structural, solver-level, reference-based, metamorphic or falsification, adversarial instances, LLM critic. For each validator, give the inputs it needs (reference model? instance data? NL text?), its expected detection profile and the implementation effort. Say whether we reimplement prior work (for example a battery in the style of Li & Hai, perturbation in the style of ReLoop, or an LLM check in the style of Opt-Verifier) and how faithfully.
2. **Baselines.** Solver status only; objective match against the reference; the best prior method we can reimplement.
3. **LLMs used to generate models.** Which models, how many runs per problem, temperature and budget. Justify each choice.
4. **Metrics.** Define each one formally: recall and precision per error class, false-positive rate on faithful models, localization accuracy (if applicable), runtime and LLM cost.
5. **Combinations.** Union, voting, and a cascade from cheap to expensive. Analyze complementarity: which errors each validator alone catches.
6. **Statistics.** Unit of analysis, bootstrap confidence intervals, paired tests (McNemar) for comparing validators, handling of multiple comparisons, seeds.
7. **Ablations.** Run only ablations that answer a sub-question.
8. **Threats to validity** (internal, external, construct) and how we mitigate them.
9. **Budget.** Compute and API cost, runtime on a laptop, and what to cut first if we fall behind.

**Output:** `docs/decisions/D-005-experiment-protocol.md`
