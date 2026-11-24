# STATE (updated 2026-11-16, after the Fable decision session and the K1 check)

**Phase:** 1, Positioning and scoping. Decisions D-001 to D-006 are drafted (status: proposed).
**Target for year end:** scope frozen, benchmark and validators built, main experiment run, about 60–70% of chapters drafted.
**Official registration and submission dates:** TODO. **Weekly thesis hours:** TODO (plan assumes 20).

## Decisions

| ID | Decision | Status | Blocked by |
|---|---|---|---|
| D-001 | Contribution: class-wise detectability study on parameterized MILP models, with error-targeted test instances as the method. K1 not fired by OptArgus, ORSMT, FLARE, ReLoop v1 | proposed | red-team, rest of K1 reading, supervisors |
| D-002 | Main research question, SQ1–SQ5, hypotheses | proposed | D-001 |
| D-003 | Families F1 facility location, F2 lot sizing (F3 scheduling optional); own specifications; interface; ground truth | proposed | supervisors |
| D-004 | 16 error classes and 5 negative controls, mapped to OptArgus's 83 types and ORSMT's edit operators | proposed | supervisors |
| D-005 | Validators V0–V6, probes X, S, W, comparators V4-R and V6r, metrics, statistics | proposed, freeze on 7 Dec | pilot |
| D-006 | Plan to 31 Dec, cut-lines, risks | proposed | hours and dates |
| D-007 | Industry anchoring | open, low priority | supervisors |

## This week (17–23 Nov)
- [ ] Red-team D-001 and D-002 in GPT and Gemini (`docs/prompts/cross-model/redteam.md`), then have Fable adjudicate
- [x] Read in full: OptArgus, ORSMT (16 Nov; `docs/literature/notes/K1-check-2026-11-16.md`)
- [ ] Close K1: read the final FLARE paper, the latest ReLoop version and SemOPT in full; verify the assisted-read numbers in Gemini Notebook
- [ ] Two hours each: inspect FormulationBench (warehouse location formulations, license) and RetailOpt-190 (reference models, data schema)
- [ ] Send the positioning note to Rösel and Betz by 19 Nov (`docs/meetings/2026-11-17-positioning-note.md`)
- [ ] Push this repo to a private GitHub repository; connect Claude Code, Codex
- [ ] Build F1-base: reference model, interface, profiles R and P1–P4, 10 mutants, V0–V2, oracle
- [ ] Fill in submission date and weekly hours above

## Open questions
- Do the supervisors accept the parameterized-model setting and the two families?
- Answered 16 Nov: OptArgus and ORSMT do not report class-wise results for binary, linking or big-M structure (see the K1 check). Open: does the final FLARE paper or a later ReLoop version add detection rates per error type?
- Has OptArgus released its benchmark since v1? Check before the literature freeze on 15 Dec.
- Which three generator models (frontier, mid-tier, small open-weight) are used? Decide at the pilot.

## Unverified claims to check in Gemini Notebook
- FLARE and ReLoop v1: every number in the K1 check comes from an assisted read and must be checked against the PDF. FLARE's arXiv text and its NeurIPS 2026 listing give different dataset sizes and accuracies.
- Statements about TriVAL, VeriSimpl, SemOPT and EquivaMap rest on abstracts or summaries.
- OptArgus and ORSMT were read in full by Fable; spot-check five numbers each against the PDFs.

## Risks (full register in D-006)
- A competitor paper covers the same slice
- Supervisors want a different scope
- Frontier models make too few errors on the chosen families

## Last sessions
- 2026-11-16 evening (Fable 5.2): read OptArgus and ORSMT in full; assisted reads of FLARE and ReLoop v1; K1 not fired; D-001 to D-006 revised (claim 1 reworded, H2c, probes S and W, V4-R, V6r, taxonomy mapping).
- 2026-11-16 (Fable 5.2): read Li & Hai, Zadorojniy et al., Opt-Verifier, OPT-Engine in full; searched for work since August; wrote the positioning map, D-001 to D-006 and the supervisor note.
- 2026-11-16 (Opus 5.5): set up the workflow and context kit.
