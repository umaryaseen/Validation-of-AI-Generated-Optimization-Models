# STATE (updated 2026-12-15)

**Phase:** 2, build. MUST-only scope covers F1 and F2 with public or synthetic inputs. Supervisors approved Q1–Q7 on 7 Dec. See [meeting minutes](meetings/2026-12-07-minutes.md).

**Gate G3:** [D-005](decisions/D-005-experiment-protocol.md) was accepted and frozen on **2026-12-14** as `protocol-v1`. The working tree is ready for commit and tag before the 128-candidate run. The two generators, directional X reporting, K3 handling and the V6 rubric are fixed in D-005.

**Literature freeze:** Evidence check complete on **2026-12-14** for the **2026-12-15** target. Bench4Opt has 394 rows and CC BY 4.0. The ORGEval workshop PDF URL is recorded. Entries with unverified full texts remain provisional. See the [literature record](literature/positioning_map.md#8-literature-freeze-for-2026-12-15).

## Evidence

- G1 is at `8c1b005`. G2 is at `86cc2e3`. The G2 rerun passed 134/134 checks and confirmed 106 faulty mutants. Sprint 3A evaluated V4/V5 on all 106 mutants and 41 reference and control models. Both validators raised zero false alarms across 8,200 control instances. See the [Sprint 3A summary](../results/ref_free_mutants/summary.md).
- [Pilot v1](../results/llm_pilot/summary.md) passed V0 on 11/16 candidates and found 2 oracle faults. [Pilot v2](../results/llm_pilot_v2/summary.md) passed V0 on 15/16 (93.8%) and found 2 oracle faults. At N = 10, `X_c2r` raised 0/52 strict false alarms per arm. The K3 projection is 16 faulty models in 128 against a threshold of 25.
- Full generation uses prompt v2 with Haiku 5.5 and Gemini 3.5 Flash-Lite. Sprint 4 uses Sonnet 5.5 as the V6 critic. If the full cohort yields fewer than 25 natural faults, use pooled descriptive counts and Wilson intervals for those results and the controlled mutants for per-class coverage.

## Next

- Commit and tag the frozen protocol before generating the held-out cohort. Build V6 and verify offline replay by **4 Jan** (G4). Review the two pilot counterexamples and start D-004 manual labeling. Record the first labels for the 20% repeat sample by **1 Jan** and complete relabeling by **15 Jan**.
- Send the progress pieces agreed under Q6 and record each send. Sent so far: none.
- Supervisor meeting **11 Jan**. Experiment freeze **15 Jan**. Full draft **24 Jan**. Submission **31 Jan 2027**.

## Open items

- Confirm weekly thesis capacity. The current plan assumes 20 hours a week and half capacity from 22 Dec to 1 Jan.
- Keep the Opt-Judger overlap and other unverified competitor claims provisional. Reopen K1 if verified full-text evidence meets the D-001 condition. Record later literature findings in a dated addendum.
- Ask about written supervisor feedback on the full draft around 20–24 Jan. See [D-006](decisions/D-006-plan.md) for milestones and risks.
