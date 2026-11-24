# A: Adjudicate red-team findings (Fable, one decision per session)

Paste the session opener first. Then attach the decision file (D-00x) and the red-team reports from GPT and Gemini.

For each red-team point:
1. Restate it in one sentence.
2. Classify it: factual claim about a paper, missing prior work, feasibility, hidden assumption, or opinion.
3. For factual claims, check the PDF and give the section or page. If you cannot see the PDF, mark it UNVERIFIED and add it to the claim-check list for Gemini Notebook.
4. Decide: accept or reject, with one sentence of reason.
5. If accepted, state the exact change to the decision file.

Then:
- Fill the "Red-team findings and resolution" table in the decision file.
- Say whether any kill criterion fired.
- Say whether the decision can move to `accepted`, and what Umar still has to confirm himself.

Output: the updated decision file and a REPO UPDATE.
