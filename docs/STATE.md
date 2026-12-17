# STATE (updated 2026-12-17)

**Phase:** 2, build. MUST-only scope covers F1 and F2 with public or synthetic inputs. Supervisors approved Q1–Q7 on 7 Dec. See [meeting minutes](meetings/2026-12-07-minutes.md).

**Gate G3:** [D-005](decisions/D-005-experiment-protocol.md) was accepted and frozen on **2026-12-14** as `protocol-v1`. The held-out run is recorded at `aad1e88`.

**Literature freeze:** Evidence check complete on **2026-12-14** for the **2026-12-15** target. Bench4Opt has 394 rows and CC BY 4.0. The ORGEval workshop PDF URL is recorded. Entries with unverified full texts remain provisional. See the [literature record](literature/positioning_map.md#8-literature-freeze-for-2026-12-15).

## Evidence

- G1 is at `8c1b005`. G2 is at `86cc2e3`. The G2 rerun passed 134/134 checks and confirmed 106 faulty mutants. Sprint 3A evaluated V4/V5 on all 106 mutants and 41 reference and control models. Both validators raised zero false alarms across 8,200 control instances. See the [Sprint 3A summary](../results/ref_free_mutants/summary.md).
- [Pilot v1](../results/llm_pilot/summary.md) passed V0 on 11/16 candidates and found 2 oracle faults. [Pilot v2](../results/llm_pilot_v2/summary.md) passed V0 on 15/16 (93.8%) and found 2 oracle faults. At N = 10, `X_c2r` raised 0/52 strict false alarms per arm. The K3 projection is 16 faulty models in 128 against a threshold of 25.
- [Held-out full run](../results/llm_full/summary.md) passed V0 on 113/128 candidates. The oracle identified 12 faulty and 101 provisionally equivalent candidates among those passes. K3 uses pooled descriptive Wilson intervals for the natural faults and controlled mutants for class coverage. The [manual label sheet](../results/llm_full/manual_labels.json) has 12 review slots and the [seeded repeat subset](../results/llm_full/repeat_label_subset.json) has four.
- G4 full V6 returned 1,300/1,300 valid votes across 260 models in 313.173 s for $4.21563820 at list rates. V6 flagged 106/106 faulty mutants and 12/12 oracle-faulty held-out candidates. It raised zero flags on each control type and on the 101 provisionally equivalent held-out candidates. Offline replay reproduced the critic and statistical summaries byte for byte. All five pre-registered comparisons ran. [V6 results](../results/v6_critic/summary.md) · [Final statistical summary](../results/final/stats_summary.md)
- Thesis LaTeX initialized in `thesis/` (FAU template, 7 chapters). First drafts of Chapters 2–5 and a 32-entry `thesis/bibtex.bib` are written but not compiled or committed. Chapter 4 has no open TODOs (McNemar, Holm and Wilson cited; exact p-values with α = 0.05 as a reference only; V5/S line counts for RT-3). Chapter 5 (results) draws all tables and figures from `scripts/export_thesis_artifacts.py`, which reads only the saved summaries and needs matplotlib in `.venv` (not yet a declared dependency). D-005 has a dated post-freeze erratum on the X/W cost stage (code fixes expression decisions without a band). Open: 2 TODOs in Chapter 2 (LM4OPT section, Luo et al.), 1 in Chapter 3 (software references), 1 in Chapter 5 (D-004 manual labels of the 12 faulty candidates), page counts (no TeX engine; Chapter 4 ~12–13 pages vs. 9–11 target, Chapter 5 ~11–12 estimated), the D-004 appendix of per-class visibility arguments, and the matriculation number, start date and chair line on the title page.

- **Referee revision, Pass 1 (17 Dec, uncommitted; no API calls, raw archives untouched).** [OR-10 report](../results/or10_diagnosis/report.md): the three contradictory V4 records are HiGHS 1.16.1 presolve defects, not transformation or mutant errors. A presolve-off re-check of all 6,969 archived V4 flags finds exactly these three subchecks to be artefacts. Removing them changes only random-arm V4 counts (R@5/10/25: one pair and one model fewer; A2 1/16 → 0/16) and no control, targeted-arm, Holm-family, Table 9 or Table 13 number. `experiments/run_stats.py` and `scripts/export_thesis_artifacts.py` now replay the archives offline. They rank every executed configuration under the draft, warm-cache and cold-cache conventions. They also report the V5 yield and skips, an unconditional 0/404 held-out table with region-only columns, the OR-14 V0 hierarchy, the OR-06 split (66/1,016/406), specification-level sign-flip p-values and class-level Wilson intervals. Tables 9 and 11–13 and Figures 1–3 are regenerated and the Chapter 5 captions updated. Three new tables (`tab_stats_spec_sensitivity`, `tab_class_model_wilson`, `tab_pareto_costs`) are exported but not yet `\input`.

## Next

- Decide the OR-10 handling. Recommendation: quarantine the three subchecks in a dated post-freeze note to D-005, print archived and adjudicated counts side by side, and do not rerun V4.
- Pass 2 of the referee revision: Chapter 5 body text (frontier and cost paragraphs, "84.5%", "No candidate failed the contract", "every correct model passes V5", "88%" → "87.5%", H2c cost scope), and placement of the three new tables.

- Review the 12 oracle-faulty held-out candidates and record D-004 labels. Record the first labels for the repeat subset by **1 Jan** and complete blind relabeling by **15 Jan**.
- Send the progress pieces agreed under Q6 and record each send. Sent so far: none.
- Supervisor meeting **11 Jan**. Experiment freeze **15 Jan**. Full draft **24 Jan**. Submission **31 Jan 2027**.

## Open items

- Ledger checks found two differences. SQ3 at T@5 is 60/104 scheduled but 60/100 auditable, because the four skips are all D2 (the review gives 60/102). The Sprint 3A summary counts skip-only models as resolved (C1 7/8), while the statistics count them as unavailable (7/7).

- Confirm weekly thesis capacity. The current plan assumes 20 hours a week and half capacity from 22 Dec to 1 Jan.
- Keep the Opt-Judger overlap and other unverified competitor claims provisional. Reopen K1 if verified full-text evidence meets the D-001 condition. Record later literature findings in a dated addendum.
- Ask about written supervisor feedback on the full draft around 20–24 Jan. See [D-006](decisions/D-006-plan.md) for milestones and risks.
