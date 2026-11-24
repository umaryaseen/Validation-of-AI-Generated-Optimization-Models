# D-006: Execution plan to 31 December and on to submission

- **Status:** proposed
- **Date:** 2026-11-16
- **Decided by:** Umar (sign-off pending)
- **Inputs:** Fable 5.2 sessions of 2026-11-16 · D-001 to D-005 · K1 check of the same day

## Assumptions (replace with facts)
- About 20 hours per week for the thesis; 10 hours in the holiday week.
- Official submission date not before February 2027.
- If the weekly hours are lower, apply the cut order of D-005 from the start: two families, two generators.

## Week by week

| Week | Dates | Deliverables | Definition of done | Tools |
|---|---|---|---|---|
| 1 | 17–23 Nov | Red-team D-001 and D-002. Close K1: OptArgus and ORSMT are read (16 Nov); read the final FLARE paper, the latest ReLoop version and SemOPT in full and check the assisted-read numbers. Send the positioning note by 19 Nov. Repo live. F1-base: reference model, interface, profiles R and P1–P4, first 10 mutants, V0–V2, oracle. Two hours each: inspect FormulationBench (warehouse location) and RetailOpt-190 | D-001 and D-002 accepted or revised. `pytest` green. One command prints the F1-base detection table | GPT and Gemini (red-team), Gemini Notebook (claims), Claude Code with Opus or Sonnet (build) |
| 2 | 24–30 Nov | F1 variants and negative controls. F2 base and variants. Profiles P5–P7. V3, cross-injection X, requirement rows with separation probe S and witnesses W. `mutants.yaml` for F1 and F2 | Every MUST mutant is separated by the oracle pool or documented as equivalent. D-003 and D-004 accepted | Claude Code; Codex as reviewer |
| 3 | 1–7 Dec | V4 with validity notes. V5 checkers (procedural form of the requirement rows). Generation harness and 120 candidates. Pilot run. If time: V4-R; half a day to try ORSMT's checker on F1-base | Kill criteria K2 and K3 checked. D-005 frozen as `protocol-v1` | Claude Code; Fable for the validity arguments |
| 4 | 8–14 Dec | V6, and V6r if time. Labels for generated candidates. Full run 1. Statistics scripts. F3 only if everything above is done | Results table regenerates from raw outputs with one command | Claude Code; APIs |
| 5 | 15–21 Dec | Analysis, failure analysis, figures. Draft of Methods and Experimental Setup. Supervisor update | Every figure has a script. Two chapters drafted | Opus (drafting from notes); Fable (examiner review) |
| 6 | 22–31 Dec | Draft of Results. Related Work from the positioning map. Buffer | Draft covers about 60–70% of the thesis | Opus; Deep Review |
| Jan | — | Ablations, Discussion, Introduction, Conclusion, threats, repo polish, Docker | Full draft to supervisors | — |

## Cut-lines
- **MUST** (the thesis fails without it): F1 and F2; mutants and negative controls; V0–V4, probes X, S and W, V5 checker, V6; LLM-generated candidates from at least two generators; the detectability matrix with false alarms and miss attribution.
- **SHOULD:** F3; third generator; V4-R (ReLoop-style presence test); V6r (critic with reference); negative controls from FormulationBench; ablations.
- **COULD:** LLM-written checker; ORSMT's checker as exact comparison on a subset; RetailOpt-190 archetype or OPT-Engine class as external check; demo interface.

The K1 check adds about 1.5 days to the MUST scope (S and W) and about 1 day to SHOULD (V4-R, V6r). It is paid for by F3, which stays first in the cut order.

If a week slips, drop SHOULD items in the order given in D-005. Do not shrink the negative controls or the LLM-generated population.

## Risk register

| # | Risk | Probability | Impact | Early warning | Mitigation |
|---|---|---|---|---|---|
| 1 | An unread or new paper covers the same slice | Low to medium (was medium; OptArgus and ORSMT do not) | High | FLARE and ReLoop full read in week 1; alerts on citations of Li & Hai, ReLoop, Opt-Verifier, OptArgus, ORSMT | Narrow to the instance method; reuse their benchmark |
| 2 | Supervisors want a different scope | Medium | High | Reply to the positioning note | Send the note in week 1; build only F1-base until they reply |
| 3 | Frontier models make almost no errors | Medium | Medium | Pilot in week 3 | Side-constraint variants, weaker generator, combined constraints |
| 4 | Targeted instances add little over random ones | Medium | Medium | Pilot in week 3 | Report as a negative result; shift weight to SQ3 and SQ4 |
| 5 | Mutant construction takes longer than planned | Medium | Medium | Fewer than 10 mutants by 23 Nov | Reduce sites per operator, keep all classes |
| 6 | An unsound relation or a wrong checker produces false results | Medium | High | False alarms on reference models | Rule for V4 in D-005; line-by-line checker review |
| 7 | Working-student hours and holidays cut capacity | High | Medium | Hours logged per week | Cut order; no F3 |
| 8 | Results cannot be explained in the oral exam | Low | High | Cannot explain a module without notes | No code is merged that Umar has not read and run |

## Supervisor touchpoints
- By 19 Nov: positioning note (`docs/meetings/2026-11-17-positioning-note.md`) and a request for a short call.
- Next regular meeting: D-001 to D-004 and the F1 pilot table.
- Before 21 Dec: results snapshot and the open questions for the discussion chapter.

## Writing plan
- Week 2 onwards: one page per week from the decision files (taxonomy, benchmark, validators).
- Week 5: Methods and Experimental Setup, because the protocol is frozen.
- Week 6: Results and Related Work.
- January: Introduction, Discussion, Limitations, Conclusion.
- Literature freeze on 15 Dec; after that only alerts on direct competitors.

## What changed against the first plan (WORKFLOW.md v1)
- The six decisions were drafted in one session instead of over three weeks, so implementation starts in week 1.
- Reading the unread competitor papers is now a dated task with a kill criterion.
- The plan names what is cut first.
- 16 Nov, after the K1 check: probes S and W are MUST; V4-R and V6r are SHOULD; two public datasets are inspected in week 1.
