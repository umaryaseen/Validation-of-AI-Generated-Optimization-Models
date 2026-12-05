# D-006: Execution plan to submission on 31 January 2027

- **Status:** proposed (re-baselined 2026-12-05)
- **Date:** 2026-11-16; re-baselined 2026-12-05
- **Decided by:** Umar (sign-off pending)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 · D-001 to D-005 · K1 check of the same day · re-baseline of 2026-12-05 (Opus 5.5) against the fixed dates below and `docs/WORKFLOW.md` v3 §7

## Fixed dates (facts, given by Umar on 2026-12-05)

| Date | Event |
|---|---|
| Mon 7 Dec 2026 | Supervisor meeting, one of the last two or three: gate K4 (D-001) |
| Mon 11 Jan 2027 | Supervisor meeting: results snapshot |
| Sun 31 Jan 2027 | Hard submission deadline |

## Assumptions (replace with facts)
- About 20 hours per week for the thesis; 22 Dec to 1 Jan at half capacity.
- As of 5 Dec the repository holds no implementation (`src/` and `tests/` are empty), so the build starts on 8 Dec.
- **Capacity check.** At these rates the build-and-run window (8 Dec – 4 Jan) offers about 60 hours. The plan of 16 Nov gave the same deliverables about 80 hours (17 Nov – 14 Dec at 20 hours per week). Closing the gap needs about 27 hours per week in that window; otherwise MUST-only mode (below) is the realistic default from gate G1.
- Whether another meeting follows 11 Jan is open (question Q6 of the 7 Dec brief).

## Week by week
Windows and deliverables follow `docs/WORKFLOW.md` v3 §7 one to one. Every milestone of the plan of 16 Nov is kept. The build and run milestones move by three weeks, and two of those weeks fall in the holidays.

| Week | Dates | Deliverables | Definition of done / gate | Tools |
|---|---|---|---|---|
| 0 | Sat 5 – Mon 7 Dec | Re-baseline of this plan, `STATE.md` and the decision dates. ORGEval read in full. Meeting brief `docs/meetings/2026-12-07-positioning-note.md`. Red-team D-001 and D-002. Sync `WORKFLOW.md` and `dist/CONTEXT_PACK.md` via GitHub | **Mon 7 Dec meeting: gate K4.** Answers recorded in `docs/meetings/` and in D-001 and D-003 | Opus (re-baseline, brief); GPT-6 Sol Extra High and Gemini 4 Argon (red-team); ChatGPT (slides) |
| 1 | 8–14 Dec | ~~Close K1: read the camera-ready FLARE, the latest ReLoop and SemOPT in full; check the assisted-read numbers in Gemini Notebook.~~ *Done early on 6 Dec: K1 closed, not fired.* Fable adjudicates the red-team; accept or revise D-001 and D-002. Inspect FormulationBench (warehouse location) and RetailOpt-190, two hours each. Fable `S_family_spec` for F1. F1-base: reference model, interface, profiles R and P1–P4, first 10 mutants, V0–V2, oracle pool. Early K2 signal on F1-base (V1 and V2) | D-001 and D-002 accepted or revised; K1 closed. `pytest` green; one command prints the F1-base detection table. **Gate G1 (Mon 14 Dec)** | Fable (adjudication, F1 specification); Gemini Notebook; Claude Code on Pro and Codex (build, cross-review) |
| 2 | 15–21 Dec | Literature freeze (Tue 15 Dec). F1 variants F1-a to F1-c and negative controls, with FormulationBench controls where the problem matches. F2 base, variants F2-a to F2-c and negative controls. Profiles P5–P7, V3, cross-injection X, requirement rows with separation probe S and witnesses W. `mutants.yaml` for F1 and F2. 1–2 pages of thesis text (taxonomy, benchmark) | Every MUST mutant is separated by the oracle pool or documented as equivalent. D-003 and D-004 accepted. **Gate G2 (Mon 21 Dec)** | Claude Code; Codex as reviewer |
| 3 | 22–28 Dec (half capacity) | V4 with Fable validity notes; V5 procedural checkers. V4-R (ReLoop-style presence test); half a day to try ORSMT's checker on F1-base. Generation harness and 120 candidates (8 specifications × 3 generators × 5 samples). Pilot. 1–2 pages of thesis text (validators) | K2 and K3 checked. D-005 frozen as `protocol-v1`. **Gate G3 (Mon 28 Dec)** | Fable (V4 validity arguments); Claude Code; generator APIs |
| 4 | 29 Dec – 4 Jan (half capacity to 1 Jan) | V6 and V6r, critic sensitivity check. Hand labels for faulty LLM-generated candidates; 20% flagged for relabeling. Full run 1 and statistics scripts. F3 (single-machine scheduling with variants) only if G2 and G3 were met. COULD: RetailOpt-190 or OPT-Engine external check, LLM-written checker | Results table regenerates from raw outputs with one command. **Gate G4 (Mon 4 Jan)** | Claude Code; APIs (Batch API for V6 and V6r) |
| 5 | 5–11 Jan | Ablations (leave one profile out; value vs. X vs. X, S and W; critic with 1 vs. 5 samples). Analysis, failure analysis, scripted figures. Draft Methods, Experimental Setup, Related Work (from the positioning map) and Results. Supervisor deck from `STATE.md` and the results | Every figure has a script. **Mon 11 Jan meeting: results snapshot** | Opus on Pro (drafting from notes); Fable (examiner review of Methods) |
| 6–7 | 12–24 Jan | Feedback of 11 Jan worked in. Relabel the flagged 20%, at least two weeks after the first labels (D-003). Complete draft: Results, Introduction, Discussion, Limitations, Threats to Validity, Conclusion. Google Deep Review and Fable `X_examiner_review` on chapters | Full end-to-end draft reviewed by Sun 24 Jan | Opus or Sonnet on Pro; Deep Review; Fable |
| 8 | 25–31 Jan | Rewrite in own voice for the oral exam. Finalize Zotero and `docs/literature/refs.bib`, `docs/ai-use-log.md`, repo polish, Docker setup for reproducibility | **Sun 31 Jan: submission** | — |

## Gates and MUST-only mode (added 2026-12-05)
The gates put dates on the existing cut order. They remove no milestone.

| Gate | Date | Passed when | If missed |
|---|---|---|---|
| K4 | Mon 7 Dec | Supervisors accept the parameterized-model setting and the families | Revise D-003 before building further (D-001) |
| G1 | Mon 14 Dec | F1-base detection table from one command, `pytest` green; K1 closed (met early: closed 6 Dec, not fired) | Up to two working days late: drop F3 now. Later: MUST-only mode |
| G2 | Mon 21 Dec | All MUST mutants of F1 and F2 separated by the oracle pool or documented as equivalent; X, S and W run | MUST-only mode; fewer sites per operator, all 16 classes kept (risk 5) |
| G3 | Mon 28 Dec | Pilot done, K2 and K3 checked, `protocol-v1` tagged | MUST-only mode; V4 restricted to relabeling, cost scaling and the relaxation bound if validity notes are missing (D-005) |
| G4 | Mon 4 Jan | Full run 1 regenerates from raw outputs | No ablations; the 11 Jan snapshot shows what exists |
| Freeze | Fri 15 Jan | — | No new experiments after this date; only re-runs of existing scripts to fix bugs |

**MUST-only mode** cuts every SHOULD item at once, in the cut order of D-005: F3 → V6r → V4-R → third generator → critic sensitivity check → ablations. It keeps all 16 error classes, the negative controls and the size of the LLM-generated population.

*Proposal (needs sign-off; would amend D-005):* if the third generator is cut, samples per specification rise from 5 to 8. That gives 128 candidates from two generators instead of 80 and lowers the risk behind K3.

## Cut-lines
- **MUST** (the thesis fails without it): F1 and F2; mutants and negative controls; V0–V4, probes X, S and W, V5 checker, V6; LLM-generated candidates from at least two generators; the detectability matrix with false alarms and miss attribution.
- **SHOULD:** F3; third generator; V4-R (ReLoop-style presence test); V6r (critic with reference); negative controls from FormulationBench; ablations.
- **COULD:** LLM-written checker; ORSMT's checker as exact comparison on a subset; RetailOpt-190 archetype or OPT-Engine class as external check; demo interface.

The K1 check adds about 1.5 days to the MUST scope (S and W) and about 1 day to SHOULD (V4-R, V6r). It is paid for by F3, which stays first in the cut order.

If a week slips, drop SHOULD items in the order given in D-005. Do not shrink the negative controls or the LLM-generated population.

## Risk register

| # | Risk | Probability | Impact | Early warning | Mitigation |
|---|---|---|---|---|---|
| 1 | An unread or new paper covers the same slice | Low to medium (OptArgus, ORSMT, ORGEval, FLARE, ReLoop NeurIPS 2026 and SemOPT do not) | High | K1 closed 6 Dec (not fired); literature freeze 15 Dec; alerts on citations of Li & Hai, ReLoop, Opt-Verifier, OptArgus, ORSMT | Narrow to the instance method; reuse their benchmark |
| 2 | Supervisors want a different scope | Medium | High | Answers at the 7 Dec meeting (gate K4) | Decision questions in the brief; build only F1-base until the answers are in |
| 3 | Frontier models make almost no errors | Medium | Medium | Pilot by 28 Dec | Side-constraint variants, weaker generator, combined constraints |
| 4 | Targeted instances add little over random ones | Medium | Medium | Early signal on F1-base by 14 Dec; pilot by 28 Dec | Report as a negative result; shift weight to SQ3 and SQ4 |
| 5 | Mutant construction takes longer than planned | Medium | Medium | Fewer than 10 mutants by 14 Dec | Reduce sites per operator, keep all classes |
| 6 | An unsound relation or a wrong checker produces false results | Medium | High | False alarms on reference models | Rule for V4 in D-005; line-by-line checker review |
| 7 | Working-student hours and holidays cut capacity | High | High (was medium) | Hours logged per week; gates G1–G4 | About 27 hours per week from 8 Dec to 4 Jan, or MUST-only mode |
| 8 | Results cannot be explained in the oral exam | Low | High | Cannot explain a module without notes | No code is merged that Umar has not read and run |
| 9 | Feedback of 11 Jan asks for changes that cannot be absorbed by 31 Jan | Medium | Medium | Size of the requested changes on 11 Jan | Send Methods before 11 Jan; ask on 7 Dec for written feedback on the full draft around 20–24 Jan |

## Supervisor touchpoints
- **Mon 7 Dec:** positioning brief with decision questions (`docs/meetings/2026-12-07-positioning-note.md`); gate K4.
- **Mon 11 Jan:** results snapshot (detectability matrix for F1 and F2 with false alarms and miss attribution, first class frequencies of LLM-generated errors), failure analysis, open questions for the discussion chapter, draft Methods, Experimental Setup and Related Work.
- **Late January (to request on 7 Dec):** written feedback on the full draft, or a short call.

## Writing plan
- 15–21 Dec: 1–2 pages on taxonomy and benchmark, from D-003 and D-004.
- 22–28 Dec: 1–2 pages on the validators, from D-005.
- 5–11 Jan: Methods and Experimental Setup (protocol frozen by 28 Dec), Related Work from the positioning map, Results in draft.
- 12–24 Jan: Results, Introduction, Discussion, Limitations, Threats to Validity, Conclusion.
- 25–31 Jan: rewrite in own voice; references; AI-use log.
- Literature freeze on 15 Dec; after that only alerts on direct competitors.

## What changed against the first plan (WORKFLOW.md v1)
- The six decisions were drafted in one session instead of over three weeks, so implementation starts in week 1.
- Reading the unread competitor papers is now a dated task with a kill criterion.
- The plan names what is cut first.
- 16 Nov, after the K1 check: probes S and W are MUST; V4-R and V6r are SHOULD; two public datasets are inspected in week 1.
- **5 Dec, re-baseline.** Submission is fixed on Sun 31 Jan 2027 (before: assumed "not before February 2027"), with meetings on 7 Dec and 11 Jan. The repository shows no implementation by 5 Dec, so every build and run milestone moves by three weeks to match `WORKFLOW.md` v3 §7. The buffer before New Year is gone, and January's writing window shrinks to 12–31 Jan. Dated gates G1–G4, MUST-only mode and an experiment freeze on 15 Jan replace the buffer. The 20% relabeling moves to 12–24 Jan to keep D-003's two-week gap.
- **6 Dec.** K1 closed early, not fired: FLARE, ReLoop (NeurIPS 2026) and SemOPT read in full and verified in Gemini Notebook, together with the pre-slide checks of ORGEval, OptArgus and ORSMT. The K1 reading frees part of week 1 for the F1-base build; the red-team adjudication stays in week 1.
