# STATE (updated 2026-12-05: re-baseline to the 31 Jan submission, ORGEval read, brief for 7 Dec)

**Phase:** 1, positioning and scoping, ending. D-001 to D-006 are drafted (all proposed); the build starts on 8 Dec after gate K4.
**Fixed dates:** supervisor meetings **Mon 7 Dec 2026** (gate K4) and **Mon 11 Jan 2027** (results snapshot); **hard submission Sun 31 Jan 2027**. Literature freeze Tue 15 Dec. Gates G1–G4 on 14 Dec, 21 Dec, 28 Dec, 4 Jan; experiment freeze Fri 15 Jan (D-006).
**Weekly thesis hours:** TODO (plan assumes 20; 22 Dec – 1 Jan at half capacity). At 20 hours the build-and-run window 8 Dec – 4 Jan has about 60 hours against about 80 planned on 16 Nov: about 27 hours per week, or MUST-only mode.
**Repository:** no implementation yet (`src/` and `tests/` are empty).

## Decisions

| ID | Decision | Status | Blocked by |
|---|---|---|---|
| D-001 | Contribution: class-wise detectability study on parameterized MILP models, error-targeted test instances as the method. K1 not fired by OptArgus, ORSMT, ORGEval (full read), FLARE, ReLoop v1 (assisted read) | proposed | K4 on 7 Dec, red-team, K1 close by 14 Dec |
| D-002 | Main research question, SQ1–SQ5, hypotheses | proposed | D-001, red-team |
| D-003 | Families F1 and F2 (F3 SHOULD, gated by G2 and G3); interface; ground truth | proposed | K4 on 7 Dec |
| D-004 | 16 error classes and 5 negative controls, mapped to OptArgus and ORSMT | proposed | K4 on 7 Dec |
| D-005 | Validators, probes, comparators, metrics, statistics | proposed; freeze as `protocol-v1` by 28 Dec | pilot |
| D-006 | Plan to submission on 31 Jan; gates, MUST-only mode, cut-lines, risks (re-baselined 5 Dec) | proposed | weekly hours |
| D-007 | Industry anchoring | open; proposed to close on 7 Dec (brief, Q7) | supervisors |

## Now (5–7 Dec)
- [x] Re-baseline D-001 to D-006 and STATE to the fixed dates; align with `WORKFLOW.md` v3 §7 (5 Dec)
- [x] ORGEval read in full; positioning map, matrix row and note reconciled (5 Dec)
- [x] Meeting brief: **`docs/meetings/2026-12-07-positioning-note.md`** (5 Dec)
- [ ] Slides from the brief in ChatGPT. Attach the brief: `dist/CONTEXT_PACK.md` does not include `docs/meetings/`
- [ ] Red-team D-001 and D-002 (GPT-6 Sol Extra High, Gemini 4 Argon; `docs/prompts/cross-model/redteam.md`)
- [ ] Check the items below in Gemini Notebook, at least those used on the slides
- [ ] Review this session's diff, commit, push, Sync
- [ ] Mon 7 Dec: record the answers to Q1–Q7 in `docs/meetings/` and in D-001, D-003 and D-007

## Next (8–14 Dec, gate G1 on Mon 14 Dec)
- [ ] Close K1: camera-ready FLARE, latest ReLoop, SemOPT in full
- [ ] Fable: adjudicate the red-team (`A_adjudicate_redteam`); accept or revise D-001 and D-002
- [ ] Fable: `S_family_spec` for F1
- [ ] Inspect FormulationBench and RetailOpt-190 (2 hours each); check whether Bench4Opt is available
- [ ] F1-base: reference model, interface, profiles R and P1–P4, 10 mutants, V0–V2, oracle pool; `pytest` green; one command prints the detection table; early K2 signal

## Open questions
- Supervisor answers to Q1–Q7 of the brief: K4, families, correctness notion, reference balance, fallback, content of 11 Jan, D-007.
- Does the camera-ready FLARE or the latest ReLoop report detection per error type? (K1)
- Has OptArgus released its benchmark? Is Bench4Opt available? Check before the literature freeze on 15 Dec.
- Which generator models (frontier, mid-tier, small open-weight)? Decide at the pilot.

## Unverified claims to check in Gemini Notebook
- **ORGEval** (text read 5 Dec, figures not inspected): Bench4Opt size, 394 word problems (§4.1, §5) vs. 209 instances (§4); is 394 = 197 problems × 2 description styles, as our arithmetic on Table 3 suggests? Code or data release? Does Bench4Opt include parameterized reference code or only `.lp` instances (Fig. 5–6)? What do "feasibility consistency" and "solver consistency" in Table 2 measure?
- **OptArgus:** the solver role in the detector (App. F, p. 72); the D-004 count of 29 covered types is ours, not the paper's.
- **ORSMT:** is the "structural graph" criterion of Tables 41–42 an ORGEval implementation? (288 accepted = reorder + rename rewrites is our arithmetic.)
- **FLARE and ReLoop v1:** every number comes from an assisted read. FLARE's arXiv text and its NeurIPS listing differ (109 vs. 116 formulations; 100% vs. 96.9% and 99.3%).
- **TriVAL, VeriSimpl, SemOPT, EquivaMap:** abstract or summary only.
- Spot-checked against the PDF text on 5 Dec, no disagreement: OptArgus Tables 1–4, §5, App. B.3.1; ORSMT Tables 1, 3, 4, 40–43; Li & Hai §7.2, EC.3.

## Risks (full register in D-006)
- Capacity: the build window shrank to about four weeks, two at half capacity (risk 7)
- Supervisors want a different scope (risk 2, decided on 7 Dec)
- A competitor paper covers the same slice (risk 1, K1 by 14 Dec)
- Frontier models make too few errors (risk 3, pilot by 28 Dec)

## Last sessions
- 2026-12-05 (Opus 5.5): re-baselined the plan to the 31 Jan submission (D-006; dates in D-001, D-003, D-005; Fable opener and D5 prompt); read ORGEval in full from the PDF text and reconciled the positioning map, matrix and note; spot-checked OptArgus, ORSMT and Li & Hai against the PDF text; wrote the 7 Dec brief; removed the duplicated second copy of `WORKFLOW.md`.
- 2026-11-16 evening (Fable 5.2): read OptArgus and ORSMT in full; assisted reads of FLARE and ReLoop v1; K1 not fired; D-001 to D-006 revised (claim 1 reworded, H2c, probes S and W, V4-R, V6r, taxonomy mapping).
- 2026-11-16 (Fable 5.2): read Li & Hai, Zadorojniy et al., Opt-Verifier, OPT-Engine in full; searched for work since August; wrote the positioning map, D-001 to D-006 and the supervisor note.
- 2026-11-16 (Opus 5.5): set up the workflow and context kit.
