# D-001: Contribution and positioning

- **Status:** accepted (K4 passed 2026-12-07; K1 closed 2026-12-06; tactical refinements logged 2026-12-13)
- **Date:** 2026-11-16; accepted 2026-12-13
- **Decided by:** Umar; supervisors Florian Rösel and Martin Betz approved the setting and contribution on 2026-12-07 (Q1; `docs/meetings/2026-12-07-minutes.md`)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 (decision session; K1 check in the evening) · red-team: Gemini run on 2026-12-06 (RT-1, RT-2, RT-3, RT-5 resolved below on 2026-12-13); GPT-6.3-Astra scope and industry audit of 2026-12-13 (tactical refinements; `docs/ai-use-log.md`); the separate GPT red-team prompt (`docs/prompts/cross-model/redteam.md`) has not been run · supervisors consulted: yes, 2026-12-07
- **Evidence base:** `docs/literature/positioning_map.md` and `docs/literature/notes/K1-check-2026-11-16.md`. Read in full: Li & Hai, Zadorojniy et al., Opt-Verifier, OPT-Engine, OptArgus, ORSMT, thesis brief, research agenda. Assisted targeted read (numbers to verify): FLARE, ReLoop v1. Abstract or summary only: TriVAL, VeriSimpl, SemOPT, SAC-Opt, EquivaMap, RPX. ORGEval: not read on 16 Nov; full PDF text read on 2026-12-05 in an Opus 5.5 session (figures not inspected), see Rationale and the K1 table. *Update 2026-12-06:* FLARE (arXiv 2608.25220), ReLoop (NeurIPS 2026 camera-ready) and SemOPT (arXiv 2609.37361, preprint) read in full and their numbers verified against the PDFs in Gemini Notebook, with a venue and release check; pre-slide claims on ORGEval, OptArgus and ORSMT verified the same way. Abstract or summary only now: TriVAL, VeriSimpl, SAC-Opt, EquivaMap, RPX.

## Context
The working direction was solver-grounded, property-based and adversarial testing of LLM-generated MILP models. At least nine papers on validating or verifying such models have appeared since May 2026 (see the positioning map). The thesis needs a contribution they do not already deliver, that covers the six objectives of the brief, and that one student can carry to core results by 2026-12-31. *(Re-baselined 2026-12-05: full run by 2027-01-04, submission on 2027-01-31; see D-006.)*

## Options considered

| # | Option | Closest prior work and our delta | Effort to core results (person-days) | Main risk |
|---|---|---|---|---|
| O1 | Extend sound falsification tests to binary and logical structure (theory) | Li & Hai. Delta: new soundness results for indicator and big-M structure | 40+ | Needs polyhedral and duality theory; competes with the original authors |
| O2 | A new LLM-based verifier | Opt-Verifier, OptArgus, TriVAL, SAC-Opt, SemOPT. Delta: small | 15 | Crowded; no guarantees; hard to show a gain |
| O3 | Class-wise detectability study of validator families on parameterized MILP families | Li & Hai's detectability matrix (LP-type word problems, 11 operators); ORSMT's edit study (5 operators, one fixed instance); OptArgus's benchmark (LLM detectors, localization only). Delta: discrete and logical error classes, detection against instance budget, instance-based and solver-grounded validators, correct reformulations as negative controls | 24 (22 before the probes S and W were added) | Read as "only a comparison" |
| O4 | Error-targeted test-instance generation as a validation method | Zadorojniy et al. (LLM-written tests, binding-constraint bound); Li & Hai (slot probes); VeriSimpl (witness points); ReLoop (extreme scaling of one parameter, aimed at missing components only). Delta: instance profiles designed per error class and measured against random instances at equal solver budget | 12 on top of O3 | Gain over random instances may be small |
| O5 | Detecting weak-but-correct formulations | FLARE, EquivaMap; the sibling "improvement" thesis of the research agenda | 20 | Drifts from validation; overlaps a sibling topic |
| O6 | SMT- or proof-based checking | ORSMT (exact, per instance), FLARE (proofs for all instances), RPX | 40+ | Tool- and math-heavy; crowded. Used as comparators instead (D-005) |

## Criteria and weights

| Criterion | Weight | Why this weight |
|---|---|---|
| Feasible by 31 Dec (re-baselined 5 Dec: full run by 4 Jan) | 0.25 | Hard constraint set by Umar |
| Novelty against closest work | 0.20 | Must be defensible, but a master's thesis needs a clear delta, not a new paradigm |
| Covers brief objectives 1–6 | 0.20 | The brief is the grading basis |
| Data and benchmarks available | 0.10 | Avoids a blocked start |
| Low mathematical depth required | 0.10 | Umar's profile is engineering and evaluation |
| Defensible in the oral exam | 0.05 | Every design choice must be explainable |
| Career value | 0.10 | AI evaluation and LLM engineering roles |

Scores from 1 (poor) to 5 (good). These are judgments, not measurements.

| Option | Feasible | Novelty | Brief | Data | Low math | Defense | Career | **Weighted** |
|---|---|---|---|---|---|---|---|---|
| O1 | 1 | 4 | 3 | 3 | 1 | 2 | 2 | 2.35 |
| O2 | 4 | 1 | 3 | 4 | 5 | 3 | 4 | 3.25 |
| **O3** | 4 | 3 | 5 | 4 | 4 | 4 | 4 | **4.00** |
| O4 alone | 3 | 4 | 3 | 4 | 3 | 4 | 4 | 3.45 |
| O5 | 3 | 3 | 2 | 3 | 2 | 3 | 2 | 2.60 |
| O6 | 1 | 2 | 3 | 3 | 1 | 2 | 3 | 2.05 |

*Note of 2026-12-05 (re-baseline; scores not re-estimated):* the build window shrinks from about six weeks to about four, two of them at half capacity. This lowers feasibility for every option. If O3's feasibility drops by one point, its score is 3.75, still above O4 alone (3.45) and O2 (3.25), so the ranking stands.

## Decision
**O3 is the backbone and O4 is the method contribution inside it.** O5 shrinks to a small formulation-quality report on the negative controls.

In one sentence: the thesis builds a test-driven validation framework for *parameterized* MILP models with binary and logical structure, and measures per error class what instance-based solver tests, reference-free relations, solution audits and an LLM critic detect, with error-targeted test instances as the method under study.

**Tightened contribution statement (accepted 2026-12-13).** The thesis measures the effect of test-instance design and instance budget (1–25 instances) on detection, per semantic MILP error class, across two problem families (F1 facility location, F2 lot sizing). It compares (i) error-targeted with random test instances, (ii) reference-based with reference-free validators, and (iii) both with LLM critique, on three quantities: detection of semantic errors, false alarms on valid reformulations (N1–N5, reported individually), and cost. It does not propose a new verifier.

**The thesis claims**
1. A testable subset of the existing error taxonomies: 16 MILP-specific classes mapped to OptArgus's types, each with an executable mutation operator and the instance condition under which the error becomes visible (D-004). The classes are not new; the operators on parameterized models and the visibility conditions are.
2. A reproducible benchmark: 2–3 problem families with natural-language specifications, reference formulations, correct reformulations as negative controls, class-labeled mutants, instance generators, and labeled LLM-generated models (D-003).
3. A method: profile-based generation of test instances aimed at specific error classes, evaluated against nominal and random instances (D-005).
4. An empirical detectability matrix (error class × validator × instance budget) with false-alarm rates on correct reformulations and cost. Each miss is attributed to one of two causes: the instance does not expose the error, or it does and the value comparison does not see it.
5. Recommendations on what can be automated and where expert review remains necessary.

**The thesis does not claim** the first error taxonomy or the first injected-error benchmark (OptArgus), that value agreement is unreliable (shown four times already, see Rationale), sound guarantees (Li & Hai), exact per-instance verification (ORSMT), a new LLM verifier, or equivalence proofs (FLARE). Nor does it claim the parameterized, model–data separated setting or a first benchmark of that kind: ORGEval defines a model as a map from parameters to instances and presents Bench4Opt for this setting (Def. 2, §1, §4.1; added 2026-12-05). It does not check agreement between a written model and its code (ORSMT, OptArgus's implementation family): a candidate here is one executable model.

**Positioning in two sentences.** Prior work shows that agreement of the optimal value on one instance hides errors and answers with heavier machinery: sound algebraic tests, exact SMT comparison per instance, proofs for all instances, LLM auditors. The cheapest remedy for a parameterized model, testing on more and better-chosen instances, has not been measured per error class; the thesis measures how far it goes and what is left for the heavier methods.

## Rationale
What the papers show:
- Li & Hai's operators are direction flip, omission, right-hand-side swap, dropped objective term, sense flip, entity misbinding, hard-coded data, slot scaling, objective scaling and redundant rows (Table 2). Variable domains, indexing, logical implications and big-M linearization are absent.
- Their appendix states that the benchmark corpora contain "no binary decisions, fixed charges, or capacity-linking rows", and in their own depot example a corrupted or deleted linking row passes both operating points (EC.3).
- Without a declared formulation their pooled detection is 29.2% and omitted constraints are never detected (§7.2).
- Zadorojniy et al. restrict to LPs and report one aggregate mutation coverage figure (§1, §5). Opt-Verifier evaluates its verifier on 30 problems with random corruptions (§5.5).
- OPT-Engine locates generation errors in constraints, most clearly in added logical side constraints (§5).
- The brief asks for exactly the classes the above leave out: incorrect indexation, wrong variable domains, invalid logical implications, incorrect linearizations, overly restrictive and weak-but-correct formulations (objective 2), and for adversarial test instances (objective 3).
- OptArgus's taxonomy contains these classes, but its detectors are LLM auditors, its injected benchmark reports localization without results per type, and 13 of its 31 constraint types could not be built from its word-problem seeds (Table 3, App. B.3.1). Its benchmark is not released (§5).
- ORSMT compares model and code exactly on one fixed instance. Its edit study has five operators without implication, big-M or indexing errors. Comparing optimal values misses 43.8% of 10,781 proved changes; a one-direction inclusion check misses 53.2%, including every tightened right-hand side (Table 43).
- Value agreement hides errors in four independent measurements: Li & Hai 23.8% of mutants (§7.2), ORSMT 43.8% (Table 43), OptArgus 1.0–31.1% of value-matching outputs depending on the generator (Table 4), and FLARE's one-instance execution baseline at 83.3% accuracy (Table 1; verified against the PDF on 2026-12-06).
- FLARE decides reformulation claims for all instances but gives no verdict and no counterexample when a proof fails. *(Updated 2026-12-06, full PDF.)* On the 54-pair NP-hard subset of FormulationBench (§6.1), Table 1 with Opus 5 gives execution 83.3%, EquivaMap 81.5%, FLARE 100.0% (410.6 s, $1.18 per pair) and FLARE-NL, the LLM-only variant with the reference, 100.0% (13.9 s, $0.048 per pair). With other backbones FLARE-NL reaches 96.3% (GPT-5.6 Sol) and 95.1% (DeepSeek V4 Pro); when the implicit assumptions are removed from the prompt (`Allow Implicit`), it drops to 93.2%, 75.9% and 80.9% (Table 3). The NeurIPS 2026 poster lists 116 formulations, 96.9% for FLARE and 99.3% for FLARE-NL; these are kept apart from the arXiv numbers.
- ReLoop v1 tests by extreme scaling of single parameters on a structured MILP benchmark (RetailOpt-190) and reports end-to-end accuracy only: no detection rates per error type and no false alarms on correct models (assisted read, to verify).
- *(Added 2026-12-06; the NeurIPS 2026 camera-ready of ReLoop, read in full, supersedes the v1 bullet above.)* The final version adds an injected-defect study: 240 single-component omission knockouts across 38 archetypes, with 99.2% recall (238/240) and 26.7% false flags on the intact code (64/240; 38.2% for OPT-type components) (App. I, Table 25). The knockouts are omissions only; coefficient-magnitude errors, present-but-wrong constraints and deliberate reformulations are not tested (Table 3). The layer adds 0.0 pp strict accuracy on RetailOpt-190 (Table 8, §5.4). RetailOpt-190 is mostly LP: only family F6 (4 archetypes, 20 instances) has binary triggers, big-M and integer pack sizes (App. A.6; App. F.1, Table 21). In the residual audit, 42 of 43 true modeling errors are structural (App. J).
- *(Added 2026-12-06, full read.)* SemOPT trains a pairwise semantic reward model (Bradley–Terry loss on 8,254 preference pairs) that guides a hierarchical search for repair; the solver serves only as an executability check. Its 10 mutation operators (Table 9, App. B.1) generate training negatives, not test cases, and omit logic, big-M and coupling errors (A2, B2, B3, D1–D4) and every reformulation control (N1–N5). It reports accuracy and reward-model AUC/F1 (Tables 1, 5), not detection per error class.
- *(Added 2026-12-05, full text read.)* ORGEval treats a model as a map from parameters to instances (Def. 2, p. 3) and argues that a model must be correct for all data configurations, not for one (§2.2, p. 4). It checks equivalence to a reference by graph isomorphism on five random configurations (§2.3, §4.2). By design, slack variables or a different formulation strength make a model "different" (§3.1, p. 5). It reports LLM accuracy, verdict consistency and run time, with no error classes and no injected errors (Tables 1–3).

My inference:
- The under-covered slice is detection per semantic error class on models with indexed data and discrete or logical structure, as a function of how many and which instances are tested. *Corrected on 16 Nov:* an earlier version said the evaluations rest on word problems with one instance each. RetailOpt-190 (ReLoop) and FormulationBench (FLARE) are structured MILP collections; neither comes with class-labeled faulty models or detection rates. *Refined on 6 Dec:* RetailOpt-190 is mostly LP; only F6 (20 of 190 instances) has binary and big-M structure (ReLoop App. A.6).
- For parameterized models the natural validation tool is a test suite over generated instances. Which instances reveal which errors is unmeasured, and the brief names it explicitly.
- Exact comparison on an instance (ORSMT) is the ceiling for any test on that instance, and an LLM that sees the reference (FLARE-NL) is the cheap competitor to reference-based testing. Both belong in the comparison, not in the contribution.

## Consequences
- MILP only. No MINLP, no repair loop, no fine-tuning, no new LLM verifier, no soundness theory.
- Candidates follow a fixed interface (data in, decisions out). This removes data-binding errors from scope and must be stated as a limitation.
- The generation pipeline stays minimal: one prompt per specification.
- Prior methods appear as validators "in the style of" the originals, not as reproductions.
- New comparators from the K1 check (D-005): a separation probe and witnesses in both inclusion directions, a ReLoop-style presence test, and a critic that sees the reference. An exact SMT comparison is optional.

## Strongest argument against this decision
A reviewer can say the result is an incremental re-evaluation on hand-built problem families, given OptArgus's taxonomy, ORSMT's edit study and Li & Hai's matrix, and that an LLM with the reference (FLARE-NL) or an exact check (ORSMT) makes instance testing unnecessary. The answer rests on three things not found in what was read: detection per discrete and logical error class, detection measured against instance budget and instance design, and both of these with correct reformulations as negatives. Against the second objection: FLARE gives no counterexample and needs a reference for every model, ORSMT is per instance and its ten-second audit decides 4 of 14 problems with 1,000 or more constraints (Table 4), and both are included as comparators. OptArgus and ORSMT are now read in full; FLARE and ReLoop only through an assisted read. *(Update 2026-12-06: FLARE, ReLoop's NeurIPS 2026 version and SemOPT are now read in full as well, and K1 is closed without firing. FLARE-NL's drop to 75.9–93.2% under `Allow Implicit` (Table 3) bears on the second objection; how to use it is red-team point RT-5, accepted on 13 Dec with the mitigations listed below.)* **Confidence is medium to high for claims 2–4 and for the reworded claim 1.**

## Kill criteria
| ID | Check by | Condition | Action |
|---|---|---|---|
| K1 | 14 Dec (was 23 Nov) | After reading OptArgus, ORSMT, SemOPT, ReLoop and FLARE in full: one of them reports class-wise detection of solver-grounded or instance-based tests on models with binary, linking or big-M structure, including correct reformulations as negatives | Narrow to claim 3 (the instance method) and reuse their benchmark. **Status 16 Nov: not fired** for OptArgus and ORSMT (full read) and for FLARE and ReLoop v1 (assisted read). Open until FLARE's final version, ReLoop's latest version and SemOPT are read in full. ORGEval (full read, 5 Dec): not fired. **Status 6 Dec: CLOSED — not fired.** All six candidates (OptArgus, ORSMT, ORGEval, FLARE, ReLoop NeurIPS 2026, SemOPT) are read in full; none reports class-wise detection of solver-grounded or instance-based tests on MILP models with binary, linking or big-M structure using correct reformulations as negatives |
| K2 | 28 Dec, at the pilot (was 7 Dec); early signal on F1-base by 14 Dec | Pilot on family 1: fewer than 10% of faulty mutants pass the nominal check **and** random instances already kill at least 95% at 5 instances | Report it as a negative result, drop the emphasis on claim 3, move effort to the reference-free validators |
| K3 | 28 Dec, at the pilot (was 14 Dec) | Fewer than 25 faulty LLM-generated models after adding a weaker generator and more side-constraint variants | Rest the evaluation on mutants and state the limit |
| K4 | Supervisor meeting of Mon 7 Dec | Supervisors reject the parameterized-model setting or the family choice | Revise D-003 before building further. **Status 7 Dec: CLOSED, passed.** The supervisors approved the setting and the families (Q1, Q2; `docs/meetings/2026-12-07-minutes.md`) |

## K1 check of 2026-11-16, closed 2026-12-06 (details and closing addendum in `docs/literature/notes/K1-check-2026-11-16.md`)

| Paper | Condition met? | Effect on this decision |
|---|---|---|
| OptArgus (full read) | No: LLM auditors, localization metrics, no result per type, benchmark not released | Claim 1 reworded; D-004 mapped to its 83 types; its clean-artifact results are the published prior for the critic's false alarms |
| ORSMT (full read) | Partly: per-operator detection of value tests with equivalent rewrites, on one fixed instance, without logic or indexing edits | H2a becomes a replication; both inclusion directions tested; exact comparison as optional ceiling |
| FLARE (assisted read; full PDF verified 6 Dec) | No: proofs for all instances; one-instance value baseline only. *6 Dec:* confirmed; no semantic error classes, no instance-budget study, no falsifying counterexamples | Critic with reference added as comparator; FormulationBench as source of negative controls. FLARE-NL's `Allow Implicit` drop (Table 3) recorded under RT-5 |
| ReLoop v1 (assisted read) | No: perturbation test without detection metrics or false-alarm measurement | ReLoop-style presence test added as baseline; RetailOpt-190 as optional external check |
| ReLoop NeurIPS 2026 (full read, added 6 Dec) | No: injected defects are omission knockouts only (App. I; Table 3 excludes coefficient-magnitude errors, present-but-wrong constraints and structural decompositions); no classes A1–A3, B3, C1–C2, D1–D4; intact code as baseline, no deliberate reformulations N1–N5 | V4-R parameters confirmed (D-005); App. I's 26.7% intact-code flags are the published prior for V4-R false alarms; only RetailOpt-190 F6 is relevant to F2 (D-003) |
| SemOPT (abstract) | Unknown | Full read pending |
| SemOPT (full read, added 6 Dec) | No: neural reward model; solver only checks executability; no per-class detection metrics; no MILP logic or big-M operators; no reformulation controls | Its 10 training mutation operators are mapped to D-004 classes (D-004) |
| ORGEval (full read, added 5 Dec) | No: structural isomorphism against a reference, not a solver test; no error classes; correct non-isomorphic reformulations count as different by design (§3.1) | Cited for the parameterized setting (Def. 2) and for model-lossless reduction (Def. 3), which is close to the decision equivalence of D-003. No claim changes. *6 Dec:* §3.1 (p. 5) and Table 2 confirmed against the PDF; ICML 2026 workshop poster. *13 Dec correction:* Bench4Opt is publicly available (official repository and 394-row CC BY 4.0 dataset, per the 13 Dec audit; URL not yet recorded, TODO); the 6 Dec statement "not publicly released" is superseded; noted for literature accuracy, no integration time allocated |
| Oct–Dec 2026 papers (added 13 Dec; **provisional, abstract/reviews only; full PDF not verified**) | Not assessed against K1. Opt-Judger (ICLR 2027 submission) is rated very high overlap and must be read before the literature freeze on 15 Dec; the others are listed in `docs/literature/positioning_map.md` §7 | If any of them reports class-wise detection of instance-based tests on MILP models with binary or linking structure and correct reformulations as negatives, K1 reopens. Until read: no change to claims |

## Red-team findings and resolution
Gemini red-team of 2026-12-06, adjudicated on 2026-12-13 together with the tactical refinements of the same day (agreed by Umar; Claude Code applied them). All four points are **accepted**; the mitigations are now commitments. Where a mitigation changes the protocol it is recorded in D-003 or D-005 and takes effect when `protocol-v1` is frozen.

| Point raised (by) | Accepted / rejected | Reason |
|---|---|---|
| **RT-1** (Gemini): circularity or strawman risk in H2b. The same author designs the mutants, the visibility conditions, the profiles P1–P7 and the weak round-number baseline R | **accepted** (2026-12-13) | Mitigations committed: (1) H2b on mutants is reported as *mechanism validation*; the LLM-generated candidates are the non-circular generalization test. (2) Baseline profile R is strengthened to broad realistic draws, including heterogeneous, fractional and tight instances (D-003). (3) Dev, oracle and eval instance pools are strictly separated by seed and hash (D-003). (4) The starting profile is rotated over P1–P7 so that N = 1 is not always P1 (D-005) |
| **RT-2** (Gemini): tension between the decision-equivalence ground truth (N3 is correct) and the feasible-region probes S and W, which flag N3 | **accepted** (2026-12-13) | Mitigations committed: raw alerts, confirmed decision errors, region-only discrepancies (N3), formulation-quality metrics (N1, N2) and unresolved solver outcomes are separate columns. N1–N5 false alarms are reported individually, never pooled (D-005). Region-only flags are not hidden false alarms and not detections (D-003) |
| **RT-3** (Gemini): the V5 procedural checker (and the symbolic rows of S) need a full manual encoding of the specification | **accepted** (2026-12-13) | Two reference-free categories are kept apart: **V4** is black-box or specification-light; **V5** is reference-MILP-free and specification-grounded, a procedural audit that needs no linearization or big-M modeling. S uses requirement rows over the decision names and is reported with V5's category. The thesis states that V5 costs one hand-written checker per specification |
| **RT-5** (Gemini): FLARE-NL reaches 95.1–100% at $0.048 per pair with a reference (FLARE Tables 1, 3) | **accepted** (2026-12-13) | The thesis notes (a) FLARE-NL's drop to 75.9–93.2% under `Allow Implicit` (Table 3), (b) that FLARE judges LaTeX formulations while we test executable code, and (c) that FLARE gives no counterexample when a proof fails. A lean V6r stays **out of MUST-only mode**; it is the first stretch item, built only if the project is ahead of gate G4 (D-006). The critic-with-reference question stays exploratory |
