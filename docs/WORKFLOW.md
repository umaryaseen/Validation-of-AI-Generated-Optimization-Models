# Thesis AI workflow and model playbook

*Version 3 of 5 Dec 2026 (updated for Claude Pro + Anthropic API key, VS Code multi-agent setup, GitHub `CONTEXT_PACK.md` sync, and the 31 Jan 2027 submission deadline). Model names and plan limits change every month, so check §2 before relying on a specific model.*

## 0. Three rules
1. **The repo is the memory, and chats are disposable.** A decision exists only once it is a file in `docs/decisions/`.
2. **Fable decides, other models attack, the PDFs settle disputes, and you sign off.**
3. **Every tool reads the same context.** Agents working in the repo read `AGENTS.md`. Chat UIs get `dist/CONTEXT_PACK.md`, which is generated from the repo and tracked in Git.

## 1. Architecture: one source of truth

```text
                  Private GitHub repo "Validation-of-AI-Generated-Optimization-Models"
                  AGENTS.md · docs/STATE.md · docs/decisions/ · docs/literature/ · src/ · thesis/
        ┌──────────────────────────┬──────────────────┬────────────────────┬─────────────────────┐
   Claude Code (VS Code)        Codex (VS Code)    Antigravity          Copilot (VS Code)
   CLAUDE.md→AGENTS.md          AGENTS.md          AGENTS.md/GEMINI.md  copilot-instructions→AGENTS.md
   (Pro default: Sonnet/Opus;   (ChatGPT Plus)     (Google Pro)
    API key: Fable 5.2 / Opus)
                                       │
              scripts/make_context_pack.py → dist/CONTEXT_PACK.md (tracked via !dist/CONTEXT_PACK.md)
        ┌──────────────────────────┬──────────────────────┬──────────────────────────┐
   Claude Desktop Project       ChatGPT Desktop Project    Gemini Notebook
   "Masters Thesis" (GitHub)    "Thesis" (GitHub)          (pack + all paper PDFs)
        └────────── end every chat with a REPO UPDATE block → commit ──────────┘
```

**What to set up in each tool**

| Tool | Setup | Rule |
|---|---|---|
| Claude Code (VS Code / terminal — Pro + API key) | Run in the repo root. `CLAUDE.md` imports `AGENTS.md`. Stay logged into **Pro** via `/login` by default; invoke **Fable 5.2** (or API Opus) via your API key only for targeted sessions (see §3). | Main place for Fable decision/soundness sessions (API) and implementation/drafting (Pro) |
| Codex (VS Code / CLI — ChatGPT Plus) | Reads `AGENTS.md` natively | Co-implementer and code reviewer (absorbs daily coding load off Claude Pro) |
| Antigravity (VS Code / CLI — Google Pro) | Reads `AGENTS.md` or `GEMINI.md` from the workspace up to the repo root | Third coding agent (used actively when Claude Pro or Codex limits tighten) |
| Copilot (VS Code) | `.github/copilot-instructions.md` points to `AGENTS.md` | Inline completion only |
| Claude Project "Masters Thesis" (Pro account) | Connected to GitHub syncing **only `dist/CONTEXT_PACK.md`**; keep paper PDFs uploaded in Project Knowledge. Click **Sync** after `git push`. | Decks, quick questions about the papers |
| ChatGPT Project "Thesis" (Plus account) | Connected to GitHub syncing **only `dist/CONTEXT_PACK.md`** with the instruction: "Read CONTEXT_PACK.md first; end with a REPO UPDATE block." Click **Sync** after `git push`. | Red-team and Deep Research only. Don't rely on ChatGPT memory for decisions. |
| Gemini Notebook (formerly NotebookLM) | One notebook with every paper PDF and `dist/CONTEXT_PACK.md` as sources (re-upload pack after major updates) | Settles "what does paper X actually say?" |

Don't keep separate projects with their own state, and never sync `src/` or `results/` into desktop Projects. A container holds only copies of the pack and the PDFs. Run only one active coding agent on the working tree at a time; review, test, and commit before switching agents.

## 2. Which model for what

| Job | Primary | Second opinion, or why |
|---|---|---|
| Big decisions: contribution, RQ, benchmark design, experiment protocol, threats to validity | **Fable 5.2** (Anthropic API key, Claude Code in the repo) | Red-team with GPT-6 Sol (Extra High) and Gemini 4 Argon. Different model families make partly different mistakes. |
| Soundness of math: tests, mutation operators, equivalent mutants, V4 validity arguments | **Fable 5.2** (Anthropic API key), then confirm with small solver experiments | GPT-6 Sol (Extra High) |
| Finding literature | ChatGPT Deep Research (in Work) **plus** Claude Research or Gemini Deep Research, run in parallel; Semantic Scholar or Scholar alerts | Merge the results. Confirm every hit exists before it enters the matrix. |
| "What exactly does paper X claim?" | **Gemini Notebook** over all the PDFs | Answers with quote and page; resolves disputes between models |
| Paper notes and matrix rows | Claude Code on Pro (Sonnet 5.5 / Opus 5.5) or Codex reading PDFs in `docs/literature/papers/` | Spot-check against the PDF. Read the 8–10 core papers fully yourself. |
| Implementation | **Codex** (GPT-6.1 Sol or Terra) and **Claude Code on Pro** (Sonnet 5.5 default; Opus 5.5 for complex logic) | Cross-review diffs with the other agent. Use **Antigravity** as third implementer. Fable (API) only for hard design or debugging. |
| Automated experiment runs (candidate generation, V6, V6r) | Anthropic API key (use Batch API where possible for bulk V6/V6r calls) + other generator APIs | Log exact model names, versions, temperatures, and token costs at run time (D-005). |
| Drafting thesis text | Claude Code on Pro (Opus 5.5 / Sonnet 5.5), starting from your own notes | You rewrite in your own voice so you can defend it orally |
| Reviewing drafts for logic gaps and math errors | Google **Deep Review** (free, 2 reviews per week) **plus** the Fable prompt `X_examiner_review` (API key) | Check the privacy terms before uploading an unpublished draft |
| Supervisor decks | Claude Project "Masters Thesis" (FAU template pipeline) | — |
| References | **Zotero with Better BibTeX**, auto-exporting `docs/literature/refs.bib` | Never let an LLM write BibTeX from memory |

**The lineup as of Dec 2026.** Anthropic: Fable 5.2 at the top, with Opus 5.5 and Sonnet 5.5 below it (accessible via Anthropic API key; Sonnet 5.5 / Opus 5.5 included in Claude Pro). ChatGPT Plus: regular Chat runs GPT-6 Sol (from Instant up to Extra High reasoning); Work and Codex offer GPT-6.1 Sol and GPT-6.1 Terra; Deep Research runs in Work. Google Pro: Antigravity coding agent, Gemini 4 Argon in the Gemini app; NotebookLM has been renamed Gemini Notebook; Deep Review is a separate free tool from Google Research.

## 3. Using Fable 5.2 well (Anthropic API key + Claude Pro guardrails)

### Access, billing precedence, and cost
- **Claude Max is currently unavailable.** Your Claude usage is split between your flat-rate **Claude Pro** plan and your pay-as-you-go **Anthropic API key** (which provides access to Fable 5.2, Opus 5.5, and other Claude models).
- **Claude Pro (default for Claude Code and Claude Desktop):** Web, Desktop, and Claude Code share the same rolling 5-hour and weekly limits. Default to Sonnet 5.5 in Claude Code for routine tasks and run `/clear` between tasks to conserve quota.
- **Anthropic API key (dedicated for Fable 5.2, overflow Opus, and automated V6/V6r runs):** Billed per token at API rates (check Console billing and set a hard monthly spend limit).
- **Critical billing guardrail:** Claude Code checks `ANTHROPIC_API_KEY` *before* your Pro `/login` session—including inside a project `.env` file.
  - **Never** export `ANTHROPIC_API_KEY` globally in `~/.zshrc`/`~/.bashrc`, and **never** name a variable `ANTHROPIC_API_KEY` inside a repository `.env` file (use e.g. `THESIS_ANTHROPIC_API_KEY` for experiment scripts).
  - Run `/status` inside Claude Code whenever unsure to verify whether Pro or API billing is active.
  - Launch API-backed Fable sessions explicitly per terminal invocation so only that session bills the API key:
    ```bash
    ANTHROPIC_API_KEY="$(cat ~/.secrets/anthropic_key)" claude --model <fable-5.2-model-id>
    ```

### When to use Fable, and when not to
- **Use it for:** decisions D0–D5; adjudicating disagreements raised in red-team; formal family/mutant specs (`S_family_spec`); soundness of V4 relations, tests, and mutation operators; hard debugging of validator logic; threats to validity; examiner-style review of the exposé and key chapters (`X_examiner_review`).
- **Don't use it for:** paper summaries, boilerplate code, unit tests, formatting, deck styling, BibTeX, rewording. Codex, Antigravity, and Sonnet/Opus on Pro handle these without API spend.

### Session recipe
1. Start a **new session for each decision**, and finish it in one sitting so API prompt caching stays warm. Long threads that mix decisions dilute the context.
2. Paste `docs/prompts/fable/00_session_opener.md`, then the target prompt.
3. Let Fable restate the problem and list its assumptions. Answer at most 3 blocking questions.
4. Require options, weighted criteria, a recommendation with confidence, the strongest counter-argument, and **kill criteria**.
5. Require page references for every claim about a paper, then confirm the disputed ones in Gemini Notebook (`docs/prompts/cross-model/claim_check.md`).
6. Use the highest effort or thinking setting your client offers.
7. The output is the decision file (status: proposed) plus a `REPO UPDATE`. Commit and close the session.

### Decision sequence
`D0 literature map → D1 contribution → D2 RQ → D3 benchmark and taxonomy → D4 experiment protocol → D5 plan`, then `W` every Monday (Opus/Sonnet on Pro unless a kill criterion fired) and `X` for each chapter or the exposé.
Fable budget: about 2 sessions a week during core design/validation weeks, then about 1 a week for reviews.

## 4. Cross-model protocol for the big decisions (D1, D2, D4)
1. Fable writes the memo (`D-00x`, status: proposed).
2. Give `dist/CONTEXT_PACK.md` and the memo to **GPT-6 Sol (Extra High)** and **Gemini 4 Argon**, each in a fresh chat, using `docs/prompts/cross-model/redteam.md`.
3. Settle factual disputes about papers in **Gemini Notebook** against the PDFs. The PDF is the ground truth.
4. Go back to Fable (API key) and have it adjudicate each red-team point (accept or reject, with a reason). Record this in the decision file.
5. **You decide.** Set the status to accepted, update `docs/STATE.md`, and tell the supervisors if the scope changes.

Models agreeing does not prove anything. Models disagreeing is a cheap signal that something needs checking.

## 5. Literature pipeline
- **Zotero with Better BibTeX** for PDFs and references, auto-exporting to `docs/literature/refs.bib`. Mirror the raw PDFs into `docs/literature/papers/` (gitignored `*.pdf`) so that local agents can read them; store tracked Markdown paper summaries and checks in `docs/literature/notes/`.
- **Fetch first:** ReLoop, TriVAL, OptArgus, ORGEval, OptiLoop, the VRP constraint-injection paper, DualSchool, NL4Opt, ORLM/IndustryOR, OptMATH, ConstraintBench. IDs are in `docs/literature/matrix.csv` (taken from reference lists, so confirm each on arXiv).
- **Forward citations** of Li & Hai, ReLoop, Opt-Verifier, OptArgus, ORSMT, and Zadorojniy et al., plus keyword alerts. Several close competitors appeared between May and October 2026.
- **A monthly sweep in two tools** (`docs/prompts/cross-model/lit_sweep.md`).
- **Literature freeze for writing on 15 Dec 2026.** After that, only watch the alerts for direct competitors.

## 6. Contribution and positioning
Decided in `docs/decisions/D-001-contribution.md` (status: proposed). The evidence is in `docs/literature/positioning_map.md`.

In short: the thesis builds a test-driven validation framework for parameterized MILP models with binary and logical structure. It measures, per error class, what instance-based solver tests, reference-free relations, solution audits and an LLM critic detect. Error-targeted test instances are the method under study.

Version 1 of this section was corrected on 16 Nov 2026:
- Li & Hai's 56.1% is for annotated mode, which needs a declared formulation. Without it, pooled detection is 29.2% and omissions are undetected.
- Their corpora have no binary, fixed-charge or linking structure, so the overlap with MILP-specific errors is small.
- OptArgus already offers a taxonomy and an injected-error benchmark; FLARE, EquivaMap, VeriSimpl, SemOPT and ORSMT were missing from the first map.

K1 check of 16 Nov 2026 (`docs/literature/notes/K1-check-2026-11-16.md`): OptArgus and ORSMT were read in full, FLARE and ReLoop v1 through an assisted read. None reports detection per error class for instance-based tests on models with binary, linking or big-M structure, so the direction stands. Three things changed: the taxonomy is presented as a testable subset of OptArgus's 83 types; that value agreement hides errors is treated as established and only replicated; the protocol gains probes of the feasible region in both directions and two comparators (a ReLoop-style presence test and a critic that sees the reference).

## 7. Plan to submission (5 Dec 2026 – 31 Jan 2027)
See `docs/decisions/D-006-plan.md` for the risk register and full details. All milestones from D-006 are retained below and aligned to the **Mon 7 Dec** and **Mon 11 Jan** professor meetings and the **Sun 31 Jan 2027** submission deadline.

Remaining Fable tasks: adjudicate red-team findings (`A_adjudicate_redteam`), specify the F1 mutant catalogue (`S_family_spec`), write the validity arguments for the V4 reference-free relations, and run examiner reviews of chapters (`X_examiner_review`).

| Window | Deliverables & Milestones | Definition of Done / Touchpoint |
|---|---|---|
| **5–7 Dec** | Sync `WORKFLOW.md` and `dist/CONTEXT_PACK.md` via GitHub. Red-team D-001 and D-002 (GPT-6 Sol Extra High + Gemini 4 Argon). Prepare positioning note (`docs/meetings/2026-11-17-positioning-note.md`) and D-001 to D-006 overview. | **Mon 7 Dec — Professor Meeting:** align on positioning, D-001 to D-004, and evaluation scope (gate K4). |
| **8–14 Dec** | Close K1: read camera-ready FLARE, latest ReLoop, and SemOPT in full; verify assisted-read numbers in Gemini Notebook. Adjudicate red-team with Fable; accept or revise D-001 and D-002. Inspect FormulationBench (warehouse location) and RetailOpt-190 (2 hours each). Run Fable `S_family_spec` for F1. Build F1-base: reference model, interface, profiles R and P1–P4, first 10 mutants, V0–V2, oracle pool. | D-001 and D-002 accepted or revised; K1 closed. `pytest` green; one command prints the F1-base detection table. |
| **15–21 Dec** | **Literature freeze (15 Dec).** Build F1 variants (F1-a, F1-b, F1-c) and negative controls (including FormulationBench controls where matching). Build F2 base, variants (F2-a, F2-b, F2-c), and negative controls. Implement profiles P5–P7, V3, cross-injection X, requirement rows with separation probe S and witnesses W. Complete `mutants.yaml` for F1 and F2. Write 1–2 pages of thesis text (taxonomy and benchmark). | Every MUST mutant is separated by the oracle pool or documented as equivalent. D-003 and D-004 accepted. |
| **22–28 Dec** | Build V4 with Fable validity notes and V5 procedural checkers. Implement V4-R (ReLoop-style presence test); spend half a day trying ORSMT's public checker on F1-base. Build generation harness and generate 120 LLM candidates (8 specs × 3 generators × 5 samples). Run pilot. Write 1–2 pages of thesis text (validators). | Kill criteria K2 and K3 checked. D-005 frozen as `protocol-v1`. |
| **29 Dec – 4 Jan** | Run V6 and V6r (critic with reference), plus critic sensitivity check. Hand-label faulty LLM-generated candidates (flag 20% for consistency relabeling). Execute Full Run 1 and statistics scripts. Build and run F3 (single-machine scheduling with release dates and variants) once F1 and F2 are complete, plus optional COULD checks (RetailOpt-190 / OPT-Engine external check, LLM-written checker). | Results table regenerates from raw outputs with one command. |
| **5–11 Jan** | Run ablations (leave-one-profile-out, value vs. X vs. X/S/W, critic 1 vs. 5 samples) and 20% relabeling consistency check. Complete analysis, failure analysis, and scripted figures. Draft Methods, Experimental Setup, Related Work (from positioning map), and Results. Build supervisor update deck from `STATE.md` and results. | Every figure has a script. **Mon 11 Jan — Professor Meeting:** review results snapshot, failure analysis, and open questions for Discussion. |
| **12–24 Jan** | Incorporate 11 Jan supervisor feedback. Complete full draft: Results, Introduction, Discussion, Limitations, Threats to Validity, and Conclusion. Run Google Deep Review and Fable `X_examiner_review` on chapters. | Full end-to-end thesis draft reviewed. |
| **25–31 Jan** | Rewrite/edit in your own voice for oral defense. Finalize Zotero/`docs/literature/refs.bib`, `docs/ai-use-log.md`, repo polish, and Docker reproducibility setup. | **Sun 31 Jan 2027 — Final Master's Thesis Submission.** |

**Scope tiers and fallback cut order (unchanged from D-005 / D-006):**
- **MUST:** F1 and F2; mutants and negative controls; V0–V4, probes X, S and W, V5 checker, V6; LLM-generated candidates from at least two generators; detectability matrix with false alarms and miss attribution.
- **SHOULD:** F3; third generator; V4-R (ReLoop-style presence test); V6r (critic with reference); negative controls from FormulationBench; ablations.
- **COULD:** LLM-written checker; ORSMT's checker as exact comparison on a subset; RetailOpt-190 archetype or OPT-Engine class as external check; demo interface.
- **Cut order only if behind schedule:** `F3 → V6r → V4-R → third generator → critic sensitivity check → ablations`. Do not shrink the negative controls or the LLM-generated population.

## 8. Weekly rhythm
- **Monday:** run checkpoint `W` (Opus/Sonnet on Pro unless a kill criterion fired) and update `docs/STATE.md`.
- **Daily:** implement in VS Code with Codex, Claude Code (Pro), or Antigravity; cross-review diffs with a second agent; run tests yourself; commit with small `docs/STATE.md` and `docs/ai-use-log.md` updates.
- **Friday (and after major commits):** write 1–2 pages of thesis text from the week's work. Run `python3 scripts/make_context_pack.py`, `git push`, click **Sync** in Claude Desktop Project and ChatGPT Desktop Project, and re-upload `dist/CONTEXT_PACK.md` to Gemini Notebook.
- **Before each supervisor meeting (7 Dec, 11 Jan):** build the supervisor deck from `docs/STATE.md`, `docs/decisions/`, and scripted results tables.

## 9. Guardrails
- The brief permits AI use, but you must be able to explain everything and cite a source for every non-trivial claim. Keep `docs/ai-use-log.md` up to date, and merge no code that you have not read and run yourself.
- Never put Siemens or employer data into any external tool. Check the terms before uploading unpublished drafts to third-party reviewers.
- Never commit API keys or `.env` files to Git, and keep `ANTHROPIC_API_KEY` unset globally so Claude Code does not silently bill your API key during Pro sessions.
- The workflow must not depend on any single model. If a model changes, only §2 changes.# Thesis AI workflow and model playbook

*Version 3 of 5 Dec 2026 (updated for Claude Pro + Anthropic API key, VS Code multi-agent setup, GitHub `CONTEXT_PACK.md` sync, and the 31 Jan 2027 submission deadline). Model names and plan limits change every month, so check §2 before relying on a specific model.*

## 0. Three rules
1. **The repo is the memory, and chats are disposable.** A decision exists only once it is a file in `docs/decisions/`.
2. **Fable decides, other models attack, the PDFs settle disputes, and you sign off.**
3. **Every tool reads the same context.** Agents working in the repo read `AGENTS.md`. Chat UIs get `dist/CONTEXT_PACK.md`, which is generated from the repo and tracked in Git.

## 1. Architecture: one source of truth

```text
                  Private GitHub repo "Validation-of-AI-Generated-Optimization-Models"
                  AGENTS.md · docs/STATE.md · docs/decisions/ · docs/literature/ · src/ · thesis/
        ┌──────────────────────────┬──────────────────┬────────────────────┬─────────────────────┐
   Claude Code (VS Code)        Codex (VS Code)    Antigravity          Copilot (VS Code)
   CLAUDE.md→AGENTS.md          AGENTS.md          AGENTS.md/GEMINI.md  copilot-instructions→AGENTS.md
   (Pro default: Sonnet/Opus;   (ChatGPT Plus)     (Google Pro)
    API key: Fable 5.2 / Opus)
                                       │
              scripts/make_context_pack.py → dist/CONTEXT_PACK.md (tracked via !dist/CONTEXT_PACK.md)
        ┌──────────────────────────┬──────────────────────┬──────────────────────────┐
   Claude Desktop Project       ChatGPT Desktop Project    Gemini Notebook
   "Masters Thesis" (GitHub)    "Thesis" (GitHub)          (pack + all paper PDFs)
        └────────── end every chat with a REPO UPDATE block → commit ──────────┘
```

**What to set up in each tool**

| Tool | Setup | Rule |
|---|---|---|
| Claude Code (VS Code / terminal — Pro + API key) | Run in the repo root. `CLAUDE.md` imports `AGENTS.md`. Stay logged into **Pro** via `/login` by default; invoke **Fable 5.2** (or API Opus) via your API key only for targeted sessions (see §3). | Main place for Fable decision/soundness sessions (API) and implementation/drafting (Pro) |
| Codex (VS Code / CLI — ChatGPT Plus) | Reads `AGENTS.md` natively | Co-implementer and code reviewer (absorbs daily coding load off Claude Pro) |
| Antigravity (VS Code / CLI — Google Pro) | Reads `AGENTS.md` or `GEMINI.md` from the workspace up to the repo root | Third coding agent (used actively when Claude Pro or Codex limits tighten) |
| Copilot (VS Code) | `.github/copilot-instructions.md` points to `AGENTS.md` | Inline completion only |
| Claude Project "Masters Thesis" (Pro account) | Connected to GitHub syncing **only `dist/CONTEXT_PACK.md`**; keep paper PDFs uploaded in Project Knowledge. Click **Sync** after `git push`. | Decks, quick questions about the papers |
| ChatGPT Project "Thesis" (Plus account) | Connected to GitHub syncing **only `dist/CONTEXT_PACK.md`** with the instruction: "Read CONTEXT_PACK.md first; end with a REPO UPDATE block." Click **Sync** after `git push`. | Red-team and Deep Research only. Don't rely on ChatGPT memory for decisions. |
| Gemini Notebook (formerly NotebookLM) | One notebook with every paper PDF and `dist/CONTEXT_PACK.md` as sources (re-upload pack after major updates) | Settles "what does paper X actually say?" |

Don't keep separate projects with their own state, and never sync `src/` or `results/` into desktop Projects. A container holds only copies of the pack and the PDFs. Run only one active coding agent on the working tree at a time; review, test, and commit before switching agents.

## 2. Which model for what

| Job | Primary | Second opinion, or why |
|---|---|---|
| Big decisions: contribution, RQ, benchmark design, experiment protocol, threats to validity | **Fable 5.2** (Anthropic API key, Claude Code in the repo) | Red-team with GPT-6 Sol (Extra High) and Gemini 4 Argon. Different model families make partly different mistakes. |
| Soundness of math: tests, mutation operators, equivalent mutants, V4 validity arguments | **Fable 5.2** (Anthropic API key), then confirm with small solver experiments | GPT-6 Sol (Extra High) |
| Finding literature | ChatGPT Deep Research (in Work) **plus** Claude Research or Gemini Deep Research, run in parallel; Semantic Scholar or Scholar alerts | Merge the results. Confirm every hit exists before it enters the matrix. |
| "What exactly does paper X claim?" | **Gemini Notebook** over all the PDFs | Answers with quote and page; resolves disputes between models |
| Paper notes and matrix rows | Claude Code on Pro (Sonnet 5.5 / Opus 5.5) or Codex reading PDFs in `docs/literature/papers/` | Spot-check against the PDF. Read the 8–10 core papers fully yourself. |
| Implementation | **Codex** (GPT-6.1 Sol or Terra) and **Claude Code on Pro** (Sonnet 5.5 default; Opus 5.5 for complex logic) | Cross-review diffs with the other agent. Use **Antigravity** as third implementer. Fable (API) only for hard design or debugging. |
| Automated experiment runs (candidate generation, V6, V6r) | Anthropic API key (use Batch API where possible for bulk V6/V6r calls) + other generator APIs | Log exact model names, versions, temperatures, and token costs at run time (D-005). |
| Drafting thesis text | Claude Code on Pro (Opus 5.5 / Sonnet 5.5), starting from your own notes | You rewrite in your own voice so you can defend it orally |
| Reviewing drafts for logic gaps and math errors | Google **Deep Review** (free, 2 reviews per week) **plus** the Fable prompt `X_examiner_review` (API key) | Check the privacy terms before uploading an unpublished draft |
| Supervisor decks | Claude Project "Masters Thesis" (FAU template pipeline) | — |
| References | **Zotero with Better BibTeX**, auto-exporting `docs/literature/refs.bib` | Never let an LLM write BibTeX from memory |

**The lineup as of Dec 2026.** Anthropic: Fable 5.2 at the top, with Opus 5.5 and Sonnet 5.5 below it (accessible via Anthropic API key; Sonnet 5.5 / Opus 5.5 included in Claude Pro). ChatGPT Plus: regular Chat runs GPT-6 Sol (from Instant up to Extra High reasoning); Work and Codex offer GPT-6.1 Sol and GPT-6.1 Terra; Deep Research runs in Work. Google Pro: Antigravity coding agent, Gemini 4 Argon in the Gemini app; NotebookLM has been renamed Gemini Notebook; Deep Review is a separate free tool from Google Research.

## 3. Using Fable 5.2 well (Anthropic API key + Claude Pro guardrails)

### Access, billing precedence, and cost
- **Claude Max is currently unavailable.** Your Claude usage is split between your flat-rate **Claude Pro** plan and your pay-as-you-go **Anthropic API key** (which provides access to Fable 5.2, Opus 5.5, and other Claude models).
- **Claude Pro (default for Claude Code and Claude Desktop):** Web, Desktop, and Claude Code share the same rolling 5-hour and weekly limits. Default to Sonnet 5.5 in Claude Code for routine tasks and run `/clear` between tasks to conserve quota.
- **Anthropic API key (dedicated for Fable 5.2, overflow Opus, and automated V6/V6r runs):** Billed per token at API rates (check Console billing and set a hard monthly spend limit).
- **Critical billing guardrail:** Claude Code checks `ANTHROPIC_API_KEY` *before* your Pro `/login` session—including inside a project `.env` file.
  - **Never** export `ANTHROPIC_API_KEY` globally in `~/.zshrc`/`~/.bashrc`, and **never** name a variable `ANTHROPIC_API_KEY` inside a repository `.env` file (use e.g. `THESIS_ANTHROPIC_API_KEY` for experiment scripts).
  - Run `/status` inside Claude Code whenever unsure to verify whether Pro or API billing is active.
  - Launch API-backed Fable sessions explicitly per terminal invocation so only that session bills the API key:
    ```bash
    ANTHROPIC_API_KEY="$(cat ~/.secrets/anthropic_key)" claude --model <fable-5.2-model-id>
    ```

### When to use Fable, and when not to
- **Use it for:** decisions D0–D5; adjudicating disagreements raised in red-team; formal family/mutant specs (`S_family_spec`); soundness of V4 relations, tests, and mutation operators; hard debugging of validator logic; threats to validity; examiner-style review of the exposé and key chapters (`X_examiner_review`).
- **Don't use it for:** paper summaries, boilerplate code, unit tests, formatting, deck styling, BibTeX, rewording. Codex, Antigravity, and Sonnet/Opus on Pro handle these without API spend.

### Session recipe
1. Start a **new session for each decision**, and finish it in one sitting so API prompt caching stays warm. Long threads that mix decisions dilute the context.
2. Paste `docs/prompts/fable/00_session_opener.md`, then the target prompt.
3. Let Fable restate the problem and list its assumptions. Answer at most 3 blocking questions.
4. Require options, weighted criteria, a recommendation with confidence, the strongest counter-argument, and **kill criteria**.
5. Require page references for every claim about a paper, then confirm the disputed ones in Gemini Notebook (`docs/prompts/cross-model/claim_check.md`).
6. Use the highest effort or thinking setting your client offers.
7. The output is the decision file (status: proposed) plus a `REPO UPDATE`. Commit and close the session.

### Decision sequence
`D0 literature map → D1 contribution → D2 RQ → D3 benchmark and taxonomy → D4 experiment protocol → D5 plan`, then `W` every Monday (Opus/Sonnet on Pro unless a kill criterion fired) and `X` for each chapter or the exposé.
Fable budget: about 2 sessions a week during core design/validation weeks, then about 1 a week for reviews.

## 4. Cross-model protocol for the big decisions (D1, D2, D4)
1. Fable writes the memo (`D-00x`, status: proposed).
2. Give `dist/CONTEXT_PACK.md` and the memo to **GPT-6 Sol (Extra High)** and **Gemini 4 Argon**, each in a fresh chat, using `docs/prompts/cross-model/redteam.md`.
3. Settle factual disputes about papers in **Gemini Notebook** against the PDFs. The PDF is the ground truth.
4. Go back to Fable (API key) and have it adjudicate each red-team point (accept or reject, with a reason). Record this in the decision file.
5. **You decide.** Set the status to accepted, update `docs/STATE.md`, and tell the supervisors if the scope changes.

Models agreeing does not prove anything. Models disagreeing is a cheap signal that something needs checking.

## 5. Literature pipeline
- **Zotero with Better BibTeX** for PDFs and references, auto-exporting to `docs/literature/refs.bib`. Mirror the raw PDFs into `docs/literature/papers/` (gitignored `*.pdf`) so that local agents can read them; store tracked Markdown paper summaries and checks in `docs/literature/notes/`.
- **Fetch first:** ReLoop, TriVAL, OptArgus, ORGEval, OptiLoop, the VRP constraint-injection paper, DualSchool, NL4Opt, ORLM/IndustryOR, OptMATH, ConstraintBench. IDs are in `docs/literature/matrix.csv` (taken from reference lists, so confirm each on arXiv).
- **Forward citations** of Li & Hai, ReLoop, Opt-Verifier, OptArgus, ORSMT, and Zadorojniy et al., plus keyword alerts. Several close competitors appeared between May and October 2026.
- **A monthly sweep in two tools** (`docs/prompts/cross-model/lit_sweep.md`).
- **Literature freeze for writing on 15 Dec 2026.** After that, only watch the alerts for direct competitors.

## 6. Contribution and positioning
Decided in `docs/decisions/D-001-contribution.md` (status: proposed). The evidence is in `docs/literature/positioning_map.md`.

In short: the thesis builds a test-driven validation framework for parameterized MILP models with binary and logical structure. It measures, per error class, what instance-based solver tests, reference-free relations, solution audits and an LLM critic detect. Error-targeted test instances are the method under study.

Version 1 of this section was corrected on 16 Nov 2026:
- Li & Hai's 56.1% is for annotated mode, which needs a declared formulation. Without it, pooled detection is 29.2% and omissions are undetected.
- Their corpora have no binary, fixed-charge or linking structure, so the overlap with MILP-specific errors is small.
- OptArgus already offers a taxonomy and an injected-error benchmark; FLARE, EquivaMap, VeriSimpl, SemOPT and ORSMT were missing from the first map.

K1 check of 16 Nov 2026 (`docs/literature/notes/K1-check-2026-11-16.md`): OptArgus and ORSMT were read in full, FLARE and ReLoop v1 through an assisted read. None reports detection per error class for instance-based tests on models with binary, linking or big-M structure, so the direction stands. Three things changed: the taxonomy is presented as a testable subset of OptArgus's 83 types; that value agreement hides errors is treated as established and only replicated; the protocol gains probes of the feasible region in both directions and two comparators (a ReLoop-style presence test and a critic that sees the reference).

## 7. Plan to submission (5 Dec 2026 – 31 Jan 2027)
See `docs/decisions/D-006-plan.md` for the risk register and full details. All milestones from D-006 are retained below and aligned to the **Mon 7 Dec** and **Mon 11 Jan** professor meetings and the **Sun 31 Jan 2027** submission deadline.

Remaining Fable tasks: adjudicate red-team findings (`A_adjudicate_redteam`), specify the F1 mutant catalogue (`S_family_spec`), write the validity arguments for the V4 reference-free relations, and run examiner reviews of chapters (`X_examiner_review`).

| Window | Deliverables & Milestones | Definition of Done / Touchpoint |
|---|---|---|
| **5–7 Dec** | Sync `WORKFLOW.md` and `dist/CONTEXT_PACK.md` via GitHub. Red-team D-001 and D-002 (GPT-6 Sol Extra High + Gemini 4 Argon). Prepare positioning note (`docs/meetings/2026-11-17-positioning-note.md`) and D-001 to D-006 overview. | **Mon 7 Dec — Professor Meeting:** align on positioning, D-001 to D-004, and evaluation scope (gate K4). |
| **8–14 Dec** | Close K1: read camera-ready FLARE, latest ReLoop, and SemOPT in full; verify assisted-read numbers in Gemini Notebook. Adjudicate red-team with Fable; accept or revise D-001 and D-002. Inspect FormulationBench (warehouse location) and RetailOpt-190 (2 hours each). Run Fable `S_family_spec` for F1. Build F1-base: reference model, interface, profiles R and P1–P4, first 10 mutants, V0–V2, oracle pool. | D-001 and D-002 accepted or revised; K1 closed. `pytest` green; one command prints the F1-base detection table. |
| **15–21 Dec** | **Literature freeze (15 Dec).** Build F1 variants (F1-a, F1-b, F1-c) and negative controls (including FormulationBench controls where matching). Build F2 base, variants (F2-a, F2-b, F2-c), and negative controls. Implement profiles P5–P7, V3, cross-injection X, requirement rows with separation probe S and witnesses W. Complete `mutants.yaml` for F1 and F2. Write 1–2 pages of thesis text (taxonomy and benchmark). | Every MUST mutant is separated by the oracle pool or documented as equivalent. D-003 and D-004 accepted. |
| **22–28 Dec** | Build V4 with Fable validity notes and V5 procedural checkers. Implement V4-R (ReLoop-style presence test); spend half a day trying ORSMT's public checker on F1-base. Build generation harness and generate 120 LLM candidates (8 specs × 3 generators × 5 samples). Run pilot. Write 1–2 pages of thesis text (validators). | Kill criteria K2 and K3 checked. D-005 frozen as `protocol-v1`. |
| **29 Dec – 4 Jan** | Run V6 and V6r (critic with reference), plus critic sensitivity check. Hand-label faulty LLM-generated candidates (flag 20% for consistency relabeling). Execute Full Run 1 and statistics scripts. Build and run F3 (single-machine scheduling with release dates and variants) once F1 and F2 are complete, plus optional COULD checks (RetailOpt-190 / OPT-Engine external check, LLM-written checker). | Results table regenerates from raw outputs with one command. |
| **5–11 Jan** | Run ablations (leave-one-profile-out, value vs. X vs. X/S/W, critic 1 vs. 5 samples) and 20% relabeling consistency check. Complete analysis, failure analysis, and scripted figures. Draft Methods, Experimental Setup, Related Work (from positioning map), and Results. Build supervisor update deck from `STATE.md` and results. | Every figure has a script. **Mon 11 Jan — Professor Meeting:** review results snapshot, failure analysis, and open questions for Discussion. |
| **12–24 Jan** | Incorporate 11 Jan supervisor feedback. Complete full draft: Results, Introduction, Discussion, Limitations, Threats to Validity, and Conclusion. Run Google Deep Review and Fable `X_examiner_review` on chapters. | Full end-to-end thesis draft reviewed. |
| **25–31 Jan** | Rewrite/edit in your own voice for oral defense. Finalize Zotero/`docs/literature/refs.bib`, `docs/ai-use-log.md`, repo polish, and Docker reproducibility setup. | **Sun 31 Jan 2027 — Final Master's Thesis Submission.** |

**Scope tiers and fallback cut order (unchanged from D-005 / D-006):**
- **MUST:** F1 and F2; mutants and negative controls; V0–V4, probes X, S and W, V5 checker, V6; LLM-generated candidates from at least two generators; detectability matrix with false alarms and miss attribution.
- **SHOULD:** F3; third generator; V4-R (ReLoop-style presence test); V6r (critic with reference); negative controls from FormulationBench; ablations.
- **COULD:** LLM-written checker; ORSMT's checker as exact comparison on a subset; RetailOpt-190 archetype or OPT-Engine class as external check; demo interface.
- **Cut order only if behind schedule:** `F3 → V6r → V4-R → third generator → critic sensitivity check → ablations`. Do not shrink the negative controls or the LLM-generated population.

## 8. Weekly rhythm
- **Monday:** run checkpoint `W` (Opus/Sonnet on Pro unless a kill criterion fired) and update `docs/STATE.md`.
- **Daily:** implement in VS Code with Codex, Claude Code (Pro), or Antigravity; cross-review diffs with a second agent; run tests yourself; commit with small `docs/STATE.md` and `docs/ai-use-log.md` updates.
- **Friday (and after major commits):** write 1–2 pages of thesis text from the week's work. Run `python3 scripts/make_context_pack.py`, `git push`, click **Sync** in Claude Desktop Project and ChatGPT Desktop Project, and re-upload `dist/CONTEXT_PACK.md` to Gemini Notebook.
- **Before each supervisor meeting (7 Dec, 11 Jan):** build the supervisor deck from `docs/STATE.md`, `docs/decisions/`, and scripted results tables.

## 9. Guardrails
- The brief permits AI use, but you must be able to explain everything and cite a source for every non-trivial claim. Keep `docs/ai-use-log.md` up to date, and merge no code that you have not read and run yourself.
- Never put Siemens or employer data into any external tool. Check the terms before uploading unpublished drafts to third-party reviewers.
- Never commit API keys or `.env` files to Git, and keep `ANTHROPIC_API_KEY` unset globally so Claude Code does not silently bill your API key during Pro sessions.
- The workflow must not depend on any single model. If a model changes, only §2 changes.