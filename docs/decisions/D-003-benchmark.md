# D-003: Problem families, interface, benchmark sources and ground truth

- **Status:** accepted (depends on D-001, D-002; families approved 2026-12-07, Q2; refinements logged 2026-12-13)
- **Date:** 2026-11-16; accepted 2026-12-13
- **Decided by:** Umar; supervisors approved F1 and F2 as MUST and decision equivalence on 2026-12-07 (Q2, Q3; `docs/meetings/2026-12-07-minutes.md`)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 (benchmark options revised after the K1 check) · red-team: Gemini RT-1 and RT-2 (see D-001) applied here on 2026-12-13 · GPT-6.3-Astra scope audit of 2026-12-13 · supervisors consulted: yes, 2026-12-07

## Decision
1. **Candidates are parameterized models behind a fixed interface.** A specification is a natural-language description plus a data schema. A candidate is Python/Pyomo code with two functions:
   - `build_model(data: dict) -> pyomo.environ.ConcreteModel`
   - `decision_expressions(model) -> dict`, which maps the decision names fixed by the specification (for example `open[j]`, `ship[i,j]`) to Pyomo expressions over the model's variables

   The harness evaluates these expressions to read a solution and constrains them to inject one. A candidate may therefore use any internal variables, such as shares instead of quantities, and still be tested.
2. **Two families are MUST, a third is optional:** capacitated facility location (F1), capacitated lot sizing with setups (F2) are MUST; single-machine scheduling with disjunctive constraints (F3) only if time allows (Q2, 7 Dec). **F3 is dropped in MUST-only mode, active since 2026-12-13 (D-006).**
3. **Each family has a base specification and three side-constraint variants.** The variants carry the logical structure where LLMs err (OPT-Engine §5).
4. **We write our own specifications and reference models.** Public benchmarks are mostly single-instance word problems with documented label noise (Li & Hai §7.5), so they are a poor basis for instance-based testing.
5. **Solver:** HiGHS through Pyomo. Gurobi (academic license) only as a cross-check.

Why these families: they are named in the research agenda, they contain fixed charges, linking constraints, big-M constructions, time indices and logical side constraints, and small instances solve in under a second.

## F1: Capacitated facility location with side constraints

| Element | Definition |
|---|---|
| Sets | Customers `I`, candidate facilities `J` |
| Parameters | Demand `d_i > 0`; capacity `u_j > 0`; fixed cost `f_j >= 0`; unit shipping cost `c_ij >= 0` |
| Variables | `y_j ∈ {0,1}` facility open; `x_ij >= 0` quantity shipped from `j` to `i` |
| Objective | minimize `Σ_j f_j y_j + Σ_i Σ_j c_ij x_ij` |
| (dem) | `Σ_j x_ij = d_i` for all `i` |
| (cap) | `Σ_i x_ij <= u_j y_j` for all `j` |
| (lnk) | `x_ij <= min(d_i, u_j) y_j` for all `i, j`. Implied by (dem) and (cap) for binary `y`; included because it tightens the LP relaxation |
| Assumptions | Single period, single product, splitting demand across facilities allowed, `Σ_j u_j >= Σ_i d_i` |

| Variant | Added requirement | Added constraint |
|---|---|---|
| F1-a | Facility `a` may operate only if `b` operates, for pairs `(a,b) ∈ P` | `y_a <= y_b` |
| F1-b | At most `K` facilities; an open facility ships at least `m_j` | `Σ_j y_j <= K`; `Σ_i x_ij >= m_j y_j` |
| F1-c | Each customer is served by exactly one facility | `z_ij ∈ {0,1}`, `Σ_j z_ij = 1`, `Σ_i d_i z_ij <= u_j y_j`, cost `c_ij d_i z_ij` |

Correct reformulations used as negative controls: without (lnk) (weak but correct); share variables `w_ij = x_ij / d_i ∈ [0,1]`; extra loose rows `x_ij <= (Σ_i d_i) y_j`; objective expressed in another currency unit (decision-equivalent, different value).

## F2: Multi-item capacitated lot sizing with setups

| Element | Definition |
|---|---|
| Sets | Items `P`, periods `T = {1..n}` |
| Parameters | Demand `d_pt >= 0`; holding cost `h_p >= 0`; setup cost `s_p >= 0`; capacity use `a_p > 0`; capacity `C_t > 0`; initial inventory `I0_p >= 0` |
| Variables | `q_pt >= 0` production; `inv_pt >= 0` end-of-period inventory; `z_pt ∈ {0,1}` setup |
| Objective | minimize `Σ_p Σ_t (s_p z_pt + h_p inv_pt)` |
| (bal) | `inv_{p,t-1} + q_pt - d_pt = inv_pt` for all `p, t`, with `inv_{p,0} = I0_p` |
| (cap) | `Σ_p a_p q_pt <= C_t` for all `t` |
| (set) | `q_pt <= (C_t / a_p) z_pt` for all `p, t` |
| Assumptions | No backlogging, no production cost, no setup carry-over, instances generated so that cumulative capacity covers cumulative net demand |

| Variant | Added requirement | Added constraint |
|---|---|---|
| F2-a | Minimum lot size `L_p` when an item is produced | `q_pt >= L_p z_pt` |
| F2-b | Items `p` and `r` cannot be set up in the same period, for pairs in `Q` | `z_pt + z_rt <= 1` |
| F2-c | At most `S` setups per period | `Σ_p z_pt <= S` |

Correct reformulations used as negative controls: loose valid constant `max_t C_t / a_p` in (set) (weak but correct); inventory variables eliminated through cumulative production constraints; demand-tightened constant `min(C_t/a_p, Σ_{τ>=t} d_pτ)` in (set).

**Note on the demand-tightened constant.** It preserves the optimal value in F2-base but removes feasible solutions that overproduce. In F2-a it is invalid: with a minimum lot above the remaining demand it can make a feasible problem infeasible. It is therefore a negative control only for F2-base, a test of validators that demand feasible-set equality, and a realistic big-M error in F2-a.

## F3 (optional; dropped in MUST-only mode): Single-machine scheduling with release dates
Jobs with processing time `p_j`, release date `r_j`, weight `w_j`. Variables: start `S_j >= r_j`, order `δ_jk ∈ {0,1}` for `j < k`. Minimize `Σ_j w_j (S_j + p_j)`. Disjunctive pair `S_j + p_j <= S_k + M(1 - δ_jk)` and `S_k + p_k <= S_j + M δ_jk` with `M = max_j r_j + Σ_j p_j`. Variants add precedence pairs and a "not adjacent to" rule. Full table to be written only if F1 and F2 pass gate G2 (Mon 21 Dec) and the pilot passes gate G3 (Mon 28 Dec); F3 is then built in 29 Dec – 4 Jan (D-006). *(Re-baselined 2026-12-05; was 30 Nov.)*

## Instance generators

| Profile | Data characteristics | Error classes it targets (D-004) |
|---|---|---|
| R (baseline) | **Broad realistic draws** (strengthened 2026-12-13, RT-1): wide ranges of magnitudes, including heterogeneous and asymmetric data, fractional values and tight-capacity instances, with no class-specific design. R must not be a round-number strawman: it is the fair random baseline against which the targeted profiles are measured | none in particular |
| P1 | Heterogeneous, asymmetric data; `|I| ≠ |J|`, `|P| ≠ |T|` | misbinding, indexing |
| P2 | Tight capacity (total capacity 1.05–1.2 × demand) | omitted or reversed capacity rows, over-restriction |
| P3 | High fixed or setup cost relative to variable cost, capacity well above typical load | relaxed integrality, linking errors |
| P4 | Concentrated demand: one dominant customer or one peak period | big-M too small |
| P5 | Non-stationary demand, non-zero initial inventory | off-by-one and boundary errors |
| P6 | Cost asymmetry inside implication and incompatibility pairs; cardinality limit binding and non-binding | implication and cardinality errors |
| P7 | Boundary values: zero demand, zero fixed cost, fractional data | wrongly imposed integrality, sign and bound errors |

**Pool separation (accepted 2026-12-13, RT-1).** Three instance pools are kept strictly apart by seed range and by instance hash: a *dev* pool (used while building and debugging validators, profiles and mutants), the *oracle* pool (ground truth, below) and the *eval* pool (instances that validators see in the reported runs). No instance hash may appear in two pools; a test in `tests/` checks this. Each instance is stored with its pool, seed, profile and hash. For targeted suites of budget N the starting profile is rotated over P1–P7 (D-005), so N = 1 is not always P1.

Sizes: F1 with 3–6 facilities and 4–10 customers; F2 with 2–3 items and 4–8 periods; F3 with up to 7 jobs. Target solve time under one second. Generators are Hypothesis strategies with fixed seeds, so a failing instance can be shrunk to a small counterexample.

## Ground truth
- A candidate is **faulty** if at least one instance in the oracle pool (at least 200 instances per specification, all profiles plus random) separates it from the reference by solver status, optimal value, or feasibility of its optimal decisions in the reference.
- Mutants that survive the oracle pool are argued equivalent by hand or the pool is extended. Equivalent mutants are reported and excluded from detection rates.
- **Correctness notion (added 2026-11-16).** The rule above is decision equivalence: a candidate is correct if on every instance it returns the reference's status and optimal value and its optimal decisions are feasible in the reference. Equality of the feasible regions is stricter; ORSMT decides it per instance. A candidate that the probes S or W of D-005 separate from the reference somewhere in the pool, but that the rule above never separates, is labeled *region-different only*. Such candidates are reported separately and count neither as detections nor as false alarms. The control N3 belongs here by construction. *(Approved 2026-12-07, Q3; RT-2 accepted 2026-12-13.)* Region-only discrepancies are a **separate column** in every table, next to raw alerts, confirmed decision errors, formulation-quality metrics (N1, N2) and unresolved solver outcomes (D-005). They are not hidden false alarms. Formulation weakness or speed is quality, not an error.
- LLM-generated candidates that survive are read by hand and labeled "correct, no counterexample found".
- Faulty LLM-generated candidates get one **primary** root-cause class from D-004. Naturally occurring LLM outputs often contain several errors: every further error gets a **secondary error tag** (class ID, recorded in the label file; RT-7). Detection per class is computed on the primary class, and the number of multi-error candidates is reported. Single rater; 20% are relabeled after two weeks to estimate consistency. In the compressed schedule (D-006) the first labels of this sample are completed by 1 Jan, the relabeling by 15 Jan.

## Size and effort

| Item | Count |
|---|---|
| Specifications | 8 MUST (2 families × 4), 12 with F3 |
| Mutants | about 12–18 per specification, about 110 for the MUST scope |
| Negative controls | about 4 per specification, about 32 |
| LLM-generated candidates | MUST-only mode (D-006): 8 specifications × 2 generators × 8 samples = **128** (was 8 × 3 × 5 = 120) |
| Labeling effort | about 8–10 hours |

## Options considered

| Option | Why not chosen |
|---|---|
| Public benchmarks (NL4Opt, IndustryOR, NLP4LP, MAMO) | One instance per problem; label noise; few models with linking or big-M structure; NLP4LP is CC BY-NC-SA |
| OPT-Engine generators | Good design and released code, but its MIP classes are not our families. COULD: one of its classes as an external check |
| OptArgus benchmark | Not usable. Code, data and benchmark are not released in v1 of the paper (§5), and the 484 seeds are word problems from IndustryOR, MAMO, NL4Opt and ReSocratic with one instance each (App. B.2.1) |
| FLARE FormulationBench | SHOULD: public dataset of 20 problems, 109 formulations and 89 pairs (63 positive, 26 negative), evaluated on a 54-pair NP-hard subset across 16 problems (§6.1), including capacitated warehouse location (full PDF verified 2026-12-06; packages `milp-flare`, `formulation-bench`; code at `https://github.com/henryrobbins/flare`). Take additional negative controls for F1 from it where the problem matches; check the license and the exact formulation first. Not a replacement: it has 26 negative pairs and no semantic error classes |
| ReLoop RetailOpt-190 | COULD: public set of 38 retail-inventory archetypes × 5 numerical variants = 190 instances (`https://github.com/junbolian/ReLoop`; NeurIPS 2026 version, full PDF verified 2026-12-06). *Correction of 6 Dec:* families F1–F5 and F7–F8 are LPs; only F6 (Discrete Logistics, 4 archetypes, 20 instances) has binary triggers, big-M (M = 10^6 for minimum order quantity and fixed order cost) and integer pack sizes (App. A.6; App. F.1, Table 21), and it uses a 60 s time limit and 10^-2 tolerance (App. D.2, Tables 18–19; App. F.1, Table 21). Only F6 is close to F2. Two hours to inspect the repository: if an archetype has a reference model and a data schema that fit the interface, use it as an external check for F2. No class-labeled faulty models, so not a replacement |
| ORSMT checker | COULD: exact comparison of LP exports on single instances, to calibrate the ground truth on a subset (D-005) |
| ORGEval Bench4Opt (added 2026-12-05; corrected 2026-12-13) | **Publicly available (394 rows, CC BY 4.0) — noted for literature accuracy, no integration time allocated.** The 6 Dec statement "not publicly released" is superseded by the 13 Dec audit (official repository and 394-row dataset; URL and license text not yet recorded in the repo, TODO verify before citing); paper presented as an ICML 2026 workshop poster. Model–data separated word problems (394 per §4.1 and §5; §4 says 209 LP/MILP instances) with a description, a parameter file and a reference `.lp` (§4.1), including a capacitated facility location class (Table 4). Not a replacement: no class-labeled faulty models and no negative controls, and the text does not show whether a parameterized reference builder is included. Because it is available, its facility location reference could cross-check F1-base, but no time is allocated (COULD, displaced by MUST items) |

## Consequences
- Data-binding and data-extraction errors are out of scope because the interface fixes the data schema.
- Specifications and mutants are written by the person who builds the validators. D-004 fixes the operators before any validator is run, and LLM-generated models are the second, independent population.
- LLM-generated code is executed, so candidates run in a subprocess with a time limit and no network access.

## Kill criteria
- By Mon 14 Dec for F1 (gate G1; F1-base first) and Mon 21–22 Dec for F2 (gate G2; was 30 Nov): if an instance class regularly needs more than 5 seconds in HiGHS, shrink sizes before adding profiles.
- At the pilot, by Mon 28 Dec (was 7 Dec): if the three generators make almost no errors on a family, add variants with two combined side constraints before adding a family.

## Red-team findings and resolution
| Point raised (by) | Accepted / rejected | Reason |
|---|---|---|
| **RT-1** (Gemini, via D-001): baseline R is a weak round-number strawman; same author designs mutants, profiles and R | **accepted** (2026-12-13) | R strengthened to broad realistic draws incl. heterogeneous, fractional and tight instances; strict seed/hash separation of dev, oracle and eval pools; rotation of the starting profile (D-005) |
| **RT-2** (Gemini, via D-001): region-only labels risk looking like hidden false alarms | **accepted** (2026-12-13) | Region-different-only candidates are a separate, explicit column; see Ground truth |
| **RT-7** (Gemini, via D-002): fixed interface filters data-binding errors | **accepted** (2026-12-13) | Stated as out of scope; V0 contract failures reported separately; secondary error tags for multi-error LLM outputs |
