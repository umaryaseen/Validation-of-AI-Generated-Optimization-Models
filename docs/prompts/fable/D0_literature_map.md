# D0: Literature map, who has done what (run first)

**Goal:** a complete, verified picture of prior work on validating and verifying LLM-generated optimization models, so that later decisions rest on facts.

**Inputs:** every PDF in `docs/literature/papers/` (at least the rows with status `in-project` or `fetched` in `matrix.csv`), plus the reference lists of Li & Hai (2026) and Opt-Verifier (Liu et al. 2026).

**Tasks**
1. For every paper you have as a PDF, fill its row in `docs/literature/matrix.csv`, all columns. Write "n/a" rather than guess.
2. Build a positioning map as a table. Rows are papers. Columns: verification family (reference-based, LLM-trusting, solver-trusting or hybrid), needs a reference model?, problem class (LP, MILP, other), error classes targeted, evaluation data, false-positive rate reported (y/n), code released (y/n).
3. Build an error-class coverage matrix. Rows are the error classes from the thesis brief: missing constraint, wrong inequality direction, wrong domain, wrong indexing, invalid logical implication, wrong linearization or big-M, wrong or missing objective term, over-restrictive or infeasible, weak but correct. Columns are approaches. Each cell says detected (with reported number and page), claimed only, or not addressed.
4. Extract from **Li & Hai** specifically, with a page reference for each item:
   a) the test battery and its preconditions
   b) the error classes they prove undetectable, or detectable only under conditions
   c) exactly what they compare against (threshold tester, LLM judge) and on which data
   d) the scope limits they state
5. List papers that these works cite and that are directly relevant but not yet in the matrix (title, authors, year, ID), marked `to-fetch`. Do not describe a paper you have not seen beyond what the citing paper says about it.
6. Summarize in at most 10 bullets what is settled, what is contested and what is open. Label each bullet's evidence as strong, moderate or weak.

**Output:** an updated `matrix.csv`, `docs/literature/positioning_map.md` and `docs/literature/open_problems.md`.
