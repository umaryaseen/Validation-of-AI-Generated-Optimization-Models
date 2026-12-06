# Positioning brief: supervisor meeting, Mon 7 Dec 2026

- **For:** Florian Rösel, Martin Betz (FAU) · **From:** Umar Yaseen · **Prepared:** Sat 5 Dec 2026; updated Sun 6 Dec 2026 (PDF verifications, K1 closed)
- **Purpose:** lock the direction and the scope at gate K4. Only one more scheduled meeting (Mon 11 Jan 2027) comes before the hard submission deadline (Sun 31 Jan 2027).
- **Use:** source text for the meeting slides; it contains no slide layout. Decision records: `docs/decisions/D-001` to `D-006`, all *proposed*. Paper numbers were checked against the PDF text on 5 Dec, and FLARE, ReLoop (NeurIPS 2026) and SemOPT against their full PDFs on 6 Dec; no number in this brief rests on an assisted read any more. Claims of the papers and our inferences are kept apart; inferences are labeled.

## 0. Decisions needed on 7 Dec (details in §6)

| # | Question | Proposal |
|---|---|---|
| Q1 | Gate K4: setting and contribution | Accept: LLM-generated parameterized MILP models; class-wise detectability study with error-targeted test instances as the method |
| Q2 | Problem families | F1 facility location and F2 lot sizing as MUST; F3 scheduling as SHOULD |
| Q3 | What counts as "semantically correct" | Decision equivalence; formulation quality is not an error |
| Q4 | Reference-based vs. reference-free validation | Both, on the same candidates, as designed |
| Q5 | MUST-only fallback | Dated gates on 14 Dec, 21 Dec, 28 Dec and 4 Jan; fixed cut order; experiment freeze on 15 Jan |
| Q6 | Content of the 11 Jan meeting; feedback after it | Results snapshot for F1 and F2, plus draft Methods, Setup and Related Work |
| Q7 | Industry anchoring (open decision D-007) | Close: public and synthetic data only |

## 1. The thesis in one paragraph, and progress since the last meeting
An LLM-generated optimization model can run, solve and return a feasible optimum and still encode the wrong decision problem. Three papers from 2025–2026 address this with an LLM auditor (OptArgus), a structural comparison with a reference model (ORGEval) and an exact SMT check per instance (ORSMT). None measures how detection of each error class depends on the number and design of test instances, for parameterized MILP models with binary, linking and big-M structure. ORSMT comes closest, with per-operator miss rates of value comparison on one fixed instance. The thesis measures this dependence, uses correct reformulations as negative controls, and compares solver tests with an LLM critic.

**Progress since the last meeting**
- *Literature:* competitor papers since May 2026 mapped (33 entries in the literature matrix). Read in full: Li & Hai, Zadorojniy et al., Opt-Verifier, OPT-Engine, OptArgus, ORSMT, ORGEval, and since 6 Dec FLARE, ReLoop (NeurIPS 2026 version) and SemOPT.
- *Design:* contribution, research question, benchmark, taxonomy, protocol and plan drafted as decision records D-001 to D-006. The 16 error classes are mapped to OptArgus's taxonomy.
- *Kill criterion K1:* **closed 6 Dec — not fired** across OptArgus, ORSMT, ORGEval, FLARE, ReLoop (NeurIPS 2026) and SemOPT. None reports class-wise detection of instance-based solver tests on MILP models with binary, linking or big-M structure using correct reformulations as negatives.
- *Red-team:* Gemini red-team of D-001 and D-002 done on 6 Dec (seven points, adjudication pending); GPT red-team still to run.
- *Not yet:* implementation, which starts on 8 Dec once this meeting fixes the scope.

## 2. Positioning against the three core papers

### 2.1 Overview

| | OptArgus | ORGEval | ORSMT | This thesis |
|---|---|---|---|---|
| Citation | Li Z. et al., arXiv 2605.11738 v1 (May 2026), preprint | Wang Z. et al., arXiv 2510.27610 v1 (Oct 2025), preprint; ICML 2026 workshop poster | Zhang R. et al., arXiv 2610.29145 v1 (Oct 2026), preprint | — |
| What decides | LLM auditors read text, model and code | Graph isomorphism with a reference | SMT solver (Z3, cvc5) | MILP solver on generated instances; LLM critic as comparator |
| Question answered | Is the artifact faithful, and where is the error? | Is the model structurally identical to the reference? | Do the written model and its code agree exactly on this instance? | Which error classes do instance tests detect, on which instances, at what false-alarm rate? |
| Reference needed | No (used only to build the benchmark) | Yes | No, for model–code agreement | Both cases studied |
| Unit judged | One artifact from a single-instance word problem | A model, judged on 5 random instances | One fixed instance | A parameterized model, judged on 1–25 instances |
| Detection per error class | No (localization and category F1) | No error classes | Yes, for 5 edit operators | Yes, 16 classes |
| Binary, linking, big-M errors | Big-M types rare in its benchmark | No error study | No implication, big-M or indexing edits | Central |
| Correct reformulations as negatives | Certified-correct artifacts, not deliberate reformulations | Counted as different by design | 5 preserving rewrites | 5 control types (N1–N5) |
| Instances designed per error class | No | No (random, for verdict consistency) | No | Yes (profiles P1–P7) |
| Code and data | Not released in v1 | Not publicly released (v1; ICML 2026 workshop) | Public | — |

### 2.2 OptArgus: LLM auditing of formulation and code
**What the paper shows**
- A multi-agent LLM system audits problem text, symbolic model and solver code against a taxonomy of 83 error types: objective 18, variable 18, constraint 31, implementation 16 (Table 3, p. 31; Table 11).
- Benchmarks: 484 certified-correct artifacts, 1,266 single-error injections and 6,292 outputs of 13 generators, all built on word-problem seeds (abstract; App. B).
- On correct artifacts, the multi-agent system reports at least one finding on 14.7% and a single agent on 51.7% (Table 1, p. 8). On injected errors, its top finding names the right type in 40.3% (Table 1). On natural outputs, F1 is 0.617 against 0.521 (Table 2).
- Among outputs that match the reference objective value, 1.0% to 31.1% are still wrong, depending on the generator (Table 4, p. 34).

**What it leaves open**
- The detector is an LLM. Solver runs build and screen the benchmark and are "not the dominant operation" in the detector loop (App. F, p. 72).
- No detection rate per error type. 25 of the 83 types cannot be built from its seeds, 13 of the 31 constraint types among them, and the big-M types are among the rare ones (Table 3 and App. B.3.1, p. 31).
- Code, data and benchmark are not released; release is promised "upon acceptance" (§5, p. 7).
- It counts formulation-quality issues as errors: redundant variables, symmetry, unused sparsity and an oversized big-M (types 2.5.1–2.5.3, 3.5.2). The thesis brief separates these from semantic correctness.

**Our delta.** We adopt its taxonomy: our 16 classes are a mapped subset (D-004), not a new taxonomy. What is ours: executable mutation operators on parameterized models, the instance condition that makes each class visible, and solver-grounded detection per class. Its false-alarm rates on correct artifacts are the published prior for our LLM critic.

### 2.3 ORGEval: structural equivalence with a reference
**What the paper shows**
- A model is a map from parameters to instances (Def. 2, p. 3). One-instance value comparison is called inadequate because "a mathematical model should be correct across all possible data configurations" (§2.2, p. 4).
- An instantiated LP or MILP becomes a weighted bipartite graph. Equivalence means isomorphism up to renaming and reordering of variables and constraints. It is tested by a Weisfeiler–Lehman variant with a symmetric-decomposability check that guarantees the verdict (Def. 6–7, Def. 3.1, Theorem 3.1; pp. 5–7).
- The model-level verdict uses five random parameter configurations (§2.3, §4.2). Verdicts agree across them in 100% of cases, against 94.11% for solver-based value comparison (Table 2, p. 8).
- Bench4Opt holds 394 model–data separated word problems (§4.1, §5), each with a description, a parameter file and a reference `.lp`. Its 16 problem classes include capacitated facility location (§4.1; Table 4, p. 13). The best direct-prompting accuracy is 54.82% (Table 3, p. 9).

**What it leaves open**
- By design it is stricter than equivalence in OR: slack variables or a different formulation strength make a model "different" (§3.1, p. 5). Every correct but non-isomorphic reformulation is therefore scored wrong. *Our inference:* it cannot tell a wrong big-M from a different valid big-M, because both change the coefficients.
- It has no error classes, no injected errors and no detection or false-alarm rates per class. Its instances are random and serve verdict consistency; they are not designed to expose errors.
- The reference must share the candidate's parameter support. Code and data are not publicly released (v1 has no public link; checked 6 Dec).

**Our inference from its data.** In its solver baseline, random configurations made more than 60% of the models impossible to evaluate because they were infeasible, and 5.89% of the remaining pairs changed verdict across the five configurations (§4.2, Table 2). ORGEval reads this as unreliability of solving. We read it as evidence for two things: the instance decides what a value test sees, and instances must be feasible by construction. Both motivate designing instances rather than abandoning solving.

**Our delta.** Same setting, opposite route: ORGEval stops solving and compares structure, while we keep solving and design the instances. *Our inference:* the two approximate equivalence from opposite sides. On each sampled instance, an "equivalent" verdict from isomorphism is guaranteed under its graph condition, but valid reformulations are rejected. A counterexample from a solver test is a real difference, given a correct reference and solver tolerance, but tests can miss errors. We measure those misses per class and per instance budget. Our ground truth, decision equivalence (D-003), is close to ORGEval's model-lossless reduction (Def. 3, p. 4). The differences: the decision map is fixed by our interface, and the check runs on a finite instance pool instead of all parameters.

### 2.4 ORSMT: exact model–code agreement on one instance
**What the paper shows**
- SMT queries decide whether a written formulation and its solver code admit the same decisions and rank them the same way on one fixed instance. When they differ, the query returns a witness (§§3–4).
- Scale: 3,034 problems from 12 natural-language modeling benchmarks × 6 Qwen2.5 sizes = 18,204 outputs, with 1,905 refuted and 7,867 equivalent model–code pairs (Table 1; §5, p. 8). 94.6% of problems are decided within 10 s, but only 4 of the 14 problems with 1,000 or more constraints (Table 4, p. 9).
- Controlled edit study with five operators: drop constraint, tighten right-hand side, flip relation, relax integrality, perturb coefficient (Table 40). Value comparison misses 43.8% of 10,781 proved changes, and 63.6% of relaxed integralities. A check in one inclusion direction misses every tightened right-hand side (Table 43, p. 37). Four sampled separating points detect 76.0% of changes and accept 99.5% of equivalent pairs (Table 42, p. 36).

**What it leaves open**
- Everything is per instance. It does not ask which instances, or how many, a parameterized model needs.
- It checks agreement between model and code, not faithfulness to the problem text. A requirement "omitted by both" passes unless a source obligation is formalized (§1, p. 2).
- Its edits contain no implication, big-M or indexing errors (Table 40), and its benchmarks are word problems.

**Our delta.** Exact per-instance comparison is the ceiling for any test on that instance. We treat ORSMT's public checker as an optional calibration (COULD) and replicate its central finding, that value comparison is blind to many errors, on structured MILP instead of claiming it. Its Table 43 motivates our probes in both inclusion directions (S and W). New here: the instance as the variable under study (profile and budget), and the MILP classes its operators omit (variable domains, linking, indexing, implications, big-M).

### 2.5 Why the delta holds, and what we do not claim
- **Gap in the evidence.** No paper read reports per-class detection for instance-based solver tests on MILP models with binary, linking or big-M structure, with correct reformulations as negatives. ORSMT is closest: per-operator miss rates with preserving rewrites as negatives, but on one fixed instance and without linking, implication, big-M or indexing errors. Kill criterion K1 is **closed (6 Dec) — not fired** across OptArgus, ORSMT, ORGEval, FLARE, ReLoop (NeurIPS 2026) and SemOPT.
- **Different variable.** The independent variable is the instance set: how many instances (1, 5, 10, 25) and which ones (profiles aimed at error classes). ORSMT and OptArgus fix one instance; ORGEval samples five at random, for consistency only.
- **Different notion of correctness.** Decision equivalence, with formulation quality kept separate as the brief requires. This makes false alarms on correct reformulations measurable. OptArgus cannot measure them because it counts quality issues as errors; ORGEval cannot because it rejects non-isomorphic models.
- **Not claimed:** a new taxonomy (OptArgus); the parameterized setting or a first model–data separated benchmark (ORGEval); that value agreement hides errors (Li & Hai, ORSMT, OptArgus, FLARE); exactness (ORSMT); proofs for all instances (FLARE); a new LLM verifier.
- **Strongest objection:** "an incremental re-evaluation on hand-built families". Answer: the quantities measured here do not exist in the papers read, and the heavier methods enter as comparators or ceilings. Hand-built families are needed because no public set found so far has class-labeled faulty models with negative controls. Bench4Opt is not publicly released; FormulationBench and RetailOpt-190 are inspected by 14 Dec (in RetailOpt-190 only family F6, 20 of 190 instances, has binary and big-M structure; ReLoop App. A.6).

*Context, not core:* Li & Hai (arXiv 2607.16646, preprint) give sound solver tests with 0.0% false positives. Without a declared formulation their pooled detection is 29.2% (§7.2, p. 19), and their corpora contain "no binary decisions, fixed charges, or capacity-linking rows" (EC.3, p. 33). FLARE (arXiv 2608.25220; NeurIPS 2026 poster) proves reformulations against a reference in Lean; its natural-language variant FLARE-NL reaches 95.1–100% on 54 pairs at $0.048 per pair (Tables 1, 3). ReLoop (NeurIPS 2026) tests presence by extreme parameter scaling; on 240 injected omissions it reaches 99.2% recall but flags 26.7% of intact code (App. I), and 42 of 43 residual true modeling errors are structural (App. J). SemOPT (arXiv 2609.37361, preprint) repairs models with a learned reward model and reports no per-class detection. FLARE-NL and ReLoop's rule enter as comparators V6r and V4-R.

## 3. Scope

| Element | Proposal (decision record) |
|---|---|
| Research question | For LLM-generated, parameterized MILP models with binary and logical structure: which semantic errors can instance-based, solver-grounded tests detect, with and without a reference, and how do they compare with LLM critique in detection, false alarms on correct reformulations and cost? (D-002) |
| Sub-questions | SQ1 error frequencies in LLM outputs · SQ2 nominal vs. random vs. targeted instances, and why misses occur · SQ3 reference-free relations and solution audits · SQ4 LLM critic vs. solver tests · SQ5 what stays undetected; cost-effective cascade (D-002) |
| Candidates | Pyomo code behind a fixed interface, `build_model(data)` and `decision_expressions(model)`: data in, decisions out (D-003) |
| Families | F1 capacitated facility location, F2 capacitated lot sizing with setups; each has a base specification and 3 logical side-constraint variants, 8 specifications in total. F3 single-machine scheduling is SHOULD and specified only in outline (D-003) |
| Error classes | 16 classes in five groups: variable domains A1–A3; missing or spurious constraints B1–B3; direction, misbinding and indexing C1–C3; logic and big-M D1–D4; objective E1–E3. Mapped to OptArgus (D-004) |
| Negative controls | N1 equivalent strong reformulation, N2 weak but correct, N3 optimality-preserving tightening, N4 objective in another unit, N5 redundant rows (D-004) |
| Validators | V0 execution; V1 nominal value; V2 and V3 differential tests on random and targeted instances; X cross-injection; S separation probe; W witnesses; V4 metamorphic relations; V5 solution audit; V6 LLM critic. SHOULD: V4-R presence test, V6r critic with reference (D-005) |
| Populations | About 110 mutants, about 32 controls, 120 LLM-generated candidates (8 specifications × 3 generators × 5 samples) (D-003, D-005) |
| Metrics | Detection per class × validator × budget (1, 5, 10, 25 instances); share passing the nominal check; miss attribution; false alarms; precision and recall on LLM candidates; cost. Five pre-registered comparisons, Holm-corrected (D-005) |
| Out of scope | MINLP, repair loops, fine-tuning, a new verifier, data-binding errors (removed by the fixed interface), formulation strengthening |

## 4. Cut-line and fallback

| Tier | Content |
|---|---|
| MUST | F1 and F2; mutants; negative controls; V0–V4, X, S, W, V5, V6; LLM-generated candidates from at least two generators; detectability matrix with false alarms and miss attribution |
| SHOULD | F3; third generator; V4-R; V6r; negative controls from FormulationBench; ablations |
| COULD | LLM-written checker; ORSMT's checker on a subset; RetailOpt-190 or OPT-Engine external check; demo interface |

- **Cut order:** F3 → V6r → V4-R → third generator → critic sensitivity check → ablations.
- **Never cut:** the 16 classes, the negative controls and the size of the LLM-generated population. Proposal: if the third generator goes, samples per specification rise from 5 to 8.
- **Gates (proposed):**
  - G1, Mon 14 Dec: F1-base detection table from one command; K1 closed (met early, 6 Dec). Up to two working days late: drop F3. Later: MUST-only.
  - G2, Mon 21 Dec: every MUST mutant of F1 and F2 separated by the oracle pool or documented as equivalent. Missed: MUST-only.
  - G3, Mon 28 Dec: pilot done; protocol frozen. Missed: MUST-only.
  - G4, Mon 4 Jan: full run reproducible from raw outputs. Missed: no ablations.
  - No new experiments after Fri 15 Jan.
- **Capacity check:** at about 20 hours per week, with 22 Dec – 1 Jan at half capacity, the build-and-run window 8 Dec – 4 Jan offers about 60 hours. The plan of 16 Nov gave the same work about 80. Without about 27 hours per week in that window, MUST-only is the realistic default.

## 5. Plan, 7 Dec – 31 Jan (D-006, aligned with the workflow plan)

| Window | Deliverables | Done when / gate |
|---|---|---|
| Mon 7 Dec | This meeting | K4 |
| 8–14 Dec | Red-team findings adjudicated (K1 already closed on 6 Dec); F1 specification; F1-base: reference model, interface, profiles R and P1–P4, 10 mutants, V0–V2, oracle pool | D-001 and D-002 accepted or revised; F1-base table from one command (G1) |
| 15–21 Dec | Literature freeze (15 Dec). F1 variants and controls; F2 base, variants and controls; profiles P5–P7, V3, X, S, W | All MUST mutants separated or documented (G2); D-003 and D-004 accepted |
| 22–28 Dec (half capacity) | V4, V5, V4-R; 120 LLM-generated candidates; pilot | K2 and K3 checked; protocol frozen (G3) |
| 29 Dec – 4 Jan (half capacity) | V6, V6r; labels; full run 1; statistics; F3 only if G2 and G3 were met | Results regenerate with one command (G4) |
| 5–11 Jan | Ablations; analysis and failure analysis; figures; draft Methods, Setup, Related Work and Results | **Mon 11 Jan: results snapshot** |
| 12–24 Jan | Feedback worked in; relabeling check; full draft; external review of the draft | Full draft by Sun 24 Jan |
| 25–31 Jan | Rewrite in own voice; references; AI-use log; reproducibility | **Sun 31 Jan: submission** |

## 6. Decision questions, in priority order

**Q1. Gate K4: do you accept the setting and the contribution?**
- *Proposal:* LLM-generated, parameterized MILP models behind a fixed interface. The contribution is a class-wise detectability study, with error-targeted instance profiles as the method. No new verifier, no new taxonomy, no claim to a first benchmark (§2.5).
- *Why now:* building starts on 8 Dec, and only one meeting remains before submission.
- *Options:* (a) accept; (b) accept with named changes; (c) reject: D-003 is revised this week and the F1 build waits.
- *Default if left open:* (a), confirmed by e-mail by Wed 9 Dec.

**Q2. Are F1 and F2 the right MUST families, with F3 as SHOULD?**
- *Proposal:* F1 facility location and F2 lot sizing. Together they carry fixed charges, linking rows, big-M constraints, time indices and logical side constraints, and small instances solve in under a second (D-003). F2 adds the time-index and boundary errors (C3: initial inventory, off-by-one) and the setup big-M (D2) that F1 lacks. FormulationBench provides a public capacitated warehouse location cross-check for F1. Bench4Opt includes capacitated facility location (Table 4) and is not publicly released. F3 is built only if G2 and G3 are met.
- *Alternative:* F3 instead of F2. It brings disjunctive big-M and precedence errors (OptArgus types 3.9.x) but loses F2's time-index errors, and it would need a full specification now.
- *Also:* should a family match one used by the other theses of the research agenda?
- *Default if left open:* F1 and F2 MUST, F3 SHOULD.

**Q3. What counts as "semantically correct"?**
- *Proposal:* decision equivalence. On every instance of the oracle pool the candidate returns the reference's status and optimal value, and its optimal decisions are feasible in the reference (D-003). A weak but correct model (N2) is not an error. Differences in the feasible region without a difference in decisions (N3) are reported separately.
- *Why it matters:* this definition fixes the labels, and therefore every detection and false-alarm rate. OptArgus counts quality issues as errors; ORGEval counts every non-isomorphic model as different.
- *Options:* (a) decision equivalence; (b) equal feasible sets per instance, which is stricter and is ORSMT's notion (N3 becomes an error, and S and W become the primary tests); (c) equal optimal value only, which is weaker and known to hide errors.
- *Default if left open:* (a).

**Q4. Is the balance between reference-based and reference-free validation right?**
- *Proposal:* both pillars, on the same candidates. Reference-based tests (V2, V3, X, S, W) measure how much better instances add (hypotheses H2b, H2c). Reference-free validators (V4 relations, V5 audit, V6 critic) measure what remains possible without a reference (SQ3–SQ5). Of the five pre-registered comparisons, two are reference-based and three reference-free.
- *Why ask:* deployment usually has no reference; benchmarking and model maintenance do. Your preference decides which results lead the thesis. For scale: Li & Hai lose about a third of their detection without a declared formulation (44.5% to 29.2%, §7.2), and in FLARE an LLM given the reference reaches 95.1–100% on reformulation pairs (Tables 1, 3). That figure drops to 75.9–93.2% when implicit assumptions are removed from its prompt (`Allow Implicit`, Table 3).
- *Options:* (a) balanced, as designed; (b) reference-free leads, with reference-based results as an upper bound; (c) reference-based leads.
- *Default if left open:* (a).

**Q5. Do you agree with the MUST-only fallback?**
- *Proposal:* gates G1–G4 and the cut order of §4. The classes, the controls and the size of the LLM-generated population are never cut. No new experiments after 15 Jan.
- *Questions:* would a MUST-only thesis be complete in your view, that is, F1 and F2, validators V0–V6 with X, S and W, and two generators? Is any SHOULD item essential to you, for example V6r, the critic that sees the reference?
- *Default if left open:* triggers as proposed.

**Q6. What should the 11 Jan meeting show, and is feedback possible after it?**
- *Proposal for 11 Jan:* the detectability matrix for F1 and F2 (16 classes × MUST validators × instance budgets) with false alarms on N1–N5 and miss attribution; first error frequencies in LLM-generated models (SQ1); a failure analysis of what stays undetected; draft Methods, Experimental Setup and Related Work.
- *Questions:* is this the right content? Could you give written feedback on the full draft around 20–24 Jan, or hold a short call in the last week?
- *Default if left open:* as proposed; the full draft is finished by 24 Jan without counting on further feedback.

**Q7. May we close D-007 (industry anchoring)?**
- *Proposal:* no industry case study. Only public benchmarks and our own synthetic instances, no employer data, plus one paragraph in the discussion on practical use.
- *Options:* (a) close as proposed; (b) a small anonymized illustrative case, at a cost in time and with data-protection constraints.
- *Default if left open:* (a).

## Sources and verification
- Read in full and checked against the PDF text on 5 Dec 2026, by text extraction with figures not inspected: OptArgus v1, ORGEval v1, ORSMT v1, Li & Hai v2. Page numbers refer to the arXiv PDFs. Slide claims on ORGEval, OptArgus and ORSMT re-verified in Gemini Notebook on 6 Dec.
- Read in full and verified against the PDFs in Gemini Notebook on 6 Dec 2026, with a venue and release check: FLARE (arXiv 2608.25220; NeurIPS 2026 poster numbers kept apart), ReLoop (NeurIPS 2026 camera-ready), SemOPT (arXiv 2609.37361, preprint). Not yet read in full: TriVAL, VeriSimpl, EquivaMap.
- Our inferences are labeled in the text. Main ones: ORGEval's verdict changes across instances as evidence for instance design; the "opposite sides" reading of isomorphism and testing; the closeness of decision equivalence to ORGEval's Def. 3.
- Full evidence: `docs/literature/positioning_map.md`, `docs/literature/notes/`, `docs/decisions/`.
