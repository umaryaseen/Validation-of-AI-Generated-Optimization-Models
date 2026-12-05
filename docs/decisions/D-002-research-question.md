# D-002: Research question, sub-questions and hypotheses

- **Status:** proposed (depends on D-001)
- **Date:** 2026-11-16
- **Decided by:** Umar (sign-off pending)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 (revised the same evening after the K1 check; no experiment had been run) · red-team: Gemini run on 2026-12-06, findings RT-4, RT-6 and RT-7 pending adjudication (GPT red-team not yet run) · supervisors consulted: not yet

The hypotheses are written before any experiment is run. Do not edit them after the first full run; add a dated note instead.

## Main research question
For LLM-generated, parameterized MILP models with binary and logical structure: which semantic modeling errors can instance-based, solver-grounded tests detect, with and without a reference model, and how do they compare with LLM-based critique in detection rate, false alarms on correct reformulations, and cost?

This replaces the working question from the project instructions. The change narrows "optimization models" to parameterized MILP models with discrete structure and makes the comparison explicit.

## Sub-questions

| ID | Question | Hypothesis | Metric | Compared against | Refuted if |
|---|---|---|---|---|---|
| SQ1 | Which semantic error classes occur in LLM-generated models for the chosen families, and how often? | Constraint-side classes (omission, indexing, logic, linearization) make up more than half of the faulty models; errors are more frequent in side-constraint variants than in canonical ones | Class frequencies among faulty generated models; error rate per specification variant | Canonical vs. side-constraint variants | Objective and domain classes dominate, or variants show no difference |
| SQ2 | How many faulty models pass execution and nominal-objective checks, how much do random and error-targeted instances reduce that share at equal solver budget, and why do the remaining misses occur? | H2a (replication): at least 20% of faulty mutants pass the nominal check. H2b: at 10 instances, the targeted suite detects more of those than random instances, mainly in the domain, misbinding, indexing, implication and big-M classes. H2c: on the same instances, probes of the feasible region in both directions detect faulty candidates that the comparison of optimal values misses, mainly omitted or weakened constraints and over-restriction | Share passing the nominal check; detection rate at budgets 1, 5, 10, 25; share of misses that are masked by the instance vs. exposed but value-blind | Nominal instance; random instances; value comparison alone | H2a: share below 10%. H2b: no significant difference (McNemar) or random is better. H2c: no significant difference at 10 instances |
| SQ3 | Without a reference model, what do metamorphic relations and solution audits detect per class, and at what false-alarm rate? | Relations raise no false alarms on correct reformulations but detect under 30% of linking, implication and linearization errors; solution audits detect clearly more in those classes | Detection per class; false alarms on negative controls | Each other; execution check | Relations detect over 50% in those classes, or audits add nothing |
| SQ4 | How does an LLM critic compare with solver-grounded tests, including on correct reformulations? | The critic has the highest reference-free detection rate and a non-zero false-alarm rate, concentrated on weak or unusual correct formulations | Detection; false alarms on negatives; localization accuracy; cost | Best solver-grounded reference-free validator. Exploratory, without hypothesis: a critic that also sees the reference formulation, against reference-based solver tests | Zero false alarms on negatives, or lower detection than solver-grounded tests |
| SQ5 | Which error classes remain undetected by all automated validators, and which cascade is cost-effective? | At least one class stays below 50% reference-free detection; expected candidates are over-restriction by an invalid big-M and wrongly imposed integrality | Detection of the union and of cascades; solver calls; LLM cost | Single validators | Every class is above 50% for some reference-free cascade |

## Prior measurements behind H2a, H2c and SQ4 (added 2026-11-16)
- **H2a.** Value agreement hides 23.8% of mutants in Li & Hai (§7.2), 43.8% of proved changes in ORSMT (Table 43) and 1.0–31.1% of value-matching natural outputs in OptArgus (Table 4). All three use word problems with one instance. H2a therefore checks whether the effect carries over to structured MILP families; it is not a new finding. The weight of SQ2 lies on H2b and H2c.
- **H2c.** In ORSMT, sampling four separating points detects 76.0% of changed pairs where value comparison detects 55.7%, and a check of one inclusion direction misses every tightened right-hand side (Tables 42–43).
- **SQ4.** OptArgus's single-agent auditor reports at least one finding on 51.7% of certified-correct artifacts and its multi-agent system on 14.7% (Table 1). FLARE reports 95.1–100% accuracy for an LLM that judges a candidate against a reference formulation (FLARE-NL on 54 pairs, Tables 1 and 3; verified against the PDF on 2026-12-06). When the implicit assumptions are removed from its prompt (`Allow Implicit`), accuracy drops to 75.9–93.2% depending on the backbone (Table 3). Neither uses class-labeled faulty models.

## Coverage check
| Brief objective | Where it is answered |
|---|---|
| 1 Literature review | positioning map, thesis chapter 2 |
| 2 Error taxonomy | D-004, SQ1 |
| 3 Validation methods | D-005 (validators V0–V6, probes X, S and W), SQ2–SQ4 |
| 4 Prototype framework | repository `src/`, D-005 |
| 5 Evaluation on realistic errors | SQ1–SQ5 on mutants and LLM-generated models |
| 6 What can be automated | SQ5, discussion chapter |

Correctness levels: syntactic and solver-level are the execution check V0; mathematical and semantic correctness are V1–V6; formulation quality is reported on the negative controls only (LP relaxation gap and node count against the reference).

## What was removed
- Any repair or regeneration loop: engineering without an evaluation question here.
- A demonstration interface: optional portfolio item after submission of the core results.
- Generalization "across optimization problem classes": two or three families cannot support it.

## Contribution statements
- **Abstract sentence:** We study, per error class, how well instance-based solver tests, reference-free relations, solution audits and an LLM critic detect semantic errors in LLM-generated parameterized MILP models, and show how much error-targeted test instances add over nominal-instance evaluation.
- **CV bullet:** Built a test-driven validation framework for LLM-generated optimization models (Pyomo, HiGHS, pytest, Hypothesis) and benchmarked instance-based, reference-free and LLM-based validators on class-labeled faulty models, measuring detection, false alarms and cost.

Both sentences state what was done. Results go in only after they exist.

## Red-team findings and resolution
Gemini red-team of 2026-12-06. Status of every point: **pending** adjudication (Fable or Opus); the mitigations are proposals to adjudicate, not decisions.

| Point raised (by) | Accepted / rejected | Reason |
|---|---|---|
| **RT-4** (Gemini): low statistical power per error class (about 6–7 mutants per class; sparse natural LLM counts). *Mitigation to adjudicate:* state that the inferential Holm-corrected McNemar tests run on pooled, pre-registered subsets, while per-class cells are exact counts and descriptive rates; pool LLM counts to groups A–E when n < 5 | pending | |
| **RT-6** (Gemini): refuting SQ4 by "zero false alarms" is sensitive to the critic's prompt wording on N2 and N4. *Mitigation to adjudicate:* pre-register V6's exact system prompt in `protocol-v1`, stating that semantic faithfulness is not formulation strength | pending | |
| **RT-7** (Gemini): the fixed V0 interface filters out data-binding and variable-shape errors. *Mitigation to adjudicate:* scope SQ1 explicitly to "V0-passing LLM-generated models" and report V0 failures separately | pending | |
