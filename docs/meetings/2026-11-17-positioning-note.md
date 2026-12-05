# Positioning note for the supervisors (draft)

> Superseded for the meeting of Mon 7 Dec 2026 by `2026-12-07-positioning-note.md`. Kept as the draft of 17 Nov; whether it was sent is not recorded.

**To:** Florian Rösel, Martin Betz
**Subject:** Thesis "Validation of AI-generated Optimization Models": proposed focus and a request for a short call

Dear Mr Rösel, dear Mr Betz,

since our last meeting the literature on validating LLM-generated optimization models has grown quickly, and I would like your steer on the focus before I build further.

**What already exists.** Li and Hai (arXiv 2607.16646, August 2026, preprint) derive solver-based tests from duality and sensitivity analysis that are designed never to flag a correct model. In their experiments on LP-type word problems these tests detect 44.5% of the injected errors when a declared formulation is available and 29.2% without it. ORSMT (arXiv 2610.29145, October 2026, preprint) compares a written model with its solver code exactly on one instance using an SMT solver; in its controlled study, comparing optimal values misses 43.8% of the model changes that the exact check proves. OptArgus (arXiv 2605.11738, May 2026, preprint) offers a taxonomy of 83 error types and LLM-based auditors, evaluated on word problems. Further work uses an LLM-based verifier (Opt-Verifier, ICML 2026), agent-written unit tests with mutation testing for LPs (Zadorojniy, Wasserkrug and Farchi, preprint), perturbation tests (ReLoop, preprint) and Lean proofs that a formulation is a valid reformulation of a reference (FLARE).

**What I think is still open.** None of the papers I have read reports, per error class, what tests on generated instances detect for parameterized MILP models with binary and logical structure. Li and Hai state that their corpora contain no binary decisions, fixed charges or linking constraints. ORSMT's controlled edits do not include logical implications, big-M linearizations or indexing errors, and OptArgus could not construct 13 of its 31 constraint error types from its seed problems. These are the error types the thesis description lists. I have read Li and Hai, ORSMT and OptArgus in full, FLARE and ReLoop only in part so far.

**Proposed focus.** A test-driven validation framework for parameterized MILP models (data in, decisions out) with binary and logical structure, and an empirical study that reports per error class what is detected by
1. differential tests against a reference formulation on generated instances, comparing optimal values and probing the feasible region in both directions,
2. reference-free relations (monotonicity, invariance, relaxation bounds),
3. independent audits of the returned solution, and
4. an LLM critic,

including false alarms on correct reformulations such as weak formulations. The error classes would follow OptArgus's taxonomy where they overlap. The method I would study in detail is the generation of test instances aimed at specific error classes, which the thesis description mentions as adversarial test instances.

**Proposed scope.** MILP only. Capacitated facility location and capacitated lot sizing, each with logical side constraints; single-machine scheduling if time allows. Open-source solver (HiGHS).

**Questions**
1. Do you agree with the focus on parameterized models with discrete and logical structure?
2. Are the two problem families suitable, and should they match a common benchmark of the other theses in the research agenda?
3. Is it acceptable that part of the study assumes a reference formulation, as long as the reference-free case is treated as well?

Could we have a 20-minute call this or next week? I can send a two-page summary of the planned experiments beforehand.

Best regards,
Umar Yaseen
