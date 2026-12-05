# D-001: Contribution and positioning

- **Status:** proposed
- **Date:** 2026-11-16
- **Decided by:** Umar (sign-off pending)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 (decision session; K1 check in the evening) · red-team: not yet run · supervisors consulted: not yet
- **Evidence base:** `docs/literature/positioning_map.md` and `docs/literature/notes/K1-check-2026-11-16.md`. Read in full: Li & Hai, Zadorojniy et al., Opt-Verifier, OPT-Engine, OptArgus, ORSMT, thesis brief, research agenda. Assisted targeted read (numbers to verify): FLARE, ReLoop v1. Abstract or summary only: TriVAL, VeriSimpl, SemOPT, SAC-Opt, EquivaMap, RPX. ORGEval: not read on 16 Nov; full PDF text read on 2026-12-05 in an Opus 5.5 session (figures not inspected), see Rationale and the K1 table.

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
- Value agreement hides errors in four independent measurements: Li & Hai 23.8% of mutants (§7.2), ORSMT 43.8% (Table 43), OptArgus 1.0–31.1% of value-matching outputs depending on the generator (Table 4), and FLARE's one-instance baseline at 83.3% accuracy (Table 1; assisted read).
- FLARE decides reformulation claims for all instances but gives no verdict and no counterexample when a proof fails; its LLM-only variant with access to the reference reaches 95–100% on 54 pairs (assisted read, to verify).
- ReLoop v1 tests by extreme scaling of single parameters on a structured MILP benchmark (RetailOpt-190) and reports end-to-end accuracy only: no detection rates per error type and no false alarms on correct models (assisted read, to verify).
- *(Added 2026-12-05, full text read.)* ORGEval treats a model as a map from parameters to instances (Def. 2, p. 3) and argues that a model must be correct for all data configurations, not for one (§2.2, p. 4). It checks equivalence to a reference by graph isomorphism on five random configurations (§2.3, §4.2). By design, slack variables or a different formulation strength make a model "different" (§3.1, p. 5). It reports LLM accuracy, verdict consistency and run time, with no error classes and no injected errors (Tables 1–3).

My inference:
- The under-covered slice is detection per semantic error class on models with indexed data and discrete or logical structure, as a function of how many and which instances are tested. *Corrected on 16 Nov:* an earlier version said the evaluations rest on word problems with one instance each. RetailOpt-190 (ReLoop) and FormulationBench (FLARE) are structured MILP collections; neither comes with class-labeled faulty models or detection rates.
- For parameterized models the natural validation tool is a test suite over generated instances. Which instances reveal which errors is unmeasured, and the brief names it explicitly.
- Exact comparison on an instance (ORSMT) is the ceiling for any test on that instance, and an LLM that sees the reference (FLARE-NL) is the cheap competitor to reference-based testing. Both belong in the comparison, not in the contribution.

## Consequences
- MILP only. No MINLP, no repair loop, no fine-tuning, no new LLM verifier, no soundness theory.
- Candidates follow a fixed interface (data in, decisions out). This removes data-binding errors from scope and must be stated as a limitation.
- The generation pipeline stays minimal: one prompt per specification.
- Prior methods appear as validators "in the style of" the originals, not as reproductions.
- New comparators from the K1 check (D-005): a separation probe and witnesses in both inclusion directions, a ReLoop-style presence test, and a critic that sees the reference. An exact SMT comparison is optional.

## Strongest argument against this decision
A reviewer can say the result is an incremental re-evaluation on hand-built problem families, given OptArgus's taxonomy, ORSMT's edit study and Li & Hai's matrix, and that an LLM with the reference (FLARE-NL) or an exact check (ORSMT) makes instance testing unnecessary. The answer rests on three things not found in what was read: detection per discrete and logical error class, detection measured against instance budget and instance design, and both of these with correct reformulations as negatives. Against the second objection: FLARE gives no counterexample and needs a reference for every model, ORSMT is per instance and its ten-second audit decides 4 of 14 problems with 1,000 or more constraints (Table 4), and both are included as comparators. OptArgus and ORSMT are now read in full; FLARE and ReLoop only through an assisted read. **Confidence is medium to high for claims 2–4 and for the reworded claim 1.**

## Kill criteria
| ID | Check by | Condition | Action |
|---|---|---|---|
| K1 | 14 Dec (was 23 Nov) | After reading OptArgus, ORSMT, SemOPT, ReLoop and FLARE in full: one of them reports class-wise detection of solver-grounded or instance-based tests on models with binary, linking or big-M structure, including correct reformulations as negatives | Narrow to claim 3 (the instance method) and reuse their benchmark. **Status 16 Nov: not fired** for OptArgus and ORSMT (full read) and for FLARE and ReLoop v1 (assisted read). Open until FLARE's final version, ReLoop's latest version and SemOPT are read in full. ORGEval (full read, 5 Dec): not fired |
| K2 | 28 Dec, at the pilot (was 7 Dec); early signal on F1-base by 14 Dec | Pilot on family 1: fewer than 10% of faulty mutants pass the nominal check **and** random instances already kill at least 95% at 5 instances | Report it as a negative result, drop the emphasis on claim 3, move effort to the reference-free validators |
| K3 | 28 Dec, at the pilot (was 14 Dec) | Fewer than 25 faulty LLM-generated models after adding a weaker generator and more side-constraint variants | Rest the evaluation on mutants and state the limit |
| K4 | Supervisor meeting of Mon 7 Dec | Supervisors reject the parameterized-model setting or the family choice | Revise D-003 before building further |

## K1 check of 2026-11-16 (details in `docs/literature/notes/K1-check-2026-11-16.md`)

| Paper | Condition met? | Effect on this decision |
|---|---|---|
| OptArgus (full read) | No: LLM auditors, localization metrics, no result per type, benchmark not released | Claim 1 reworded; D-004 mapped to its 83 types; its clean-artifact results are the published prior for the critic's false alarms |
| ORSMT (full read) | Partly: per-operator detection of value tests with equivalent rewrites, on one fixed instance, without logic or indexing edits | H2a becomes a replication; both inclusion directions tested; exact comparison as optional ceiling |
| FLARE (assisted read) | No: proofs for all instances; one-instance value baseline only | Critic with reference added as comparator; FormulationBench as source of negative controls |
| ReLoop v1 (assisted read) | No: perturbation test without detection metrics or false-alarm measurement | ReLoop-style presence test added as baseline; RetailOpt-190 as optional external check |
| SemOPT (abstract) | Unknown | Full read pending |
| ORGEval (full read, added 5 Dec) | No: structural isomorphism against a reference, not a solver test; no error classes; correct non-isomorphic reformulations count as different by design (§3.1) | Cited for the parameterized setting (Def. 2) and for model-lossless reduction (Def. 3), which is close to the decision equivalence of D-003. No claim changes |

## Red-team findings and resolution
| Point raised (by) | Accepted / rejected | Reason |
|---|---|---|
| | | |
