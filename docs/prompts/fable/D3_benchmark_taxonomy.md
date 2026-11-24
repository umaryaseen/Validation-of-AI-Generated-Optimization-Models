# D3: Benchmark, problem families, error taxonomy, mutation operators

**Prerequisites:** D-001 and D-002 are accepted.

1. **Problem families.** Choose 2–3 MILP families. For each, explain why it was chosen (relevance, and structural variety such as logical constraints, big-M constants and linking constraints), where the natural-language descriptions and reference models come from (an existing benchmark or our own), the plan for generating instances, and the size range.
2. **Sources.** Evaluate candidate sources (for example NL4Opt, IndustryOR, OptMATH, OPT-Engine, OptiBench or our own) on license, label quality (label noise is reported by Li & Hai and by Chen et al.), share of MILP problems and whether reference formulations exist as code. Cite only facts you can verify and mark everything else unknown.
3. **Error taxonomy.** Make it hierarchical, mutually exclusive at the leaf level and mapped to the brief's list. For each leaf, give:
   - a definition and an example in one of the chosen families
   - the mutation operator that injects the error (applied to the model or its intermediate representation, not to the text)
   - whether the mutated model is guaranteed to be semantically different, and how we detect **equivalent mutants**
4. **Ground truth.** Explain how each benchmark item gets a verified label (reference model plus instances plus solver check). Add real LLM-generated models to the injected errors, and give a protocol for labeling real LLM errors with a time estimate.
5. **Size.** Estimate base problems × mutants × LLM generations, and the labeling effort in hours. Keep it feasible.

**Output:** `docs/decisions/D-003-benchmark.md` and `docs/decisions/D-004-taxonomy.md`
