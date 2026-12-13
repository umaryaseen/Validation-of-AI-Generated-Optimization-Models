# D-004: Error taxonomy and mutation operators

- **Status:** accepted (depends on D-001, D-003; correctness notion approved 2026-12-07, Q3; refinements logged 2026-12-13)
- **Date:** 2026-11-16; accepted 2026-12-13
- **Decided by:** Umar; supervisors approved decision equivalence, with formulation weakness and speed as quality and not error, on 2026-12-07 (Q3; `docs/meetings/2026-12-07-minutes.md`)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 (aligned with OptArgus and ORSMT after the full read) · red-team: Gemini RT-2 and RT-7 (see D-001, D-002) applied on 2026-12-13 · GPT-6.3-Astra scope audit of 2026-12-13 · supervisors consulted: yes, 2026-12-07

## Decision
The taxonomy has five error groups and one group of negative controls. Each leaf is a mutation operator applied to the model, never to the text. Each leaf states when the error becomes visible on an instance; these conditions drive the instance profiles in D-003.

The classes are a testable subset of OptArgus's taxonomy (83 types, Table 11 of that paper), not a new taxonomy. The mapping is given below. What this record adds per class is the mutation operator on a parameterized model and the instance condition. The classes are fixed here before any validator is run.

## Error classes

| ID | Class | What the mutant does | Example in F1 / F2 | Visible on an instance when | Equivalent-mutant risk | Brief item | Li & Hai operator |
|---|---|---|---|---|---|---|---|
| A1 | Integrality dropped | Binary or integer variable made continuous | `y_j ∈ [0,1]` / `z_pt ∈ [0,1]` | The LP optimum is fractional and cheaper: positive fixed or setup costs, capacity not fully used | Equivalent where the relaxation is integral | Wrong variable domain | none |
| A2 | Integrality imposed | Continuous variable made integer | `x_ij` integer / `q_pt` integer | The true optimum is fractional: non-integer demand or capacity | Equivalent on all-integer data in F1 | Overly restrictive | none |
| A3 | Wrong bounds | Non-negativity or upper bound dropped | `y_j` general integer; `x_ij` free | A doubled facility is cheaper than a second one; negative flows reduce cost | Low | Wrong variable domain | none |
| B1 | Data constraint omitted | Demand, capacity or balance row deleted | (dem), capacity part of (cap), (bal) | The row binds at the optimum | Equivalent where the row never binds | Missing constraint | M2 |
| B2 | Linking constraint omitted | Indicator no longer controls the activity | F1: `y_j` removed from (cap) **and** (lnk) deleted together; F2: (set) deleted (guard: rule 5) | Fixed or setup costs are positive | None for the whole-coupling mutant; **equivalent** in F1 if only `y_j` is removed from (cap), because (lnk) stays active | Missing constraint | none (outside the slot vocabulary) |
| B3 | Spurious active constraint | Requirement added that the text does not state | Single sourcing forced in F1-base; `Σ_j y_j >= 2` | The true optimum violates the added rule | Low | Overly restrictive; unintended assumption | M9 covers inactive rows only |
| C1 | Direction reversed | `<=` and `>=` swapped | (cap), minimum throughput, cardinality | Almost always; often infeasible or unbounded | None | Wrong inequality direction | M1 |
| C2 | Parameter misbinding | Wrong parameter in a coefficient or right-hand side | (cap) uses `d` or `f` instead of `u`; cost matrix transposed | The swapped data differ | Equivalent on symmetric data | Wrong coefficient | M3, M6 |
| C3 | Index or aggregation error | Wrong index set, sum instead of for-all, off-by-one, missing boundary condition | (bal) with `inv_pt` on both sides; `I0_p` dropped; (cap) per item instead of summed | The optimal plan carries inventory; demand varies over time; `I0_p > 0`; items compete for capacity | Equivalent when `I0_p = 0` or data are stationary | Incorrect indexation | none |
| D1 | Implication reversed or two-way | `y_b <= y_a` or `y_a = y_b` instead of `y_a <= y_b` | F1-a | The optimum wants exactly one of the pair | Low | Invalid logical implication | none |
| D2 | Big-M too small | Constant below the valid bound | (set) with `d_pt`; (lnk)-style row with mean demand | The optimal activity exceeds the constant: high setup cost, concentrated demand | Equivalent when the constant covers all generated instances | Incorrect linearization; overly restrictive | none |
| D3 | Link mis-encoded | Indicator on the wrong side or wrong variable | `q_pt <= M (1 - z_pt)` | Almost always | None | Incorrect linearization | none |
| D4 | Wrong logical operator | "at most", "exactly", "at least" confused; exclusive vs. inclusive or | Cardinality as equality; `z_pt + z_rt = 1` | The optimum uses fewer than the limit | Equivalent when the limit binds | Invalid logical implication | none |
| E1 | Objective term missing | Fixed, setup or holding cost dropped | `Σ_j f_j y_j` removed | The term is positive at the optimum | None | Wrong objective term | M4 |
| E2 | Objective misbinding | One term uses the wrong parameter or unit | `h_p` applied to `q_pt` | Data are heterogeneous | Low | Wrong objective term | M7 |
| E3 | Sense flipped | min and max swapped | whole objective | Always; often unbounded | None | Wrong objective | M5 |

Li & Hai's operators M10 and M11 (hard-coded data) have no counterpart here because the interface of D-003 fixes how data enter the model.

## Mapping to OptArgus and ORSMT (added 2026-11-16)

| ID | OptArgus type (Table 11) | Same effect at code level (OptArgus family 4) | ORSMT edit operator (App. E) |
|---|---|---|---|
| A1 | 2.2.1 Relaxing a discrete variable into a continuous variable | 4.2.1 | Relax integrality |
| A2 | 2.2.2 Forcing a continuous variable to be discrete | 4.2.1 | none |
| A3 | 2.2.3 Wrong value range; 2.2.4 Wrong sign domain | 4.2.2 | none |
| B1 | 3.2.1 Missing balance, conservation or recursion constraints; 3.2.3 Missing capacity or coverage skeleton | 4.1.2 | Drop constraint |
| B2 | 2.4.3 Missing coupling between master and auxiliary variables; 2.4.1 Variable not taking effect; 3.5.3 Incomplete logical linearization | 4.4.1 | Drop constraint |
| B3 | 3.8.2 Constraint too strong | none | none |
| C1 | 3.7.1 Wrong inequality direction; 3.7.2 Swapped upper and lower bounds | none | Flip relation |
| C2 | 3.7.4 Misuse of threshold or boundary parameters | 4.1.4 | Perturb coefficient; tighten right-hand side |
| C3 | 3.6.1–3.6.4 Aggregation and index-coding errors; 3.2.4 Missing initial or terminal conditions; 3.7.3 Misplaced boundary conditions | 4.3.1–4.3.3 | none |
| D1 | 3.1.1 Wrong interpretation of the rule (closest; OptArgus ties its logic types to Big-M and linearization) | none | none |
| D2 | 3.5.2 Big-M too loose or too tight (the "too tight" half) | 4.4.3 | Tighten right-hand side (closest) |
| D3 | 3.5.1 Big-M direction error | none | none |
| D4 | 3.4.1 Replacing an equality with an inequality; 3.1.2 Wrong interpretation of quantifiers; 3.8.1 Constraint too weak | none | none |
| E1 | 1.2.1 Omission of a key objective term | none | none |
| E2 | 1.3.1 Coefficient misbinding; 1.3.4 Wrong unit or scale binding | 4.1.4 | Perturb coefficient |
| E3 | 1.1.1 Wrong optimization direction | 4.1.1 | none |

By my count the 16 classes cover 29 of OptArgus's 67 symbolic types. OptArgus places B2 under variables (role coupling), not under constraints.

**Where this taxonomy deliberately differs from OptArgus**
- *Formulation quality is not an error here.* OptArgus lists redundant variables (2.5.1), unbroken symmetry (2.5.2), unused sparsity (2.5.3) and an oversized Big-M (the "too loose" half of 3.5.2) as hallucination types. The thesis brief separates semantic correctness from formulation quality, so these are negative controls (N2, N5) and a validator that flags them as semantically wrong produces a false alarm.
- *Model and code are one artifact here.* OptArgus's implementation family (16 types) and ORSMT ask whether the code matches the written model. A candidate in this thesis is executable code only, so an implementation error appears as the class with the same effect (third column).

**OptArgus types outside the scope of D-003's families and interface:** objective substitution and soft/hard confusion (1.1.2–1.1.4), multi-objective and risk objectives (1.4.x), nonlinear objective terms (1.5.x), wrong variable object or missing dimension (2.1.x, which the fixed decision names turn into contract failures of V0), missing implicit business rules (3.3.x), scheduling-specific types (3.9.x, relevant only if F3 is built), and post-solve reporting (4.5.x).

**Controls in other papers.** ORSMT's preserving rewrites (scale a constraint, duplicate a constraint, reorder, rename, scale the objective) correspond to N5 and N4 and to trivial cases of N1. FLARE's negative pairs include cuts that hold on one instance but not on all, which is the situation of the demand-tightened constant in F2 (N3 in F2-base, D2 in F2-a).

**SemOPT's mutation operators (added 2026-12-06, full read).** SemOPT (arXiv 2609.37361, preprint) uses 10 mutation operators only to create negative training pairs for its reward model, not as test cases (Table 9, App. B.1). Mapped to our classes: Type Relax (A1), Bound Remove (A3), Sense Flip (E3), Coeff Noise (closest to E2), Term Drop (E1), Comparator Flip (C1), RHS Shift (closest to C2), Var Swap (C2), Index Mismatch (partial C3), Constraint Drop (B1). It has no operator for A2, B2, B3 or D1–D4, and no correct reformulations corresponding to N1–N5. The mapping is ours.

## Negative controls (correct models that must not be flagged as semantically wrong)

| ID | Control | Example | What it tests |
|---|---|---|---|
| N1 | Equivalent strong reformulation | Share variables in F1; cumulative form in F2 | Robustness to different variable definitions |
| N2 | Weak but correct | F1 without (lnk); loose valid constant in (set) | Whether validators confuse weakness with error |
| N3 | Optimality-preserving tightening | Demand-tightened constant in F2-base | Whether a validator wrongly requires equal feasible sets |
| N4 | Objective in another unit | Cost in cents | Decision-equivalent but different value; Li & Hai show uniform objective scaling is harmless (Prop. 6). Reported separately |
| N5 | Redundant inactive rows | Loose extra rows in F1 | Sensitivity to harmless additions |

Formulation quality is reported for N1 and N2 only: LP relaxation gap and branch-and-bound nodes relative to the reference. No strengthening method is built; that belongs to the sibling "improvement" thesis.

## Coverage of the brief's list
Missing constraints (B1, B2) · incorrect indexation (C3) · wrong variable domains (A1, A3) · invalid logical implications (D1, D4) · incorrect linearizations (D2, D3) · wrong objective terms (E1–E3) · infeasible or overly restrictive formulations (A2, B3, D2) · weak but correct formulations (N2).

## Rules for building mutants
1. One error per mutant. Second-order mutants are out of scope (Zadorojniy et al. Theorem 1 argues single mutations are the hardest to detect).
2. Each mutant is a named variant of the family's model builder, with the class ID and the changed constraint recorded in metadata.
3. A mutant enters the benchmark only after the oracle pool of D-003 separates it from the reference or it is documented as equivalent. Expect many mutants to be equivalent on a single instance: in ORSMT's edit study 15.2% of 12,831 edits, and 35.6% of the integrality relaxations, leave the model unchanged on the instance at hand (Table 43). A mutant is equivalent in this benchmark only if no instance of the pool separates it.
4. Operators are applied to every site where they make sense. Sites are listed in `benchmark/<family>/mutants.yaml` before running validators.
5. **Construction guard for F1's B2 (added 2026-12-13).** B2 mutates the *whole conceptual linking coupling*, not one row. In F1, removing `y_j` from (cap) alone leaves (lnk), `x_ij <= min(d_i, u_j) y_j`, active; (lnk) still forces `x_ij = 0` when `y_j = 0`, so that mutant is **equivalent** (it only weakens the LP relaxation, which is the control N2 of D-003, not an error). The B2 mutant for F1 therefore removes `y_j` from (cap) **and** deletes (lnk) together. The oracle pool must separate it from the reference (rule 3); a variant that does not is documented as equivalent. The analogous check for F2 is that deleting (set) removes the only row coupling `q_pt` to `z_pt`.
6. **Secondary error tags (added 2026-12-13, RT-7).** Mutants carry exactly one error (rule 1). Naturally occurring LLM-generated models may contain several: the label file gives one primary class and any number of secondary class tags (D-003). Detection per class uses the primary class; the count of multi-error candidates is reported.

## Open point
The instance conditions above are stated informally. Each needs a short written argument in the thesis. This is the next Fable task: a formal specification of F1 with its mutant catalogue.

## Red-team findings and resolution
| Point raised (by) | Accepted / rejected | Reason |
|---|---|---|
| **RT-2** (Gemini, via D-001): N3 and region-only flags | **accepted** (2026-12-13) | N3 stays a correct model under decision equivalence. Flags by S or W on N3 are region-only discrepancies in a separate column; N1–N5 false alarms are reported individually (D-005) |
| **RT-7** (Gemini, via D-002): multi-error natural outputs, V0 filter | **accepted** (2026-12-13) | Rule 6 (secondary tags); contract failures reported separately |
| Construction check of B2 in F1 (GPT-6.3-Astra audit, 13 Dec) | **accepted** (2026-12-13) | Rule 5: mutate (cap) and (lnk) together, otherwise the mutant is equivalent |
