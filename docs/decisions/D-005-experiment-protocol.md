# D-005: Validators, baselines, metrics and statistics

- **Status:** proposed; to be frozen after the pilot, by Mon 28 Dec (tag `protocol-v1`; re-baselined 2026-12-05, was 7 Dec). **Stays `proposed` until the pilot freezes `protocol-v1`.** Revised 2026-12-13 for the MUST-only population, solver outcomes, reporting columns and the pre-selected V6 comparator; amended 2026-12-13 after the F1-base build (sixth outcome `PROVEN_UNBOUNDED`, comparison values, injection check, V1 `nominal` profile; see "Amendments from the F1-base build"); amended again 2026-12-13 after the F1/F2 build for G2 (integer polishing of optima, probe skip rule, W and S details, N3 scope, reference CPU check 1.5 s under parallel load; see "Amendments from the F1/F2 build"); the supervisors approved equal weight on reference-based and reference-free validators (Q4, 2026-12-07)
- **Date:** 2026-11-16; revised 2026-12-13
- **Decided by:** Umar (sign-off pending until `protocol-v1`)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 (revised after the K1 check: probes S and W, validators V4-R and V6r, miss attribution) · red-team: Gemini RT-1 to RT-7 adjudicated 2026-12-13 (D-001, D-002) · GPT-6.3-Astra scope audit of 2026-12-13 · supervisors consulted: yes, 2026-12-07

## Populations under test
1. **Mutants** of the reference models, one error each, labeled by class (D-004).
2. **Negative controls**: reference models and correct reformulations N1–N5 (D-004).
3. **LLM-generated candidates**: MUST-only fallback population (D-006): **8 specifications × 2 generators × 8 samples = 128 candidates**, labeled as in D-003. (Before 2026-12-13: 8 × 3 × 5 = 120.) Only V0-passing candidates enter the class frequencies of SQ1; V0 failures are counted and reported separately.

## Validators

| ID | Validator | What it needs | Check | Scope |
|---|---|---|---|---|
| V0 | Execution and contract | Nothing | Builds, solves to optimality within the time limit, decision expressions have the right index sets | MUST, baseline |
| V1 | Nominal objective | Reference optimal value | Objective equals the reference at one benchmark-like instance, drawn from the dedicated `nominal` profile (integer demands and capacities, total slack 1.3–1.6×, one cost scale), not from the strengthened profile R. This is the field's "execution accuracy" | MUST, baseline |
| V2 | Differential, random instances | Reference model | Solver status and optimal value agree on `N` instances from profile R | MUST |
| V3 | Differential, targeted instances | Reference model | Same check on `N` instances drawn round-robin from profiles P1–P7 | MUST |
| X | Cross-injection (add-on to V2, V3) | Reference model, decision expressions | The reference optimum must be feasible in the candidate at the same objective, and the candidate optimum feasible in the reference at the same objective | MUST |
| S | Separation probe (add-on to V2, V3) | The specification's requirements as linear rows over the decision names (the V5 checker in symbolic form) | For each requirement group, maximize its violation over the candidate's feasible set; for each binary decision, maximize its distance from 0 and 1. A positive optimum is a decision the candidate admits and the specification forbids | MUST |
| W | Witnesses (add-on to V2, V3) | Reference model, decision expressions | Reference optima under 5 random objective vectors are fixed in the candidate; it must stay feasible and return the same cost. Finds decisions the specification allows and the candidate forbids | MUST |
| V4 | Metamorphic relations (black-box or specification-light reference-free) | Roles of the data fields only | Relabeling invariance; uniform cost scaling; monotonicity in capacities and costs; LP relaxation bound; zero-demand value; adding or removing a dominated option | MUST |
| V4-R | Presence test by extreme scaling (**dropped in MUST-only mode**, D-006) | Roles of the data fields only | ReLoop's rule (NeurIPS 2026 version, §3.3.2, App. E; confirmed 2026-12-06): scale one parameter by an extreme factor (capacity × 0.001, demand × 100, cost × 0.001, revenue × 100, other × 0.01); an objective change below 5% is a WARNING, 5–30% INFO, above 30% PASS; infeasibility after scaling counts as PASS for constraint-type (CPT) parameters and is skipped for objective-type (OPT) parameters; when \|z*\| < eps the absolute change is used. Flag on WARNING. Reported separately from V4 | SHOULD; cut |
| V5 | Solution audit (reference-MILP-free, specification-grounded) | Hand-written procedural checker per specification; no reference linearization or big-M modeling | On targeted instances the candidate optimum satisfies every stated requirement and its objective equals the recomputed cost | MUST; **pre-registered comparator for V6** |
| V6 | LLM critic | Specification text and candidate code | Verdict "faithful / not faithful" and the suspected component; majority of 5 samples. System prompt and rubric locked in `protocol-v1` (see below) | MUST |
| V6r | LLM critic with reference | Specification text, candidate code and the reference formulation | Verdict "valid reformulation of the reference / not"; majority of 5 samples. Exploratory | SHOULD; **out of MUST-only mode**, the first stretch item, built only if ahead of gate G4 (D-006; RT-5) |

COULD: an LLM-written checker for V5; ReLoop's public tool instead of the reimplemented rule; a critic that also sees a solved small instance; witnesses from a constructive heuristic instead of the reference; ORSMT's public checker on LP exports of a subset, as an exact per-instance comparison (half a day to try; drop if it does not run on F1-base).

*Not built (added 2026-12-05):* a structural comparison in the style of ORGEval. Its equivalence allows only renaming and permutation (§3.1), so by definition it flags every control N1–N5. ORSMT's structural criterion accepts 36.6% of equivalence-preserving pairs (Table 42). The thesis cites both rather than re-measuring a result that follows from the definition.

*Published prior for V4-R false alarms (added 2026-12-06):* in ReLoop's injected-defect study the rule flags 26.7% of intact code (64/240; 4.8% for CPT, 38.2% for OPT parameters), stable across shrink multipliers 10^-4 to 10^-2, at 99.2% recall on omission knockouts (App. I, Table 25). Omissions are the only defects tested there.

**Two reference-free categories (RT-3, accepted 2026-12-13).** V4 is *black-box or specification-light*: it needs only the roles of the data fields. V5 (and the rows of S) are *reference-MILP-free and specification-grounded*: they need a hand-written encoding of the requirements, but no linearization or big-M modeling. The thesis reports them as two categories and states the authoring cost of V5 and S per specification.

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

## Solver outcomes and recorded quantities (added 2026-12-13)
Every solve ends in exactly one of six outcomes, stored per `(candidate, instance_id)` (`PROVEN_UNBOUNDED` added 2026-12-13):

| Outcome | Meaning |
|---|---|
| `CONTRACT_FAIL` | V0 failure: the candidate does not build, crashes, returns decision expressions with wrong index sets, or exceeds the sandbox limit. Counted and reported separately; excluded from class frequencies (SQ1, RT-7) |
| `PROVEN_INFEASIBLE` | The solver proves infeasibility |
| `PROVEN_UNBOUNDED` | The solver proves the objective unbounded (after a re-solve without presolve if HiGHS first reports "infeasible or unbounded"). A resolved outcome: a status mismatch with an optimal reference is a decision error, not an unresolved result |
| `OPTIMAL` | Optimal within the stated MIP gap and tolerances |
| `TIMEOUT` | Time limit reached without a proof |
| `NUMERICAL_UNCERTAIN` | Solver reports numerical trouble, or status and bounds are inconsistent within tolerance |

For every solve the log keeps the HiGHS dual bound, primal bound and incumbent, MIP gap, the time limit and the feasibility, integrality and gap tolerances. **The objective cost is also recomputed independently** from the returned decisions with the reference cost function and stored on every solve record.

**Comparison values (revised 2026-12-13).** When candidate and reference are both `OPTIMAL`, the value comparison (V1, V2, V3 and the oracle) requires *both*: (a) the candidate's own objective value, divided by its declared unit factor, equals the reference optimum; and (b) the recomputed cost of the candidate's optimal decisions equals the reference optimum. Both use `|a − b| ≤ max(1e-6, 1e-5 · max(|a|, |b|, 1))`. (a) catches objective errors that leave the optimal decisions unchanged: on F1-base, E1 (fixed cost dropped) has the reference's optimal cost on 37 of 240 oracle instances and is separated there only by (a). (b) catches decisions that are optimal only under a wrong objective. The recomputed cost is what X and V5 use. The unit factor is 1 unless the benchmark declares a unit change: for N4, and for LLM candidates that rescale the objective, it is recorded in the candidate's metadata, so a unit change alone is not a difference (N4 is still reported on its own row). *Before this revision the candidate's own objective was stored but never compared.*

**Injection (oracle; revised 2026-12-13).** If status and both values agree, the candidate's optimal decisions are injected into the reference model. (1) *Integrality*: every decision that is a binary or integer variable in the reference must have a candidate value within `1e-6` of an integer inside its bounds, i.e. of {0, 1} for binaries; otherwise the instance is separated without a solve. This check does not depend on HiGHS's own integrality tolerance. (2) *Minimum distance*: minimize `t` subject to the reference constraints and `|e_k − v_k| ≤ t · max(1, |v_k|)` for every decision expression `e_k` with candidate value `v_k`; the decisions are feasible in the reference iff `t* ≤ 1e-6`. This replaces fixing each decision within a tolerance band, for which HiGHS presolve reported false infeasibility on degenerate, capacity-binding solutions (seen on the reference itself, F1-base oracle instance R/039, during the build). The distance problem is feasible whenever the reference is.

`TIMEOUT` and `NUMERICAL_UNCERTAIN` are **unresolved**: they are never counted as a detection, as a pass or as a false alarm. They are reported as their own column, and detection rates are shown for resolved solves with the unresolved share stated next to them.

### Reporting columns (RT-2, accepted 2026-12-13)
Every results table keeps these apart, and never merges them:
1. **Raw alerts**: every flag raised by a validator.
2. **Confirmed decision errors**: alerts on candidates labeled faulty by the oracle pool (decision equivalence, D-003).
3. **Region-only discrepancies**: alerts by S or W on candidates separated only in feasible region, for example N3 (D-003). Neither detections nor false alarms.
4. **Formulation-quality metrics**: LP relaxation gap and node counts on N1 and N2. Not errors.
5. **Unresolved results**: `TIMEOUT`, `NUMERICAL_UNCERTAIN`.

False alarms on **N1, N2, N3, N4 and N5 are reported individually** (counts k/n), not as one pooled rate.

## Metrics
- **Detection rate** `DR(v, c, N)`: share of faulty candidates of class `c` flagged by validator `v` with `N` instances, for `N ∈ {1, 5, 10, 25}`. Targeted suites of size `N` are drawn round-robin from P1–P7 with a **rotated starting profile** (a fixed rotation per candidate or seed, not always P1), so that `N = 1` does not always mean P1 (RT-1). Instances come from the eval pool only; dev and oracle pools are separate by seed and hash (D-003).
- **Blind share**: share of faulty candidates that pass V0 and V1 on the `nominal` instance. V1 compares status, so it flags everything V0 flags on that instance; the implementation counts candidates not flagged by V1.
- **Miss attribution**: for each faulty candidate and instance where the value comparison passes, the miss is *exposed but value-blind* if X, S or W flags a difference, and *masked by the instance* otherwise. Because W is a sample, the masked share is an upper bound.
- **False alarms**: number of negative controls flagged, per validator and control type, reported as counts.
- **Precision and recall** on LLM-generated candidates.
- **Localization** (V5, V6): the named component equals the faulty one.
- **Cost**: solver calls, wall-clock time, LLM tokens and price.

## Statistics
- Unit of analysis: one candidate model. Results are stratified by family and variant. No claim is pooled beyond the families tested.
- **Inference scope (RT-4, accepted 2026-12-13).** Inferential tests run only on **pooled, pre-registered subsets**. Per-class cells (about 6–7 mutants per class; sparse LLM counts) report **exact counts k/n and descriptive rates with Wilson intervals, no p-values**; LLM counts are pooled to groups A–E (D-004) when n < 5. Mutants of one specification share the specification, template and reference, so they are **not independent**: every McNemar result is reported together with this dependence statement, and conclusions are limited to this benchmark.
- Wilson 95% intervals for rates.
- Exact McNemar tests for paired comparisons on the same candidates.
- Pre-registered comparisons, Holm-corrected: (1) V3 vs. V2 at `N = 10` on candidates that pass V1; (2) V5 vs. V4 on classes B2 and D1–D4; (3) **V6 vs. V5**, pre-selected here as the comparator (it replaces the earlier post-hoc "best solver-grounded reference-free validator", which would depend on the results), on detection; (4) the same pair on false alarms (per control N1–N5); (5) value comparison with X, S and W vs. value comparison alone at `N = 10` on candidates that pass V1. V4-R and V6r, if built, are reported descriptively. **H2c** is framed as three quantities: incremental detection of X, S and W over value comparison alone, the additional false alarms they raise (per control, with region-only flags in their own column), and their added solver cost.
- Seeds fixed; instance sets generated once, hashed and versioned; every run starts from a config file.

## Generators and critic
- **Two generators in MUST-only mode** (D-006): which two (frontier, mid-tier or small open-weight) is decided at the pilot, by Mon 28 Dec. The third generator is cut. Exact model names and versions are logged at run time, because the line-up changes monthly.
- Temperature 0.7, **eight samples per specification and generator** (was five with three generators; 128 candidates in total), one prompt template, no worked example of the same family in the prompt.
- The critic comes from a different vendor than the frontier generator where possible. The frontier-critic sensitivity check is cut in MUST-only mode.
- **V6 prompt rubric (RT-6, accepted 2026-12-13).** The exact system prompt and rubric are written, pre-registered in `protocol-v1` and locked before the full run; any later change is a new protocol version. The rubric defines a semantic error as a mismatch between the candidate and the stated requirements that changes the set of correct decisions or their cost, and states explicitly that **formulation weakness (N2) and objective rescaling or unit change (N4) are not semantic errors**. A V6 flag on N2 or N4 is a false alarm and is counted per control.

## Ablations (only those that answer a sub-question)
- **Kept in MUST-only mode:** V2 and V3 with value comparison only, with X, and with X, S and W (SQ2; it carries pre-registered comparison 5 and H2c).
- **Cut in MUST-only mode (non-essential; the classification is a 2026-12-13 judgment, revisit if ahead of G4):** leave one profile out of the targeted suite (SQ2); critic with 1 vs. 5 samples (SQ4).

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
- Added effort from the K1 check: S about 1 day, W about half a day; V4-R and V6r (about half a day each) are cut in MUST-only mode.
- LLM: generation of 128 candidates (2 generators × 8 samples × 8 specifications) and the V6 critic calls; the earlier estimate of about 1,300 critic calls and below 80 EUR was made for 120 candidates and a V6r run; **re-estimate at the pilot** (TODO).
- LLM-generated code runs in a subprocess with a time limit and without network access.

## Cut order if behind schedule
F3 → V6r → V4-R → third generator → critic sensitivity check → non-essential ablations. **All of these are already cut since 2026-12-13 (D-006, MUST-only mode active).** V0–V4, X, S, W, the V5 checker and V6 on F1 and F2 are not cut.

## Reproducibility and caching (added 2026-12-13)
- **Reference solutions are cached per `(spec, instance_id)`** (with solver version, tolerances and instance hash in the key), so a reference is solved once and reused by every validator and candidate.
- **Raw outputs are structured JSONL**: one record per solve (candidate, instance, outcome, bounds, incumbent, MIP gap, tolerances, recomputed cost, time) and one per LLM call (model name and version, prompt, full response, parameters, seed, token counts, timestamp).
- **Configs are versioned YAML** (instance generation, pools and seeds, solver settings, validators, generators, V6 prompt rubric); every run starts from a config and writes its config hash into its outputs.
- With these, every table and figure regenerates by **deterministic offline replay** from the cached references and the JSONL, with no solver and no LLM call (gate G4, D-006).

## Kill criteria
- If V4 produces false alarms on reference models that cannot be traced to an invalid relation by Mon 28 Dec (was 7 Dec), restrict V4 to relabeling, cost scaling and the relaxation bound.
- If executing LLM-generated candidates fails for more than half of them for interface reasons, simplify the interface prompt before changing anything else.

## Amendments from the F1-base build (2026-12-13; part of `protocol-v1` once frozen)
1. Sixth solver outcome `PROVEN_UNBOUNDED` (table above).
2. Value comparison uses both the candidate's own objective (unit-normalized) and the recomputed cost (above).
3. Injection: integrality within 1e-6, then minimum distance ≤ 1e-6 (above).
4. V1 runs on a dedicated `nominal` profile, one instance per replicate from the eval pool, disjoint by seed and hash. The oracle pool also contains `nominal` instances (40 of 240), so that ground truth covers every profile a validator sees. The D-003 profile table (R, P1–P7) is unchanged; `nominal` is a V1-only profile.

**Consequence to discuss at G3:** the early K2 signal depends on what "benchmark-like" means. With V1 on an R instance it fired (blind share 3/40 = 7.5%). With V1 on `nominal` it does not fire (6/40 = 15.0%), mainly because A2 (integral shipments) is equivalent on all 40 `nominal` oracle instances: with integer data, integer shipments are optimal anyway. Both runs: V2@5 = 40/40.

## Amendments from the F1/F2 build, gate G2 (2026-12-13; part of `protocol-v1` once frozen)
1. **Integer polishing of optima before decisions are read** (`solver.polish_integer_solution`, config `solver.polish_integers: true` in `configs/f1_f2_mutants.yaml`). After an OPTIMAL MIP solve of a candidate or the reference, every free integer variable is fixed to its rounded value and the remaining LP is re-solved; the polished values and objective are used if the LP is OPTIMAL and its objective agrees with the MIP objective within the MIP gap tolerances, otherwise the MIP values are kept and the record notes "polish rejected". *Why:* the full G2 oracle sweep without polishing gave one control false alarm: F2-base N1 (cumulative production form) on `F2-base/oracle/P1/029` returned `setup[p1,t5] = 5.4e-7` (inside HiGHS's integrality tolerance 1e-6) with `prod[p1,t5] = 0.0027`, admitted by the big-M `C_t / a_p` of about 9,000. The injection check (integrality, then distance ≤ 1e-6) correctly rejects that point in the reference, but the cause is the solver tolerance times the big-M, not the formulation. With polishing the candidate returns `setup = 0`, `prod = 0` at the reference objective. Symmetric: the same step runs on the reference. G1 is unchanged: `polish_integers` defaults to false and is left out of the solver fingerprint while false, so `configs/f1_base.yaml`, its cache keys and its results stay reproducible. *Effect on the mathematics:* none. The polished point is feasible for the same model with exactly integral values; only the point at which decisions are read changes. *Residual risk:* if a candidate's MIP optimum relies on such a trickle and the rounded point is worse beyond the gap tolerance, polishing is rejected and a strict false alarm can remain; the count of rejected polishes is in the raw records (`detail`).
2. **Probes skip instances already flagged by the value comparison** (`probes.only_on_value_pass: true`). X, S and W run on an eval instance only where the value comparison of V2/V3 passes; elsewhere they record `na` with detail `value_flagged`. The combined columns V2+X, V2+XSW, V3+X, V3+XSW and the miss attribution (which only concerns value-pass instances) are unchanged by this rule. The probe-only columns (`X@R`, `S@T`, ...) on faulty candidates therefore count *incremental* detections, not stand-alone detection rates; controls are unaffected because they pass the value comparison. Solver cost of the probes (H2c) is reported under this rule.
3. **W's cost check, made precise.** A witness (reference optimum under a random objective with coefficients `U(-1, 1) / max(1, bound)`, seeded by the instance hash and the witness index, polished) is injected into the candidate as in X (integrality, then minimum distance); if it is feasible, the candidate's own objective is minimized over the points within that distance, divided by the declared unit factor, and compared with the recomputed reference cost of the witness. A mismatch is a W `cost` flag, an injection failure a W `infeasible` flag. X does the same for the reference optimum (`r2c_*`) and checks the candidate optimum in the reference (`c2r_*`).
4. **S implementation details.** The box is `|e| ≤ 10 · max(1, bound)` per decision name; stage 1 selects the most violated row of a requirement group with a big-M selector MILP, stage 2 maximizes that row exactly and polishes the point (integer variables fixed to rounded values, LP re-solve); up to 2 retries with the row excluded when polishing removes the violation. A group flags at a scaled violation above 1e-5. Binary decisions that are not integer variables in the candidate form the group `integrality` (maximal distance from {0, 1}).
5. **Cost stage of X and W, and S rows implied by bounds (numerical robustness).** (a) The cost stage evaluates the candidate's own objective at an injected point that stage 1 has just found feasible. Originally it minimized over the thin band `t ≤ t* + 1e-6`. In the G2 test sweep HiGHS declared such bands infeasible or ended with an error although they contain the stage-1 point (on REF itself: F1-base `eval/P7/001` with capacity rows binding exactly, F2-a `eval/P7/000`), which produced one strict false alarm of X (`r2c_cost`) and W (`cost`) and several unresolved outcomes. Now every decision that is a single unfixed candidate variable is fixed at its stage-1 value (candidate-feasible and within the distance of the point; integer variables rounded) and its band rows are dropped; only decisions given as expressions keep the band. If the cost stage is still infeasible or numerically uncertain, it is re-solved once without presolve; if that fails, the outcome is *unresolved*. Infeasibility in the cost stage is never a flag, because it contradicts stage 1. The cost compared is therefore the candidate's objective at one candidate-feasible point within `t*` of the injected point (with the non-decision variables optimized), not the minimum over the band; the difference is bounded by the 1e-6 relative distance. (b) S: a single-term requirement row whose decision is a candidate variable with a bound that implies the row (for example `-prod ≤ 0` with `prod ≥ 0`) has violation ≤ 0 and is left out of the selector MILP. The check is exact, not a heuristic; a candidate that changes the domain (A3) keeps the row. This removed the S timeouts on the F2-a `domains` group (selector MILPs with one binary per bound row hit the 5 s limit, more often under 8 parallel workers).
6. **F2 N3 scope.** The demand-tightened big-M (`min(C_t / a_p, remaining demand)`) is a control (N3, optimality-preserving tightening) only on F2-base; on F2-a, where the minimum lot `L_p` can force production above the remaining demand, the same operator is the D2 mutant `D2_tight` and the oracle separates it.
7. **Reference CPU-time check in the parallel precompute: 1.5 s.** The design target stays: every reference solves in **< 1.0 s CPU when run alone** (D-003; `tests/test_g2_generators.py::test_reference_optimal_under_one_second` checks it on 3 seeds per profile and spec). The runner measures CPU time while 8 workers precompute all specifications in parallel; there the worst reference was 1.039 s (F2-a `dev/P2/003`, a dev-pool instance), which solves in 0.63–0.68 s CPU alone (three repeats, 6 B&B nodes plus the polishing LP). The runner check therefore uses `execution.reference_cpu_limit_s: 1.5` in `configs/f1_f2_mutants.yaml` to allow for contention between the workers. The G1 runner (`run_f1_base.py`) has no CPU-time check.

## Sprint 3A implementation notes (2026-12-14, provisional until `protocol-v1`)

- **V4 and V5 evaluation.** Use the same G2 eval pools, four rotated replicates and nested budgets of 1, 5, 10 and 25 on both R and T. Both share the polished candidate optimum. V4 runs its transformed solves and the cost-scale decision witness in the candidate worker. The [V4 applicability rules](../validators/v4_relations.md) cover the strictly positive F1 demand domain and the unavoidable holding costs from F2 initial stock. The G2 oracle summary supplies the labels used for scoring.
- **V5 outcomes.** Check the requirements on a concrete solution with the G2 integrality tolerance and objective-unit factor. Use the active Pyomo objective sense to detect a maximization that reports the correct cost of its chosen solution. Proven infeasibility or unboundedness supplies no optimal decision to audit and is recorded as a skip. The summary records those resolved cases without an audit flag. Solver timeouts and numerical uncertainty remain unresolved.
- **Execution.** Generated files undergo an AST pre-check. The worker starts with a fixed environment, denies Python networking, file writes and process launch, and has wall-clock and memory limits. The parent samples resident memory on macOS and if a resource limit is rejected. Registry module references are trusted benchmark inputs.

## Red-team findings and resolution
Gemini RT-1 to RT-7 were adjudicated on 2026-12-13 in D-001 and D-002. Their protocol consequences, which take effect when `protocol-v1` is frozen:

| Point | Accepted / rejected | Where it lands in this file |
|---|---|---|
| RT-1 circularity, weak R | **accepted** | Rotated starting profile (Metrics); eval pool separate from dev and oracle pools (D-003) |
| RT-2 N3 and region-only flags | **accepted** | Five reporting columns; N1–N5 individually |
| RT-3 two reference-free categories | **accepted** | V4 vs. V5 rows |
| RT-4 power and dependence | **accepted** | Inference scope (Statistics) |
| RT-5 FLARE-NL | **accepted** | V6r out of MUST-only mode |
| RT-6 prompt sensitivity | **accepted** | V6 prompt rubric locked in `protocol-v1` |
| RT-7 V0 filter | **accepted** | `CONTRACT_FAIL` outcome; SQ1 scoped to V0-passing models |
