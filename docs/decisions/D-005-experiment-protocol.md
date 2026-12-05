# D-005: Validators, baselines, metrics and statistics

- **Status:** proposed; to be frozen after the pilot, by Mon 28 Dec (tag `protocol-v1`; re-baselined 2026-12-05, was 7 Dec)
- **Date:** 2026-11-16
- **Decided by:** Umar (sign-off pending)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 (revised after the K1 check: probes S and W, validators V4-R and V6r, miss attribution) · red-team: not yet · supervisors consulted: not yet

## Populations under test
1. **Mutants** of the reference models, one error each, labeled by class (D-004).
2. **Negative controls**: reference models and correct reformulations N1–N5 (D-004).
3. **LLM-generated candidates**: 8 specifications × 3 generators × 5 samples, labeled as in D-003.

## Validators

| ID | Validator | What it needs | Check | Scope |
|---|---|---|---|---|
| V0 | Execution and contract | Nothing | Builds, solves to optimality within the time limit, decision expressions have the right index sets | MUST, baseline |
| V1 | Nominal objective | Reference optimal value | Objective equals the reference at one benchmark-like instance. This is the field's "execution accuracy" | MUST, baseline |
| V2 | Differential, random instances | Reference model | Solver status and optimal value agree on `N` instances from profile R | MUST |
| V3 | Differential, targeted instances | Reference model | Same check on `N` instances drawn round-robin from profiles P1–P7 | MUST |
| X | Cross-injection (add-on to V2, V3) | Reference model, decision expressions | The reference optimum must be feasible in the candidate at the same objective, and the candidate optimum feasible in the reference at the same objective | MUST |
| S | Separation probe (add-on to V2, V3) | The specification's requirements as linear rows over the decision names (the V5 checker in symbolic form) | For each requirement group, maximize its violation over the candidate's feasible set; for each binary decision, maximize its distance from 0 and 1. A positive optimum is a decision the candidate admits and the specification forbids | MUST |
| W | Witnesses (add-on to V2, V3) | Reference model, decision expressions | Reference optima under 5 random objective vectors are fixed in the candidate; it must stay feasible and return the same cost. Finds decisions the specification allows and the candidate forbids | MUST |
| V4 | Metamorphic relations | Roles of the data fields only | Relabeling invariance; uniform cost scaling; monotonicity in capacities and costs; LP relaxation bound; zero-demand value; adding or removing a dominated option | MUST |
| V4-R | Presence test by extreme scaling | Roles of the data fields only | ReLoop's rule (NeurIPS 2026 version, §3.3.2, App. E; confirmed 2026-12-06): scale one parameter by an extreme factor (capacity × 0.001, demand × 100, cost × 0.001, revenue × 100, other × 0.01); an objective change below 5% is a WARNING, 5–30% INFO, above 30% PASS; infeasibility after scaling counts as PASS for constraint-type (CPT) parameters and is skipped for objective-type (OPT) parameters; when \|z*\| < eps the absolute change is used. Flag on WARNING. Reported separately from V4 | SHOULD |
| V5 | Solution audit | Hand-written procedural checker per specification | On targeted instances the candidate optimum satisfies every stated requirement and its objective equals the recomputed cost | MUST |
| V6 | LLM critic | Specification text and candidate code | Verdict "faithful / not faithful" and the suspected component; majority of 5 samples | MUST |
| V6r | LLM critic with reference | Specification text, candidate code and the reference formulation | Verdict "valid reformulation of the reference / not"; majority of 5 samples. Exploratory | SHOULD |

COULD: an LLM-written checker for V5; ReLoop's public tool instead of the reimplemented rule; a critic that also sees a solved small instance; witnesses from a constructive heuristic instead of the reference; ORSMT's public checker on LP exports of a subset, as an exact per-instance comparison (half a day to try; drop if it does not run on F1-base).

*Not built (added 2026-12-05):* a structural comparison in the style of ORGEval. Its equivalence allows only renaming and permutation (§3.1), so by definition it flags every control N1–N5. ORSMT's structural criterion accepts 36.6% of equivalence-preserving pairs (Table 42). The thesis cites both rather than re-measuring a result that follows from the definition.

*Published prior for V4-R false alarms (added 2026-12-06):* in ReLoop's injected-defect study the rule flags 26.7% of intact code (64/240; 4.8% for CPT, 38.2% for OPT parameters), stable across shrink multipliers 10^-4 to 10^-2, at 99.2% recall on omission knockouts (App. I, Table 25). Omissions are the only defects tested there.

V4 follows the idea of Li & Hai's sound relations, V4-R the perturbation rule of ReLoop, V6 the idea of Opt-Verifier and OptArgus, and V6r the natural-language variant of FLARE. S and W answer the two inclusion questions that ORSMT decides with an SMT solver; here S uses the MILP solver and W uses sampling. All of these are **simplified stand-ins, not reproductions**, and the thesis must say so wherever results are compared.

### Why S and W (added 2026-11-16)
- Comparing optimal values sees an error only if it moves the optimum. ORSMT's edit study measures the gap on single instances: value comparison detects 55.7% of changed pairs, four sampled separating points 76.0% (Table 42).
- One direction is not enough. A check that only asks whether the candidate admits forbidden decisions misses every tightened right-hand side in ORSMT (Table 43). S covers loosening (omitted or weakened rows, relaxed binaries); W covers tightening (too-small constants, spurious rows, wrongly imposed integrality).
- S is exact for its direction up to solver tolerance, because all requirements of F1 and F2 are linear in the decisions. It needs one solve per requirement group: a selector variable picks the row whose violation is maximized. W is a sample: a candidate that passes W can still forbid allowed decisions.
- Neither sees objective errors. Those remain with the value comparison and the cost recomputation in X.
- W is expected to flag the control N3 (optimality-preserving tightening), which removes feasible but never-optimal decisions. S would likewise flag a correct model that leaves a binary decision continuous because integrality holds at every optimum. Both are reported as such: equal feasible sets are a stricter requirement than equal optimal decisions.

### Rule for V4
A relation is run on a specification variant only if a written validity argument exists for that variant. Plausible relations can be wrong:
- In F2, more initial inventory does not always lower cost, because inventory cannot be disposed of and incurs holding cost.
- In F1-b, lower demand does not always lower cost, because an open facility must ship a minimum quantity.

Any relation that flags a reference model on the oracle pool is removed and the removal is reported.

## Metrics
- **Detection rate** `DR(v, c, N)`: share of faulty candidates of class `c` flagged by validator `v` with `N` instances, for `N ∈ {1, 5, 10, 25}`.
- **Blind share**: share of faulty candidates that pass V0 and V1.
- **Miss attribution**: for each faulty candidate and instance where the value comparison passes, the miss is *exposed but value-blind* if X, S or W flags a difference, and *masked by the instance* otherwise. Because W is a sample, the masked share is an upper bound.
- **False alarms**: number of negative controls flagged, per validator and control type, reported as counts.
- **Precision and recall** on LLM-generated candidates.
- **Localization** (V5, V6): the named component equals the faulty one.
- **Cost**: solver calls, wall-clock time, LLM tokens and price.

## Statistics
- Unit of analysis: one candidate model. Results are stratified by family and variant. No claim is pooled beyond the families tested.
- Wilson 95% intervals for rates.
- Exact McNemar tests for paired comparisons on the same candidates.
- Pre-registered comparisons, Holm-corrected: (1) V3 vs. V2 at `N = 10` on candidates that pass V1; (2) V5 vs. V4 on classes B2 and D1–D4; (3) V6 vs. the best solver-grounded reference-free validator on detection; (4) the same pair on false alarms; (5) value comparison with X, S and W vs. value comparison alone at `N = 10` on candidates that pass V1. V4-R and V6r are reported descriptively.
- Seeds fixed; instance sets generated once, hashed and versioned; every run starts from a config file.

## Generators and critic
- Three generators: one frontier model, one mid-tier model, one small open-weight model. Exact model names and versions are logged at run time, because the line-up changes monthly.
- Temperature 0.7, five samples per specification, one prompt template, no worked example of the same family in the prompt.
- The critic comes from a different vendor than the frontier generator where possible. A frontier critic is run on a subset as a sensitivity check.

## Ablations (only those that answer a sub-question)
- Leave one profile out of the targeted suite: which profile reveals which class (SQ2).
- V2 and V3 with value comparison only, with X, and with X, S and W (SQ2).
- Critic with 1 vs. 5 samples (SQ4).

## Threats to validity

| Type | Threat | Mitigation |
|---|---|---|
| Internal | The ground-truth oracle uses the same mechanism as V2 and V3 | Oracle pool is at least 8 times larger than any validator budget; survivors are reviewed by hand; equivalent mutants are reported |
| Internal | Specifications, mutants and validators have one author | Operators and sites are fixed in D-004 before validators run; LLM-generated candidates are an independent population |
| Internal | A hand-written checker (V5) can share a misreading with the reference model | Checker is procedural, written from the text, and reviewed against the specification line by line |
| Internal | S and the V5 checker rest on the same requirement rows | Any flag by S on a reference model or on controls N1, N2, N5 is treated as a defect of the rows and fixed before the run |
| Construct | V4-R, V6r, S and W imitate published methods with simpler means | Named as stand-ins; parameters of V4-R are taken from the paper (confirmed against the NeurIPS 2026 PDF on 2026-12-06) and checked against its public code before use |
| Construct | "Faulty" is defined relative to the reference and the interface; N4 shows the definition is contract-dependent | N4 is reported separately |
| Construct | Detection is not diagnosis | Localization is reported only where a validator names a component |
| External | Two or three families, small instances, one modeling library, three generators at one point in time | Stated as limits; no general claim |
| External | Mutants may not represent real LLM errors | SQ1 compares class frequencies; results are reported for both populations |
| External | The interface removes data-binding errors | Stated as out of scope |

## Budget
- Solver: about 30,000 validator solves and 50,000 oracle solves of under one second each, plus about 70,000 small solves for S and W, which run at budgets up to 10 instances; a few hours on a laptop.
- Added effort from the K1 check: S about 1 day, W and V4-R about half a day each, V6r about half a day.
- LLM: generation of 120 candidates and about 1,300 critic calls, twice that with V6r; estimated below 80 EUR.
- LLM-generated code runs in a subprocess with a time limit and without network access.

## Cut order if behind schedule
F3 → V6r → V4-R → third generator → critic sensitivity check → ablations. V0–V4, X, S, W, the V5 checker and V6 on F1 and F2 are not cut.

## Kill criteria
- If V4 produces false alarms on reference models that cannot be traced to an invalid relation by Mon 28 Dec (was 7 Dec), restrict V4 to relabeling, cost scaling and the relaxation bound.
- If executing LLM-generated candidates fails for more than half of them for interface reasons, simplify the interface prompt before changing anything else.

## Red-team findings and resolution
| Point raised (by) | Accepted / rejected | Reason |
|---|---|---|
| | | |
