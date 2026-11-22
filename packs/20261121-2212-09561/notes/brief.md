# Brief: Self-verification framework figure

**Message**: An LLM first reasons forward with CoT and samples several candidate answers; then it verifies each candidate backward — turning it into a conclusion, masking an original condition and re-predicting it — and picks the candidate with the highest verification score.

**Shows** (concrete worked example throughout, short snippets; no math anywhere, per user):
- Step 1 — Forward Reasoning
  - Question (input): a question card with its conditions (facts) and the question clause — the Jackie / Adam apples example; condition value "10" visible.
  - CoT prompts (data): a stack of few-shot question / chain-of-thought / answer examples.
  - LLM (sampling decoding) (module): robot / model block; sampled several times.
  - Candidate answers (data): two diverging reasoning chains ending in A1 = "18" and A2 = "2".
- Step 2 — Backward Verification
  - Rewritten conclusion (operation): candidate becomes a declarative condition, e.g. "Jackie has 18 apples more than Adam", highlighted in incarnadine/rose (the new condition).
  - Condition Mask Verification (operation): a number condition masked as "X", question "What is the answer of 'X'?".
  - LLM (self-verification) (module): same LLM re-predicts the masked value, repeated several times (sampled).
  - Verification score (operation): match predictions with the masked value "10"; A1 score 1, A2 score 4 (tally marks / bars).
  - Final answer (output): A2 = "2", highest score, check mark.
- Left to caption: True-False Item Verification (TFV), all formulas (P(y|C,X), Score definition, argmax), symbols K, P, f_Y.

**Composition**: left to right, two stages (Step 1 Forward Reasoning, Step 2 Backward Verification), step 2 is the contribution and is widest. Aspect ratio 16:9 (1.78), printed 17.5 cm wide. Four directions: stage panels, pipeline with inset (inset on backward verification), stacked rows (forward band above backward band), method-shaped (U-shaped loop back to the same LLM).

**Look**: illustrative explainer style; text snippets in cards / chat bubbles, robot icon for the LLM, apples icons for the example, a masked slot drawn as a highlighted "X" box, scores as tally bars. Palette: soft blue for forward reasoning, soft green for backward verification, rose for the rewritten conclusion (new condition), gold accent on the winning final answer; candidate A1 muted red-ish, A2 green-ish. Light shadows, pale cards.

**Constraints**: only CMV (no TFV branch); no LaTeX/formulas; use the paper's terms; both steps use the same LLM (no second model).

**Related figures**: filled in after exemplars are chosen.
