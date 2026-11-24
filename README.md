# Thesis repo: Validation of AI-Generated Optimization Models

This is the single source of truth for the thesis and for every AI tool that works on it.

## Start here
1. `AGENTS.md`: context and rules that every agent reads
2. `docs/STATE.md`: where things stand (one page)
3. `docs/WORKFLOW.md`: which tool or model to use for what, how to use Fable 5.2, and the plan to 31 Dec

## Setup (about 15 minutes)
```bash
git init && git add . && git commit -m "Thesis context kit"
gh repo create thesis --private --source=. --push
python scripts/make_context_pack.py        # creates dist/CONTEXT_PACK.md for chat UIs
```
- **Claude Code** (Max account): run `claude` in the repo root, then `/model` to choose Fable for decision sessions.
- **Codex** and **Antigravity** read `AGENTS.md` automatically.
- **Claude Project, ChatGPT project, Gemini Notebook:** upload `dist/CONTEXT_PACK.md` and replace it weekly.
- **Zotero:** set Better BibTeX to auto-export to `docs/literature/refs.bib`, and copy the PDFs to `docs/literature/papers/`.

## Prompts
- `docs/prompts/fable/`: the session opener, decision prompts D0–D5, weekly checkpoint W, examiner review X
- `docs/prompts/cross-model/`: red-team, claim check, end-of-chat REPO UPDATE, monthly literature sweep
