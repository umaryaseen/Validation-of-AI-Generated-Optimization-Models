# D-006: Execution plan to submission on 31 January 2027

- **Status:** accepted (2026-12-13). **MUST-only mode active from 2026-12-13.** Re-baselined 2026-12-05; revised 2026-12-13
- **Date:** 2026-11-16; re-baselined 2026-12-05; accepted and revised 2026-12-13
- **Decided by:** Umar; supervisors approved the MUST-only backup plan, the dated gates and the hard experiment freeze on Fri 15 Jan 2027 on 2026-12-07 (Q5), and asked for incremental results by email (Q6; `docs/meetings/2026-12-07-minutes.md`)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 · D-001 to D-005 · K1 check of the same day · re-baseline of 2026-12-05 (Opus 5.5) against the fixed dates below and `docs/WORKFLOW.md` v3 §7 · GPT-6.3-Astra scope audit and this repo lock of 2026-12-13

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

## MUST-only mode: active from 2026-12-13
**Dropped:** F3 (scheduling), V6r (critic with reference), V4-R (ReLoop-style presence test), the third generator, the critic sensitivity check, and non-essential ablations (leave-one-profile-out; critic with 1 vs. 5 samples; D-005).
**Retained:** all 16 error classes (D-004), the negative controls N1–N5 reported individually, validators V0–V6 with the probes X, S and W, and the full LLM-generated population: **8 specifications × 2 generators × 8 samples = 128 candidates** (D-005; this adopts the proposal of 5 Dec). The essential ablation (value vs. X vs. X, S and W) stays.

**Capacity (revised 2026-12-13, at 20 hours per week with half capacity from 22 Dec to 1 Jan):** about **47 hours to Mon 4 Jan** (gate G4) and about **79 hours to Fri 15 Jan** (experiment freeze). This replaces the 60-hour figure of 5 Dec, which counted from 8 Dec. The weekly hours remain an assumption (TODO: confirm).

### Revised milestones (2026-12-13; supersede the dates in the week table below where they differ)

| Date | Milestone | Gate |
|---|---|---|
| 14–16 Dec | F1-base: reference model, interface, profiles R (strengthened) and P1–P4, first mutants, V0–V2, oracle pool; one command prints the detection table; `pytest` green | **G1** |
| Tue 15 Dec | Literature freeze. Before it: read Opt-Judger in full and check the other provisional papers of `positioning_map.md` §7 | — |
| 21–22 Dec | F1 and F2 complete with variants, mutants, controls; X, S and W run; every MUST mutant separated by the oracle pool or documented as equivalent | **G2** |
| Mon 28 Dec | Pilot done; K2 and K3 checked; V4 validity notes; V5 checkers; V6 prompt rubric written; `protocol-v1` frozen and tagged | **G3** |
| **Fri 1 Jan** | **First labels completed for the 20% repeat-labeling sample** (so the two-week gap of D-003 ends on 15 Jan) | — |
| Mon 4 Jan | Reproducible full run: every table regenerates from cached references and JSONL by offline replay (D-005) | **G4** |
| Mon 11 Jan | Supervisor snapshot (results, draft chapters) | meeting |
| **Fri 15 Jan** | **Repeat labeling complete and hard experiment freeze**: no new experiments; only re-runs of existing scripts to fix bugs | **Freeze** |
| Sun 24 Jan | Full draft | — |
| Sun 31 Jan | Submission | — |

**Incremental handoffs to the supervisors (Q6, 7 Dec).** They expect experiment results and draft chapters by email as soon as each piece is implemented, not only on 11 Jan. Planned sends, each a short email with the artifact attached or linked: F1-base detection table after G1; F1 and F2 benchmark and taxonomy text after G2; validators text and pilot outcome after G3; first full-run tables after G4. Each send is logged in `docs/STATE.md`. The 11 Jan meeting then reviews what was already sent.

## Week by week (re-baseline of 5 Dec; superseded in part by the revised milestones above)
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
| G1 | 14–16 Dec | F1-base detection table from one command, `pytest` green; K1 closed (met early: closed 6 Dec, not fired) | F3 is already dropped (MUST-only mode, 13 Dec). Later than 16 Dec: fewer sites per operator, escalate in the next email |
| G2 | 21–22 Dec | All MUST mutants of F1 and F2 separated by the oracle pool or documented as equivalent; X, S and W run | Fewer sites per operator, all 16 classes kept (risk 5) |
| G3 | Mon 28 Dec | Pilot done, K2 and K3 checked, `protocol-v1` tagged (including the locked V6 rubric) | V4 restricted to relabeling, cost scaling and the relaxation bound if validity notes are missing (D-005) |
| G4 | Mon 4 Jan | Full run 1 regenerates from raw outputs by offline replay | No ablations; the 11 Jan snapshot shows what exists |
| Freeze | Fri 15 Jan | Repeat labeling complete (first labels done by 1 Jan) | No new experiments after this date; only re-runs of existing scripts to fix bugs |

**MUST-only mode** applies the cut order of D-005 in one step: F3 → V6r → V4-R → third generator → critic sensitivity check → non-essential ablations. It keeps all 16 error classes, the negative controls and the size of the LLM-generated population. **Active since 2026-12-13** (see the section above). *(The proposal of 5 Dec to raise samples from 5 to 8 when the third generator is cut is adopted: 128 candidates from two generators instead of 80; it lowers the risk behind K3.)*

## Cut-lines
- **MUST** (the thesis fails without it): F1 and F2; mutants and negative controls; V0–V4, probes X, S and W, V5 checker, V6; LLM-generated candidates from at least two generators; the detectability matrix with false alarms and miss attribution.
- **SHOULD (cut in MUST-only mode, in this order):** F3; V6r (first stretch item, only if ahead of G4); V4-R; third generator; critic sensitivity check; non-essential ablations. Negative controls from FormulationBench: not scheduled; use one only where it matches F1 exactly and costs no extra time.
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
| 7 | Working-student hours and holidays cut capacity | High | High (was medium) | Hours logged per week; gates G1–G4 | **MUST-only mode is active** (13 Dec); about 47 hours to 4 Jan and about 79 hours to the 15 Jan freeze at 20 hours per week |
| 8 | Results cannot be explained in the oral exam | Low | High | Cannot explain a module without notes | No code is merged that Umar has not read and run |
| 9 | Feedback of 11 Jan asks for changes that cannot be absorbed by 31 Jan | Medium | Medium | Size of the requested changes on 11 Jan | Incremental emails from G1 on (Q6), so feedback arrives early; send Methods before 11 Jan; ask for written feedback on the full draft around 20–24 Jan |
| 10 | A newly surfaced competitor (Oct–Dec 2026, provisional) covers the slice, notably Opt-Judger | Low to medium | High | Reading Opt-Judger before 15 Dec | Read it in full before the literature freeze; if it meets K1, reopen D-001 and narrow to claim 3 |

## Supervisor touchpoints
- **Mon 7 Dec:** positioning brief with decision questions (`docs/meetings/2026-12-07-positioning-note.md`); gate K4.
- **Incremental, from G1 (Q6 of 7 Dec):** results and draft chapters by email as soon as each piece is implemented (see the handoff list above).
- **Mon 11 Jan:** results snapshot (detectability matrix for F1 and F2 with false alarms and miss attribution, first class frequencies of LLM-generated errors), failure analysis, open questions for the discussion chapter, draft Methods, Experimental Setup and Related Work.
- **Late January (still to request; not recorded in the 7 Dec minutes):** written feedback on the full draft, or a short call.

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
- **13 Dec (accepted; MUST-only mode active).** Supervisors signed off Q1–Q7 on 7 Dec. D-001 to D-004, D-006 and D-007 are accepted; D-005 stays proposed until `protocol-v1`. MUST-only mode is on now, not only on a missed gate. Capacity recomputed from 13 Dec: about 47 h to 4 Jan and about 79 h to 15 Jan. The 20% repeat-labeling sample gets its first labels by 1 Jan (was: relabel 12–24 Jan), so the relabeling is done by the freeze. Incremental email handoffs added (Q6).
- **6 Dec.** K1 closed early, not fired: FLARE, ReLoop (NeurIPS 2026) and SemOPT read in full and verified in Gemini Notebook, together with the pre-slide checks of ORGEval, OptArgus and ORSMT. The K1 reading frees part of week 1 for the F1-base build; the red-team adjudication stays in week 1.
