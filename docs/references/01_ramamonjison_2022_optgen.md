# Ramamonjison et al. (2022) | OptGen

Rindra Ramamonjison et al. *Augmenting Operations Research with Auto-Formulation of Optimization Models From Problem Descriptions*. [EMNLP 2022 Industry Track, pp. 29–62](https://aclanthology.org/2022.emnlp-industry.4/).

## Research question and method

Can a system assist users in formulating LPs from natural-language word problems? A fine-tuned XLM-RoBERTa tagger extracts modeling entities. Prompt-guided BART with a copy mechanism generates structured declarations, which a deterministic parser converts into a canonical LP. The interface lets users accept, reject or edit suggested model components before solving (§§3–4).

## Evidence

The Linear Programming Word Problems (LPWP) dataset has 1,101 problems (713 train, 99 development, 289 test), with a mean of 2.08 variables and 2.83 constraints. All training samples come from source domains. On target domains, canonical declaration accuracy was 0.63 for OptGen, 0.45 for prompted Text-to-Table and 0.39 for unprompted Text-to-Table. Prompted Text-to-Table led on source domains (0.88 versus 0.60). Removing copying reduced OptGen's target score to 0.34 (§5, Tables 1–2).

## Limits

The study covers small LPs and evaluates agreement with canonical declarations. Its results provide limited evidence about behavior under data changes, equivalent alternative formulations or MILP-specific faults. Validation in the interface depends on user review (§§3, 5.2).

## Thesis use

Use OptGen to motivate an inspectable intermediate representation and a structural baseline. Pair declaration matching with behavioral checks that can expose the effects of wrong coefficients, missing constraints or mistaken domains.
