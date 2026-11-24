# D1: Contribution and positioning (the most important decision)

**Prerequisite:** D0 is done. Read `docs/literature/positioning_map.md` and `open_problems.md`.

**Question:** what contribution can this thesis make that meets all five conditions?
1. It has not been done already, in particular by Li & Hai (2026), ReLoop, Opt-Verifier or Zadorojniy et al.
2. A single student can have the core experiments done by 2026-12-31. The student is strong in Python and LLM engineering and has moderate OR theory.
3. It covers all six objectives of the thesis brief.
4. It can be defended in an oral exam.
5. It is a credible portfolio project for AI-evaluation and LLM-engineering roles.

**Steps**
1. Generate 4–6 distinct options. Include at least these four:
   - a comparative or complementarity study across validator families on a single benchmark
   - a targeted validator for the largest blind spot of sound falsification tests (for example adversarial instances or scenario unit tests for logical implications, big-M constants and linearizations)
   - a formulation-quality angle (weak but correct formulations)
   - one option you think I have not considered
2. Score each option on novelty against the closest work (name the paper and state the delta), feasibility by Dec 31 (person-days), alignment with brief objectives 1–6, availability of data and benchmarks, mathematical depth required, oral-defense risk and career value. Use a weighted table, and state and justify the weights.
3. For the top two options, give a one-paragraph pitch, the precise delta against the closest paper, the minimum viable experiment, and which results would still be interesting if they came out negative.
4. Recommend one option. Give your confidence (low, medium or high), the strongest argument against your recommendation, and kill criteria: what evidence would make us switch, and by which date.
5. Draft a one-page note to the supervisors (Rösel, Betz) that explains the Li & Hai overlap and the proposed positioning, and asks for their steer. Keep the tone neutral and do not overclaim.

**Output:** `docs/decisions/D-001-contribution.md` (status: proposed) and `docs/meetings/<date>-positioning-note.md`
