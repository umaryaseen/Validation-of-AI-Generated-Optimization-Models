# S: Formal specification of a problem family and its mutant catalogue (Fable)

Paste the session opener first. Inputs: D-003, D-004, D-005. Family: <F1 | F2 | F3>.

Write `docs/specs/<family>.md` with:

1. **Reference model** for the base specification and each variant: sets, parameters with domains, variables with domains, objective, constraints with names, assumptions, input schema and decision names.
2. **Negative controls** (N1–N5 where applicable): the changed formulation and a short argument that it has the same optimal decisions, or the same optimal value, as the reference. State exactly which of the two holds and under which data conditions.
3. **Mutant catalogue.** For each class of D-004 and each site where it applies:
   - the changed constraint or domain, written out;
   - an argument that the mutant is not equivalent to the reference, or the data conditions under which it is equivalent;
   - the instance condition that makes the difference visible in the optimal value, in the optimal decisions, or only through cross-injection;
   - one small instance, worked by hand, that reveals it.
4. **Relations for V4.** For each candidate relation and each variant: valid (with argument), invalid (with counterexample), or unknown. Only "valid" relations may be implemented.
5. **Checker requirements for V5:** the list of requirements a returned solution must satisfy, in plain language, each traceable to a sentence of the specification text.

Rules: no step may rest on "obviously". Where an argument needs a result from the literature, name it and mark where a citation is needed. Flag anything Umar should verify with a small solver experiment.
