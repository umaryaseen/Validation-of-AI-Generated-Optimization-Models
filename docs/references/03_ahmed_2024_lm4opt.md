# Ahmed & Choudhury (2024) | LM4OPT

Tasnim Ahmed and Salimur Choudhury. *LM4OPT: Unveiling the Potential of Large Language Models in Formulating Mathematical Optimization Problems*. [INFOR 62(4), pp. 559–572](https://doi.org/10.1080/03155986.2024.2388452). Results below use [arXiv:2403.01342v1](https://arxiv.org/abs/2403.01342v1), the project PDF.

## Research question and method

How well do zero-shot prompting, one-shot prompting and fine-tuning translate LP word problems into mathematical formulations? The authors prompt GPT-3.5 (`gpt-3.5-turbo-0613`) and GPT-4 (`gpt-4-0613`), and fine-tune Llama-2-7B on GSM8K followed by NL4Opt with LoRA and noisy embeddings (NEFTune). Models generate an equation-based intermediate representation that a parser converts to canonical form for scoring.

## Evidence

On NL4Opt, the project preprint reports canonical-form F1 of 0.6330 for one-shot GPT-4, 0.6072 for zero-shot GPT-4, and 0.610 for the named-entity-assisted baseline. GPT-3.5 went from 0.4381 to 0.4928 with one example. The progressively tuned Llama-2-7B scored 0.1259 zero-shot and 0.1022 one-shot, versus 0.0036 for untuned zero-shot Llama-2-7B (Tables 2–3).

## Limits

The parser scored equivalent expressions differently in the authors' example of `largeShips <= smallShips` and `largeShips - smallShips <= 0`. Canonical-form F1 can reflect output formatting as well as formulation quality. The best Llama configuration combines progressive tuning and NEFTune. Table 3 omits a progressive-without-NEFTune condition, so the full interaction remains unmeasured.

## Thesis use

Include equivalent formulations as clean controls when testing a structural validator. Score parsing failures and semantic defects separately, and check solver behavior on input variants.
