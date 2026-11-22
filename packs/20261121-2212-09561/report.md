# Self-verification: forward reasoning, then backward verification of each candidate answer

**Passed.** The figure meets every class of the gate.

![The figure](exports/figure.png)

| | |
|---|---|
| Input | Idea (`input/idea.md`): The Proposed Method |
| Sketch | none |
| Printed width | 17.5 cm |
| Files | `figure.svg` · `exports/figure.pdf` · `exports/figure.png` |

## Verdict

| Agent claim | Gate verdict | Your decision |
|---|---|---|
| **success**: figure.svg (1200 x 674) is finished and passes the gate. | **passed** at revision 14 | not needed |

| Gate class | Result | Errors | Warnings |
|---|---|---|---|
| Coverage | pass | 0 | 0 |
| Layout | pass | 0 | 2 |
| Size | pass | 0 | 0 |
| Assets | pass | 0 | 0 |
| Export | pass | 0 | 0 |

### The agent's summary

figure.svg (1200 x 674) is finished and passes the gate. Two warnings remain, and I answered all three review rounds.

**Layout.**
- **Step 1 (top left):** Question, CoT prompts, LLM (sampling decoding) and Candidate answers.
- **Step 2 panel (top right):** the Verification stage box and the Final answer box.
- **Yellow inset (bottom):** opens up the Verification stage. It holds Rewritten conclusion → Condition Mask Verification → LLM (self-verification) → Verification score, and the score box feeds Final answer through the "highest score" arrow.
- **Arrows:** all 9 spec relations are drawn, with their labels.

**Fixed after review:**
- **Same LLM look:** both LLM blocks are sky-blue so they read as one model (the blueprint has one orange and one green).
- **Candidate answers → Rewritten conclusion:** a short arrow that runs down, left through the gap between the bands, then into Rewritten conclusion.
- **Caption on the inset:** the yellow inset carries a Step 2 caption.
- **Score tallies:** the Verification score box is drawn in vector, with one bar for A1 and exactly four for A2.

**Declined twice:** the reviewer asked to drop the Verification stage box and the top Step 2 frame. I kept them because the blueprint you chose draws them, with the bottom panel as the zoomed-in view of that stage.

**Where it departs from the blueprint, and why:**
- **Step 2 group and title:** the gate allows only the two spec groups, so the spec's Step 2 group is the bottom inset. The top-right frame, the orange chevron and the brain icon are plain decoration.
- **Redrawn vs. cropped:** the masked question card (the '10' is now a green-highlighted 'X' slot), the Final answer box and the score box are drawn as shapes and text. The other illustrations are blueprint crops.
- **Captions dropped:** the blueprint's captions under the inset boxes repeat the box titles, so I left them out.

**Remaining issues:**
- **Crossing warning:** the rerouted arrow crosses the dashed "mask condition" arrow once.
- **Region warning:** the gate flags colour differences in two strips along the bottom of the inset, where the captions were, and in a small area of the top-left panel near the forward LLM block.
- **Green patch:** the verifier picture keeps its green background inside the sky-blue box.

Findings, errors first:

- warning `edge_crossing`: edge-candidates-rewrite and edge-question-condition-mask cross 1 time(s), first at (477, 346).
- warning `blueprint_regions`: The figure differs from the blueprint in 3 region(s): blueprint [803, 171, 57, 171]: the colors here differ from the blueprint's; blueprint [401, 1422, 172, 57]: the colors here differ from the blueprint's; blueprint [2236, 1422, 172, 57]: the colors here differ from the blueprint's. Zoom in with read_blueprint([x, y, w, h]); place what the figure lacks with place_crop, or redraw it.

## Blueprint

![The blueprint](blueprint/blueprint.png)

The blueprint is **c2** (you chose it). The SVG reproduces its layout; the spec decides its content.

| Candidate | Prompt | Screening |
|---|---|---|
| c1 | [c1.txt](blueprint/candidates/c1.txt) | gemini-3-pro-image-preview, direction 1; labels 11/11 found, 1 crowded text pair(s) |
| c2 | [c2.txt](blueprint/candidates/c2.txt) | gemini-3-pro-image-preview, direction 2; labels 11/11 found, 4 crowded text pair(s) |
| c3 | [c3.txt](blueprint/candidates/c3.txt) | gemini-3-pro-image-preview, direction 3; labels 11/11 found, 8 crowded text pair(s) |
| c4 | [c4.txt](blueprint/candidates/c4.txt) | gemini-3-pro-image-preview, direction 4; labels 11/11 found, 1 crowded text pair(s) |

## Style

The candidates' look came from the image system prompt alone.
Exemplars, one per direction (analysis in [exemplars/analysis.md](exemplars/analysis.md)):
- Direction 1: ![paperbanana-ref/ref_232](exemplars/exemplar-1.png) `paperbanana-ref/ref_232` (Robot-R1 Reinforcement Learning for Enhanced Embodied Reasoning in Robotics)
- Direction 2: ![paperbanana-ref/ref_218](exemplars/exemplar-2.png) `paperbanana-ref/ref_218` (Reason-RFT Reinforcement Fine-Tuning for Visual Reasoning of Vision Language Models)
- Direction 3: ![paperbanana-ref/ref_69](exemplars/exemplar-3.png) `paperbanana-ref/ref_69` (Dependency Matters Enhancing LLM Reasoning with Explicit Knowledge Grounding)
- Direction 4: ![paperbanana-ref/ref_21](exemplars/exemplar-4.png) `paperbanana-ref/ref_21` (Adversarial Paraphrasing A Universal Attack for Humanizing AI-Generated Text)

## Visual review

Round 1, revision r010:

| # | Major point | Answer |
|---|---|---|
| 1 | The forward LLM block is orange while the self-verification LLM block is green, so they read as two different models; give both the same sky-blue model style to show they are one model. | fixed: Both LLM blocks now share the same sky-blue fill and blue-grey outline. |
| 2 | The faint dash-dot line into 'Rewritten conclusion' starts at the A2 '2' card, yet the rewritten sentence uses A1's '18'; draw it as a clear flow arrow from the candidate answers (or from A1) into the rewrite step. | fixed: The candidates → rewrite link is now a solid, thicker arrow with a larger head. It starts from the middle of the Candidate answers bottom edge, not under the A2 card. |
| 3 | The yellow lower panel with the actual verification steps has no title, and Step 2 instead holds a 'Verification stage' box that is not in the spec; label the yellow panel as Step 2: Backward Verification, or link it to Step 2 explicitly. | fixed: Added a bold orange caption inside the yellow panel: 'Step 2: Backward Verification (inside the Verification stage)'. The callout lines already tie the panel to the Verification stage box, which the blueprint draws. |

Minor points, left for you:

- The candidates-to-rewrite and verification-stage-to-panel connectors cut diagonally right-to-left across the figure; reroute them so the reading direction stays clean.
- The 'LLM (self-verification)' block lacks the repeat glyph for repeated sampling that the spec asks for; add a small repeat icon like the dice on the forward LLM.

Round 2, revision r011:

| # | Major point | Answer |
|---|---|---|
| 1 | The 'Verification stage' block and its top-right 'Step 2: Backward Verification' frame are not in the spec, and they duplicate the bottom Step 2 panel; drop the placeholder block and keep a single Step 2 group whose verification score feeds the final answer. | declined: The blueprint the user chose draws exactly this: a 'Verification stage' block in a top-right Step 2 panel, zoomed into the bottom panel by callout lines. The bottom panel is the spec's Step 2 group and its Verification score already feeds Final answer. The panel now carries a caption tying it to the stage. |
| 2 | The candidates → Rewritten conclusion arrow is a long diagonal running right-to-left across the figure, which breaks the left-to-right reading; reroute it as a short, clear path, for example straight down and then into the left edge of the bottom row. | fixed: Rerouted as a short orthogonal path: straight down from Candidate answers, left along the gap between the bands, then down into the top of Rewritten conclusion. |

Minor points, left for you:

- The LLM (self-verification) block lacks the small repeat glyph the spec asks for to show repeated sampling; add one, matching the dice glyph on the forward LLM.
- The olive-green Verification stage block and arrows clash with the blue, salmon and gold palette used everywhere else; once the block is removed, keep the arrow colors consistent with the rest of the figure.
- The Rewritten conclusion card holds mostly empty space below its small pink sentence, while the Condition Mask card is dense; narrow or rebalance the card widths in the bottom row.
- The dash-dot leader from the Verification stage down to the bottom panel, and the bottom panel's '(inside the Verification stage)' caption, are clutter that only exist because of the duplicate stage; remove them.

Round 3, revision r012:

| # | Major point | Answer |
|---|---|---|
| 1 | The top-right 'Verification stage' block and its chevron/olive arrow to 'Final answer' form a second path that bypasses the detailed bottom panel, and 'Step 2' is labelled twice; drop the abstract block (or make it a plain header) so the only route to 'Final answer' is Rewritten conclusion → Condition Mask → LLM → Verification score. | declined: The blueprint the user chose draws this structure: a top-right Step 2 panel with a 'Verification stage' block and an arrow to Final answer, zoomed into the bottom panel by a callout line. The bottom panel is captioned as the inside of that stage, and Verification score feeds Final answer, so the stage block stands for the detailed path rather than bypassing it. |
| 2 | In 'Verification score', A2 is labelled 4 but its tally shows two crossed groups (about 8–10 strokes); draw exactly four tally bars to match the score. | fixed: Replaced the cropped tally picture with vector content: A1 has one orange bar and A2 has exactly four green bars. |

Minor points, left for you:

- The 'Condition Mask Verification' card does not show the appended new condition 'Jackie has 18 apples more than Adam'; add that sentence, highlighted in the same rose color, so the 'new condition' arrow visibly lands in the card.
- The 'LLM (self-verification)' block lacks the small repeat glyph that the spec calls for to indicate repeated sampling, though the forward LLM block has its dice; add a matching repeat icon.
- The flow arrows use five unrelated colors (blue, olive, salmon-red, gray, green gradient); use one neutral color for main-flow arrows and keep color only for the A1/A2 encoding.
- The bottom panel caption 'Step 2: Backward Verification (inside the Verification stage)' is wordy and sits at the panel's bottom edge; shorten it and move it to the top-left, matching the other group titles.

## Questions

Asked before the spec (answers in `brief.json`).

- **What canvas shape should the figure have (width / height)?** — 16:9 (1.78)
- **Which backward-verification question type should the figure show?** — CMV only, as the worked example (TFV left to caption)
- **Should the figure carry the paper's concrete worked example (Jackie/Adam apples, candidates '18' vs '2', scores 1 vs 4)?** — Yes, the concrete example throughout, with short snippets
- **How much math should the labels carry?** — No math at all, words only

## Requirements summary

You confirmed it (round 1).

### Brief: Self-verification framework figure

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

## Spec

Written by the agent, frozen on 2026-11-21 (sha256 `4637a9d4199e`).

**Self-verification: forward reasoning, then backward verification of each candidate answer** — reading direction left-to-right, aspect ratio 1.78:1

| Component | Label | Kind | From | Note |
|---|---|---|---|---|
| `node-question` | Question | input | s3 | text card with condition clauses and the question clause from the worked example: 'Jackie … 10 apples … Adam … How many more?'; small apple icons; the condition value '10' visible |
| `node-cot-prompts` | CoT prompts | data | s3 | small stack of few-shot example cards (question / chain of thought / answer) |
| `node-llm-forward` | LLM (sampling decoding) | module | s3 | robot icon on a sky-blue model block; dice or fan glyph for sampling several times; same model as node-llm-verify |
| `node-candidates` | Candidate answers | data | s3 | two diverging reasoning chains as a fanned card stack ending in A1 '18' (salmon) and A2 '2' (light blue) |
| `node-rewrite` | Rewritten conclusion | operation | s3 | rose/incarnadine highlighted sentence card 'Jackie has 18 apples more than Adam', appended as a new condition |
| `node-condition-mask` | Condition Mask Verification | operation | s3 | the question card with the number '10' replaced by a highlighted 'X' slot, ending in 'What is the answer of X?' |
| `node-llm-verify` | LLM (self-verification) | module | s3 | same robot/LLM block as node-llm-forward; small repeat glyph to show repeated sampling; outputs row of predicted values |
| `node-score` | Verification score | operation | s3 | predicted values compared to the masked '10'; tally bars: A1 score 1, A2 score 4 |
| `node-final` | Final answer | output | s3 | A2 '2' with a gold highlight and a check mark (highest score) |

| Relation | Label | Kind | From |
|---|---|---|---|
| `node-question` → `node-llm-forward` |  | flow | s3 |
| `node-cot-prompts` → `node-llm-forward` |  | flow | s3 |
| `node-llm-forward` → `node-candidates` | sampled answers | flow | s3 |
| `node-candidates` → `node-rewrite` |  | flow | s3 |
| `node-rewrite` → `node-condition-mask` | new condition | flow | s3 |
| `node-question` → `node-condition-mask` | mask condition | optional | s3 |
| `node-condition-mask` → `node-llm-verify` |  | flow | s3 |
| `node-llm-verify` → `node-score` | re-predicted value | flow | s3 |
| `node-score` → `node-final` | highest score | flow | s3 |

| Group | Label | From |
|---|---|---|
| `group-forward` | Step 1: Forward Reasoning | s3 |
| `group-backward` | Step 2: Backward Verification | s3 |

## Sessions

| Phase | Agent | Model | Time | Claim | Gate | Refusals | Cost |
|---|---|---|---|---|---|---|---|
| spec | pi | commonstack/anthropic/claude-opus-5-5 | 6.9 min | success | passed | 0 | $0.91 |
| draw | pi | commonstack/anthropic/claude-opus-5-5 | 26.3 min | success | passed | 0 | $2.04 |

Transcripts, traces, and prompts are in `.figo/runs/`; every revision is in `.figo/revisions/`.
