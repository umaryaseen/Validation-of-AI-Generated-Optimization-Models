# Thesis AI workflow and model playbook

*Version 2 of 16 Nov 2026 (decisions D-001 to D-006 drafted). Model names and plan limits change every month, so check §2 before relying on a specific model.*

## 0. Three rules
1. **The repo is the memory, and chats are disposable.** A decision exists only once it is a file in `docs/decisions/`.
2. **Fable decides, other models attack, the PDFs settle disputes, and you sign off.**
3. **Every tool reads the same context.** Agents working in the repo read `AGENTS.md`. Chat UIs get `CONTEXT_PACK.md`, which is generated from the repo.

## 1. Architecture: one source of truth

```
                  Private GitHub repo  "thesis"   (single source of truth)
                  AGENTS.md · docs/STATE.md · docs/decisions/ · docs/literature/ · src/ · thesis/
        ┌──────────────────┬──────────────────┬────────────────────┬─────────────────────┐
   Claude Code          Codex              Antigravity CLI       Copilot (VS Code)
   CLAUDE.md→AGENTS.md  AGENTS.md          AGENTS.md / GEMINI.md  copilot-instructions→AGENTS.md
   (Max account,        (ChatGPT Plus)     (Gemini)
    Fable / Opus)
                                │
               scripts/make_context_pack.py  →  dist/CONTEXT_PACK.md
        ┌──────────────────┬──────────────────────┬──────────────────────────┐
   Claude Project        ChatGPT project           Gemini Notebook
   "Masters Thesis"      (only the pack file)       (pack + all paper PDFs)
        └────────── end every chat with a REPO UPDATE block → commit ──────────┘
```

**What to set up in each tool**

| Tool | Setup | Rule |
|---|---|---|
| Claude Code (Max account) | Run it in the repo root. `CLAUDE.md` imports `AGENTS.md`. Choose Fable with `/model`. | Main place for Fable decision sessions and for implementation |
| Codex (ChatGPT Plus) | Reads `AGENTS.md` natively | Second implementer and code reviewer |
| Antigravity CLI / app | Reads `AGENTS.md` or `GEMINI.md` from the workspace up to the repo root | Optional third agent |
| Copilot (VS Code) | `.github/copilot-instructions.md` points to `AGENTS.md` | Inline completion only |
| Claude Project "Masters Thesis" (Pro account) | Keep it, since it already holds the PDFs and instructions. Each week, replace the one doc `CONTEXT_PACK.md`. | Decks, quick questions about the papers |
| ChatGPT | One project, "Thesis", containing only `CONTEXT_PACK.md` and the instruction "Read CONTEXT_PACK.md first; end with a REPO UPDATE block." | Red-team and Deep Research only. Don't rely on ChatGPT memory for decisions. |
| Gemini Notebook (formerly NotebookLM) | One notebook with every paper PDF and `CONTEXT_PACK.md` as sources | Settles "what does paper X actually say?" |

Don't keep separate projects with their own state. A container holds only copies of the pack and the PDFs.

## 2. Which model for what

| Job | Primary | Second opinion, or why |
|---|---|---|
| Big decisions: contribution, RQ, benchmark design, experiment protocol, threats to validity | **Fable 5.2** (Max account, Claude Code in the repo) | Red-team with GPT-6 Sol (Extra High) and Gemini 4 Argon. Different model families make partly different mistakes. |
| Soundness of math: tests, mutation operators, equivalent mutants | **Fable 5.2**, then confirm with small solver experiments | GPT-6 Sol (Extra High) |
| Finding literature | ChatGPT Deep Research (in Work) **plus** Claude Research or Gemini Deep Research, run in parallel; Semantic Scholar or Scholar alerts | Merge the results. Confirm every hit exists before it enters the matrix. |
| "What exactly does paper X claim?" | **Gemini Notebook** over all the PDFs | Answers with quote and page; resolves disputes between models |
| Paper notes and matrix rows | Sonnet 5.5 / Opus 5.5 (Claude Code reads the PDFs in the repo) | Spot-check against the PDF. Read the 8–10 core papers fully yourself. |
| Implementation | Claude Code with Opus or Sonnet | Codex (GPT-6.1 Sol or Terra) as reviewer or second implementer. Fable only for hard design or debugging. |
| Drafting thesis text | Opus 5.5 / Sonnet 5.5, starting from your own notes | You rewrite in your own voice so you can defend it orally |
| Reviewing drafts for logic gaps and math errors | Google **Deep Review** (free, 2 reviews per week) **plus** the Fable prompt `X_examiner_review` | Check the privacy terms before uploading an unpublished draft |
| Supervisor decks | This Claude Project (FAU template pipeline) | — |
| References | **Zotero with Better BibTeX**, auto-exporting `docs/literature/refs.bib` | Never let an LLM write BibTeX from memory |

**The lineup as of 16 Nov 2026.** Anthropic: Fable 5.2 (released 9 Nov) at the top, with Opus 5.5 and Sonnet 5.5 below it. ChatGPT Plus: regular Chat runs GPT-6 Sol (from Instant up to Extra High reasoning); Work and Codex offer GPT-6.1 Sol and GPT-6.1 Terra; Deep Research runs in Work. Google: Gemini 4 Argon in the Gemini app; NotebookLM has been renamed Gemini Notebook; Deep Review is a separate free tool from Google Research.

## 3. Using Fable 5.2 well

### Access and cost (check in Settings → Usage)
- **Pro (the app account where this Project lives):** Fable is outside the plan limits and runs on usage credits at API rates, $8 per million input tokens and $40 per million output tokens. The launch-week inclusion ends 16 Nov at 23:59 PT, which is 17 Nov at 08:59 in Berlin.
- **Max (the Claude Code account):** up to 50% of the weekly limits can go to Fable at no extra cost. Web, desktop and Claude Code share the same pool.
- **So: run Fable sessions on the Max account,** ideally in Claude Code inside the repo. There it reads `AGENTS.md`, the PDFs and the matrix, and writes the decision file itself.

### When to use Fable, and when not to
- **Use it for:** decisions D0–D5; soundness of tests and mutation operators; hard debugging of validator logic; threats to validity; examiner-style review of the exposé and key chapters; settling disagreements raised in red-team.
- **Don't use it for:** paper summaries, boilerplate code, formatting, deck styling, BibTeX, rewording. Opus and Sonnet do these well and cost less.

### Session recipe
1. Start a **new session for each decision**. Long threads that mix decisions dilute the context.
2. Paste `prompts/fable/00_session_opener.md`, then the D-prompt.
3. Let Fable restate the problem and list its assumptions. Answer at most 3 blocking questions.
4. Require options, weighted criteria, a recommendation with confidence, the strongest counter-argument, and **kill criteria**.
5. Require page references for every claim about a paper, then confirm the disputed ones in Gemini Notebook (`prompts/cross-model/claim_check.md`).
6. Use the highest effort or thinking setting your client offers.
7. The output is the decision file (status: proposed) plus a REPO UPDATE. Then close the session.

### Decision sequence
`D0 literature map → D1 contribution → D2 RQ → D3 benchmark and taxonomy → D4 experiment protocol → D5 plan`, then `W` every Monday (Opus unless a kill criterion fired) and `X` for each chapter or the exposé.
Fable budget: about 2 sessions a week in weeks 1–3, then about 1 a week.

## 4. Cross-model protocol for the big decisions (D1, D2, D4)
1. Fable writes the memo (`D-00x`, status: proposed).
2. Give `CONTEXT_PACK.md` and the memo to **GPT-6 Sol (Extra High)** and **Gemini 4 Argon**, each in a fresh chat, using `prompts/cross-model/redteam.md`.
3. Settle factual disputes about papers in **Gemini Notebook** against the PDFs. The PDF is the ground truth.
4. Go back to Fable and have it adjudicate each red-team point (accept or reject, with a reason). Record this in the decision file.
5. **You decide.** Set the status to accepted, update STATE.md, and tell the supervisors if the scope changes.

Models agreeing does not prove anything. Models disagreeing is a cheap signal that something needs checking.

## 5. Literature pipeline
- **Zotero with Better BibTeX** for PDFs and references, auto-exporting to `docs/literature/refs.bib`. Mirror the PDFs into `docs/literature/papers/` (gitignored) so that agents can read them.
- **Fetch first:** ReLoop, TriVAL, OptArgus, ORGEval, OptiLoop, the VRP constraint-injection paper, DualSchool, NL4Opt, ORLM/IndustryOR, OptMATH, ConstraintBench. IDs are in `matrix.csv` (taken from reference lists, so confirm each on arXiv).
- **Forward citations** of Li & Hai, ReLoop, Opt-Verifier and Zadorojniy et al., plus keyword alerts. Several close competitors appeared between May and August 2026.
- **A monthly sweep in two tools** (`prompts/cross-model/lit_sweep.md`).
- **Literature freeze for writing around 15 Dec.** After that, only watch the alerts for direct competitors.

## 6. Contribution and positioning
Decided in `docs/decisions/D-001-contribution.md` (status: proposed). The evidence is in `docs/literature/positioning_map.md`.

In short: the thesis builds a test-driven validation framework for parameterized MILP models with binary and logical structure. It measures, per error class, what instance-based solver tests, reference-free relations, solution audits and an LLM critic detect. Error-targeted test instances are the method under study.

Version 1 of this section was corrected on 16 Nov 2026:
- Li & Hai's 56.1% is for annotated mode, which needs a declared formulation. Without it, pooled detection is 29.2% and omissions are undetected.
- Their corpora have no binary, fixed-charge or linking structure, so the overlap with MILP-specific errors is small.
- OptArgus already offers a taxonomy and an injected-error benchmark; FLARE, EquivaMap, VeriSimpl, SemOPT and ORSMT were missing from the first map.

K1 check of 16 Nov 2026 (`docs/literature/notes/K1-check-2026-11-16.md`): OptArgus and ORSMT were read in full, FLARE and ReLoop v1 through an assisted read. None reports detection per error class for instance-based tests on models with binary, linking or big-M structure, so the direction stands. Three things changed: the taxonomy is presented as a testable subset of OptArgus's 83 types; that value agreement hides errors is treated as established and only replicated; the protocol gains probes of the feasible region in both directions and two comparators (a ReLoop-style presence test and a critic that sees the reference).

## 7. Plan to 31 December
See `docs/decisions/D-006-plan.md`. Remaining Fable tasks: adjudicate red-team findings, write the validity arguments for the reference-free relations, specify the F1 mutant catalogue, and run examiner reviews of chapters.

## 8. Weekly rhythm
- **Monday:** run checkpoint `W` and update STATE.md.
- **Daily:** implement in the repo with Claude Code or Codex; commit, with small STATE updates.
- **Friday:** write 1–2 pages of thesis text from the week's work. Run `python scripts/make_context_pack.py` and replace the pack in the Claude Project, the ChatGPT project and Gemini Notebook.
- **About every 4 weeks:** build the supervisor deck from STATE and the decision files.

## 9. Guardrails
- The brief permits AI use, but you must be able to explain everything and cite a source for every non-trivial claim. Keep `docs/ai-use-log.md` up to date.
- Never put Siemens or employer data into any external tool. Check the terms before uploading unpublished drafts to third-party reviewers.
- The workflow must not depend on any single model. If a model changes, only §2 changes.
