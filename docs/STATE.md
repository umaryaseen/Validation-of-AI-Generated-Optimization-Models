# STATE (updated 2026-12-13: supervisor sign-off recorded, D-001–D-004, D-006, D-007 accepted, MUST-only mode active)

**Phase:** 2, build. The 7 Dec meeting passed gate K4 and the supervisors signed off Q1–Q7 (`docs/meetings/2026-12-07-minutes.md`). **MUST-only mode is active since 13 Dec** (D-006).
**Fixed dates:** meeting **Mon 11 Jan 2027** (snapshot); **hard experiment freeze Fri 15 Jan**; full draft Sun 24 Jan; **hard submission Sun 31 Jan 2027**. Literature freeze Tue 15 Dec.
**Milestones (D-006):** G1 14–16 Dec (F1-base) · G2 21–22 Dec (F1/F2, X/S/W) · G3 Mon 28 Dec (pilot, `protocol-v1`) · **first labels of the 20% repeat sample by Fri 1 Jan** · G4 Mon 4 Jan (reproducible full run) · 15 Jan repeat labeling complete + freeze.
**Capacity (assumes 20 h/week, half in 22 Dec – 1 Jan; weekly hours still TODO to confirm):** about 47 h to G4, about 79 h to the freeze.
**Repository:** no implementation yet (`src/` and `tests/` are empty).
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
- [ ] F1-base for G1: reference model, interface, strengthened R and P1–P4, mutants (B2 per D-004 rule 5), V0–V2, oracle pool; `pytest` green; one command prints the detection table; then email the table (Q6)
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
- 2026-12-13 (GPT-6.3-Astra audit; repo lock by Claude Sonnet 5.5 in Claude Code): recorded the 7 Dec sign-off; accepted D-001–D-004, D-006, D-007; revised D-005; activated MUST-only mode; resolved RT-1 to RT-7; literature fixes and provisional competitors; context pack rebuilt. Not committed.
- 2026-12-06 (Gemini + Gemini Notebook; Opus 5.5): K1 closed, not fired; PDF verifications; Gemini red-team logged.
- 2026-12-05 (Opus 5.5): re-baselined the plan to 31 Jan; ORGEval read in full; 7 Dec brief.
- 2026-11-16 (Fable 5.2, Opus 5.5): decisions D-001–D-006, positioning map, K1 check, workflow setup.
