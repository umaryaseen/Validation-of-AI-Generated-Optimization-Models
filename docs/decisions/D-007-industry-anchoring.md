# D-007: Industry anchoring

- **Status:** accepted (closed 2026-12-07)
- **Date:** 2026-12-07 (recorded in the repo 2026-12-13)
- **Decided by:** Umar, with sign-off of Florian Rösel and Martin Betz (Q7, `docs/meetings/2026-12-07-minutes.md`)
- **Inputs:** `docs/meetings/2026-12-07-positioning-note.md` (Q7) · supervisor meeting of 7 Dec · scope and industry audit of 2026-12-13 (GPT-6.3-Astra, logged in `docs/ai-use-log.md`) · red-team: not applicable

## Context
The thesis could be anchored in an industrial use case. AGENTS.md §5 forbids putting Siemens or other employer data into any external AI tool, and the build window to 4 Jan is short (D-006). The question was whether to add a company case study.

## Options considered
| Option | What it is | Effort | Risk |
|---|---|---|---|
| A | Public and synthetic data only; practical industrial use discussed in the Discussion chapter without a company case study | none beyond the plan | Weaker claim of practical relevance |
| B | Add a case study from an employer or industry partner | not planned; would displace F2 or the pilot | Confidentiality; data cannot go into external AI tools; no capacity |

## Decision
**Option A.** All data are public benchmarks or our own synthetic instances (F1, F2, generators of D-003). The thesis discusses where the methods would apply in industrial practice, as argument and with citations, and does not report a company case study.

## Rationale
- Confidentiality rule of AGENTS.md §5 (data and confidentiality).
- Capacity: D-006 already runs in MUST-only mode; a case study would displace MUST items.
- Supervisors agreed on 7 Dec (Q7).

## Consequences
- No employer or industry data in the repo, prompts or any external AI tool.
- Practical relevance is argued in the Discussion (brief objective 6: what can be checked automatically and where expertise is needed), with a citation for each claim.
- No work item for an industry partner in D-006.

## Kill criteria
None. Reopen only if the supervisors request a case study in writing; it would then be a COULD item that displaces something named in D-006.

## Red-team findings and resolution
Not applicable.
