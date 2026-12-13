# STATE (updated 2026-12-14: G2 build finalized, 134/134 runner checks pass (not committed); supervisor sign-off recorded, D-001–D-004, D-006, D-007 accepted, MUST-only mode active)

**Phase:** 2, build. The 7 Dec meeting passed gate K4 and the supervisors signed off Q1–Q7 (`docs/meetings/2026-12-07-minutes.md`). **MUST-only mode is active since 13 Dec** (D-006).
**Fixed dates:** meeting **Mon 11 Jan 2027** (snapshot); **hard experiment freeze Fri 15 Jan**; full draft Sun 24 Jan; **hard submission Sun 31 Jan 2027**. Literature freeze Tue 15 Dec.
**Milestones (D-006):** G1 14–16 Dec (F1-base) · G2 21–22 Dec (F1/F2, X/S/W) · G3 Mon 28 Dec (pilot, `protocol-v1`) · **first labels of the 20% repeat sample by Fri 1 Jan** · G4 Mon 4 Jan (reproducible full run) · 15 Jan repeat labeling complete + freeze.
**Capacity (assumes 20 h/week, half in 22 Dec – 1 Jan; weekly hours still TODO to confirm):** about 47 h to G4, about 79 h to the freeze.
**Repository:** G1 (F1-base) committed at `8c1b005`. **G2 built 13 Dec, not committed:** F1-base/a/b/c and F2-base/a/b/c, 106 mutants covering all 16 D-004 classes, controls N1–N5 (N3 on F2-base only), profiles P5–P7, V3, probes X/S/W, `configs/f1_f2_mutants.yaml`, `python -m experiments.run_mutants --config configs/f1_f2_mutants.yaml` (about 42 min on 8 CPUs, sandboxed; about 33 min with the reference cache). `pytest`: 431 tests green (240 fast in about 2–4 min; 191 `slow` sweep tests in about 18 min, `-m 'not slow'` skips them). Committed outputs: `results/{f1_base,mutants}/summary.{md,json}`; raw JSONL and caches gitignored.
**Supervisor reporting (Q6):** email results and draft chapters as soon as each piece exists (F1-base table after G1, etc.); log each send here. Sent so far: none.

## Decisions

| ID | Decision | Status |
|---|---|---|
| D-001 | Contribution: class-wise detectability study on parameterized MILP; error-targeted instances and instance budget (1–25) as the method; RT-1, 2, 3, 5 resolved | **accepted** 13 Dec |
| D-002 | Research question, SQ1–SQ5, hypotheses; RT-4, 6, 7 resolved; SQ4 comparator is V5 | **accepted** 13 Dec |
| D-003 | F1 + F2 MUST (F3 dropped); strengthened profile R; dev/oracle/eval pools by seed and hash; 128 candidates | **accepted** 13 Dec |
| D-004 | 16 error classes, N1–N5; B2 guard in F1 (mutate `cap` and `lnk` together); secondary tags | **accepted** 13 Dec |
| D-005 | Validators, solver outcomes, reporting columns, V5 vs. V6, replay | **proposed** until `protocol-v1` (pilot, by 28 Dec) |
| D-006 | Plan, MUST-only mode, revised milestones and capacity | **accepted** 13 Dec |
| D-007 | Industry anchoring: public and synthetic data only | **accepted** (closed 7 Dec) |

## Now (13–16 Dec)
- [x] Supervisor answers Q1–Q7 recorded; D-001–D-004, D-006, D-007 accepted; D-005 revised (13 Dec)
- [x] Positioning map §7 and matrix: 8 provisional competitors, Bench4Opt, SemOPT venue and OptArgus corrected (13 Dec)
- [ ] Review this diff, commit, push, sync `dist/CONTEXT_PACK.md`
- [ ] **Read Opt-Judger in full before 15 Dec** (very high overlap; K1 reopens if it meets the condition). Then ReplenishVerifier (F2) and Luo et al. (X/W context); abstract-check the other provisional papers
- [ ] Fable: `S_family_spec` for F1
- [x] F1-base for G1 (13 Dec, Claude Code): reference, sandboxed interface, R + P1–P4 + `nominal` (V1 only), pools disjoint by hash, 10 mutants (one per class) + N1/N2/N5, oracle (240), V0–V2 + V3 preview; all checks pass (0/240 false alarms on REF/N1/N2/N5; 10/10 mutants separated; B2 guard equivalent)
- [x] G1 fixes (13 Dec): own objective compared in addition to recomputed cost (E1 now separated on 240/240); integrality check in injection; V1 on `nominal` profile; summary.md/json; raw results gitignored
- [ ] Review the Sprint 1 diff and commit; then email the F1-base table (Q6)
- [ ] **Early K2 observation on F1-base, deferred to the full F1 + F2 evaluation at G3 (28 Dec).** V2@5 kills 40/40 faulty mutant × replicate pairs in both runs. Blind share: 3/40 = 7.5% with V1 on an R instance (K2 fired); 6/40 = 15.0% with V1 on `nominal` (does not fire), mainly because A2 is equivalent on integer `nominal` data (A2 ×4, A3 ×1, B3 ×1). The verdict depends on the V1 instance definition and on mutant difficulty (most mutants separate on >65% of oracle instances); decide at G3 between harder mutant sites and reporting K2 as a negative result (D-001)
- [ ] D-005 amendments (documented 13 Dec in D-005 "Amendments from the F1-base build"; confirm in `protocol-v1`): sixth outcome `PROVEN_UNBOUNDED`; own objective + recomputed cost both compared; injection = integrality within 1e-6, then min-distance ≤ 1e-6; V1 `nominal` profile
- [x] **G2 build (13 Dec, Claude Code), not committed.** Run `20261213T215928Z-5843ea30`: 106/106 mutants separated by the oracle pools (lowest share F1-b B1_min 5.2%), guards equivalent, 0 oracle false alarms and **0 strict false alarms** of V0–V3/X/S/W on REF/N1/N2/N4/N5 across all 8 specs; N3 region-only (W 80/80, X 2/80); F2-a D2_tight faulty (21.2%). Detection over all 424 mutant × replicate pairs: V1 78%, V2@1 85%, V2@5 96%, V2@10 97%; V2+XSW@1 96%, @5 100%. Miss attribution: of 1,488 value-passing probe instances, 1,082 were exposed but value-blind (S 857, W 416, X 80) and 406 masked. **Finalized 14 Dec:** the reference CPU check under parallel precompute now uses 1.5 s (`execution.reference_cpu_limit_s`; D-005 G2 amendment 7: solo reference solves stay < 1.0 s, F2-a `dev/P2/003` 0.63–0.68 s alone vs 1.039 s with 8 workers). Rerun `20261213T231257Z-a7f7676d` (cached references): exit 0, **134/134 checks pass**, all headline numbers identical to the first run. Probe columns in `summary.md` are labelled incremental (value-passing instances only). G1 property test `test_P4_feasible_concentrated` failed on Hypothesis seed 175703 (pre-existing, also on the committed G1 generator; rounding drops the last-period share to 37.8%); the test now uses a rounding-aware bound, the generator and G1 pools are unchanged
- [ ] D-005 G2 amendments to confirm in `protocol-v1` (D-005 "Amendments from the F1/F2 build"): integer polishing of optima (fixed an F2-base N1 oracle false alarm caused by integrality tolerance × big-M); probes only on value-passing instances; W cost check made precise; S details; cost stage of X/W without thin bands plus a no-presolve re-check (fixed a strict X/W false alarm on REF caused by HiGHS presolve); S rows implied by bounds are skipped; N3 scope
- [ ] K2 at G3: on F1 + F2 the early signal does not fire (blind share 24.1% F1, 19.7% F2; V2@5 93.1% / 98.1%)
- [ ] Inspect FormulationBench and RetailOpt-190 F6 (2 h each) only if time allows (Bench4Opt: no time allocated)

## Next
- 15 Dec literature freeze · 21–22 Dec G2 · 28 Dec G3, lock V6 rubric in `protocol-v1`, choose the two generators · 1 Jan first labels of the repeat sample · 4 Jan G4

## Open questions
- Weekly thesis hours (plan assumes 20).
- Which two generators? Decide at the pilot.
- Bench4Opt: record the repository URL and verify the CC BY 4.0 license text (reverses the 6 Dec "not public" check, per the 13 Dec audit).
- Has the ICLR 2027 version of OptArgus released its benchmark? SemOPT's EMNLP Findings 2026 proceedings entry: check.
- GPT red-team of D-001/D-002 (`docs/prompts/cross-model/redteam.md`) was never run; optional now that the Gemini points are adjudicated.
- Written feedback on the full draft around 20–24 Jan: not covered in the 7 Dec minutes; ask.

## Unverified (do not cite without checking)
- **All Oct–Dec 2026 competitors** (Opt-Judger, Constraint Coverage Guided Hidden Errors Exposure, SilentOR, TreasuryOpt, Neuro-Symbolic Verification and Refinement, ReplenishVerifier, Understanding Failure Patterns, VERAS) and the ICLR 2027 version of OptArgus: *provisional (abstract/reviews only; full PDF not verified)*. No IDs or URLs recorded.
- The 13 Dec audit's corrections (Bench4Opt public, SemOPT venue) come from the audit, not from a source checked in this repo.
- ReLoop App. I: detection on the 76 structural-tier mutants. TriVAL, VeriSimpl, EquivaMap: abstract only. D-004: the count of 29 of 67 OptArgus types is ours.

## Risks (register in D-006)
- Capacity: MUST-only mode is already active (risk 7)
- A competitor covers the same slice, notably Opt-Judger (risks 1 and 10)
- Frontier models make too few errors (risk 3, pilot by 28 Dec)
- Feedback of 11 Jan arrives late (risk 9; mitigated by incremental emails)

## Last sessions
- 2026-12-14 (Claude Opus 5.5, Claude Code): G2 finalization: CPU check 1.5 s under parallel load (D-005 am. 7), incremental probe labels, G1 P4 property-test fix; rerun 134/134, exit 0; context pack rebuilt. Not committed.
- 2026-12-13 (Claude Opus 5.5, Claude Code): Sprint 2 / G2 build (F1, F2, all 16 classes, N1–N5, P5–P7, V3, X/S/W, runner, 431 tests); three numerical fixes documented as D-005 amendments; full run done. Not committed.
- 2026-12-13 (Claude Opus 5.5, Claude Code): G1 fixes to F1-base (objective comparison, integrality in injection, `nominal` profile for V1, summaries, gitignore); D-005 amendments documented; K2 observation deferred to G3. Not committed.
- 2026-12-13 (Claude Opus 5.5, Claude Code): Sprint 1 F1-base build (package, tests, runner, first detection table); STATE and AI log updated. Not committed.
- 2026-12-13 (GPT-6.3-Astra audit; repo lock by Claude Sonnet 5.5 in Claude Code): recorded the 7 Dec sign-off; accepted D-001–D-004, D-006, D-007; revised D-005; activated MUST-only mode; resolved RT-1 to RT-7; literature fixes and provisional competitors; context pack rebuilt. Not committed.
- 2026-12-06 (Gemini + Gemini Notebook; Opus 5.5): K1 closed, not fired; PDF verifications; Gemini red-team logged.
- 2026-12-05 (Opus 5.5): re-baselined the plan to 31 Jan; ORGEval read in full; 7 Dec brief.
- 2026-11-16 (Fable 5.2, Opus 5.5): decisions D-001–D-006, positioning map, K1 check, workflow setup.
