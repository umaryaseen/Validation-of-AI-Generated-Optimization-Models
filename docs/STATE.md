# STATE (updated 2026-12-18)

**Phase:** 2, build. MUST-only scope covers F1 and F2 with public or synthetic inputs. Supervisors approved Q1–Q7 on 7 Dec. See [meeting minutes](meetings/2026-12-07-minutes.md).

**Gate G3:** [D-005](decisions/D-005-experiment-protocol.md) was accepted and dates its freeze to **2026-12-14**; the tag `protocol-v1` (`2a75fee`) was created on 15 Dec at 14:58 CET, 7 minutes before the held-out run started. The held-out run is recorded at `aad1e88`. D-005 carries dated errata of 15 and 17 Dec (no protocol change).

**Literature freeze:** Evidence check complete on **2026-12-14** for the **2026-12-15** target. Bench4Opt has 394 rows and CC BY 4.0. The ORGEval workshop PDF URL is recorded. Entries with unverified full texts remain provisional. See the [literature record](literature/positioning_map.md#8-literature-freeze-for-2026-12-15).

## Evidence

- G1 is at `8c1b005`. G2 is at `86cc2e3`. The G2 rerun passed 134/134 checks and confirmed 106 faulty mutants. Sprint 3A evaluated V4/V5 on all 106 mutants and 41 reference and control models. Both validators raised zero false alarms across 8,200 control instances. See the [Sprint 3A summary](../results/ref_free_mutants/summary.md).
- [Pilot v1](../results/llm_pilot/summary.md) passed V0 on 11/16 candidates and found 2 oracle faults. [Pilot v2](../results/llm_pilot_v2/summary.md) passed V0 on 15/16 (93.8%) and found 2 oracle faults. At N = 10, `X_c2r` raised 0/52 strict false alarms per arm. The K3 projection is 16 faulty models in 128 against a threshold of 25.
- [Held-out full run](../results/llm_full/summary.md) passed V0 on 113/128 candidates. The oracle identified 12 faulty and 101 provisionally equivalent candidates among those passes. K3 uses pooled descriptive Wilson intervals for the natural faults and controlled mutants for class coverage. The [manual label sheet](../results/llm_full/manual_labels.json) has 12 review slots and the [seeded repeat subset](../results/llm_full/repeat_label_subset.json) has four.
- G4 full V6 returned 1,300/1,300 valid votes across 260 models in 313.173 s for $4.21563820 at list rates. V6 flagged 106/106 faulty mutants and 12/12 oracle-faulty held-out candidates. It raised zero flags on each control type and on the 101 provisionally equivalent held-out candidates. Offline replay reproduced the critic and statistical summaries byte for byte. All five planned contrasts ran. [V6 results](../results/v6_critic/summary.md) · [Final statistical summary](../results/final/stats_summary.md)
- Thesis LaTeX in `thesis/` (FAU template): abstract, Chapters 1–7 and Appendices A–B are drafted; not compiled (no TeX engine). Tables and figures come from `scripts/export_thesis_artifacts.py`, which reads only the saved summaries; matplotlib is declared as the optional extra `thesis` in `pyproject.toml`.
- **Referee revision.** Pass 1 (`e3cab58`) and Pass 2 (`0bed5ed`) are committed: the [OR-10 report](../results/or10_diagnosis/report.md) traces the three contradictory V4 records to HiGHS 1.16.1 presolve defects (quarantined by a dated D-005 erratum); the [presolve-off check](../results/or10_diagnosis/oracle_presolve_check.md) reproduced the first separator of all 118 faulty models (95 certified in Python, 23 by solver status); Chapters 2–5 rewritten; Appendices A–B; `scripts/check_thesis_static.py`. **Pass 3 (`64adc95`, no runs, no API calls):** Chapters 1, 6, 7 and the abstract drafted from the Chapter 5 numbers; the checker's default identifier scan now covers the abstract and all chapters. Static check passes on 23 files; `pytest -m "not slow"`: 404 passed, 192 deselected. **Pass 4 (18 Dec, uncommitted, no runs):** layout fixes from the first Overleaf compile (124 pages): Tables 17, 22 and 25 each split in two, overflowing tables narrowed, appendix running heads and references, Appendix B introduction, declaration page number, A.5 commands as listings, Figure 2 caption and §6.1.1 wording. Static check and fast tests pass; not yet recompiled.

## Next

- Umar: recompile in Overleaf and check the Pass 4 fixes: each split table on one page, no right overflow, heads "Appendix A: …", references "Appendix A", declaration numbered after the bibliography. Table numbers after Tables 17, 22 and 25 shift. Update the dated count of 29 replayed files in A.5 after the next hash check (the exporter now writes 10 tables, not 8). Then commit.
- Close the 5 `\TODO` markers: LM4OPT section reference and Luo et al. (Ch. 2); a reference for the exact sign-flip test, and a full-text read of Yang et al. (2010), cited only from Crossref metadata (Ch. 4); D-004 labels of the 12 faults (Ch. 5).
- First compile in Overleaf on 18 Dec (124 pages); its layout defects are fixed in Pass 4 but not yet checked visually. Estimated lengths from character counts: Ch. 1 ≈ 6 pages (target 4–5; the quoted hypotheses take ≈ 1.6), Ch. 6 ≈ 8 with Table 6.1 (target 6–7), Ch. 7 ≈ 3, abstract 300 words.
- Review the 12 oracle-faulty held-out candidates and record D-004 labels. Record the first labels for the repeat subset by **1 Jan** and complete blind relabeling by **15 Jan**. Then update Ch. 5 (TODO), Ch. 6 (labels paragraph) and Ch. 7 (SQ1 class part).
- Send the progress pieces agreed under Q6 and record each send. Sent so far: none.
- Supervisor meeting **11 Jan**. Experiment freeze **15 Jan**. Full draft **24 Jan**. Submission **31 Jan 2027**.

## Open items

- Q1, decide (COULD; displaces label work before 15 Jan): no second reader and no exhaustive enumeration of small instances exists. The thesis states that shared misreadings remain unmeasured. An enumeration check of the references on tiny F1-c/F2 instances would be the cheapest independent evidence.
- Ledger: the thesis reports SQ3 at T@25 (60/104 scheduled, 60/102 auditable, two D2 skips). At T@5 it is 60/100. The Sprint 3A summary counts skip-only models as resolved (C1 7/8), while the statistics and thesis count them as unavailable (7/7).

- Confirm weekly thesis capacity. The current plan assumes 20 hours a week and half capacity from 22 Dec to 1 Jan.
- Keep the Opt-Judger overlap and other unverified competitor claims provisional. Reopen K1 if verified full-text evidence meets the D-001 condition. Record later literature findings in a dated addendum.
- Ask about written supervisor feedback on the full draft around 20–24 Jan. See [D-006](decisions/D-006-plan.md) for milestones and risks.
