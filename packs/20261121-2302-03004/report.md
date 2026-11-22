# Overview of NC-FSCIL: a fixed ETF classifier as the shared target across sessions

**Passed.** The figure meets every class of the gate.

![The figure](exports/figure.png)

| | |
|---|---|
| Input | Idea (`input/idea.md`): Method |
| Sketch | none |
| Printed width | 17.5 cm |
| Files | `figure.svg` · `exports/figure.pdf` · `exports/figure.png` |

## Verdict

| Agent claim | Gate verdict | Your decision |
|---|---|---|
| **success**: Gate passes with 0 errors and 3 warnings (edge crossing, layout drift, region differences). | **passed** at revision 36 | not needed |

| Gate class | Result | Errors | Warnings |
|---|---|---|---|
| Coverage | pass | 0 | 0 |
| Layout | pass | 0 | 3 |
| Size | pass | 0 | 0 |
| Assets | pass | 0 | 0 |
| Export | pass | 0 | 0 |

### The agent's summary

Gate passes with 0 errors and 3 warnings (edge crossing, layout drift, region differences). Review round 3: points 1 and 4 fixed; points 2 and 3 declined with reasons. The incremental row's projection, normalization and loss are crops with no edges of their own.

Findings, errors first:

- warning `edge_crossing`: edge-loss-projection and edge-normalize-prediction cross 1 time(s), first at (676, 263).
- warning `blueprint_fidelity`: 6 object(s) drifted from the blueprint's layout: node-etf (moved 5% of the width, overlap 0.51), node-projection (moved 3% of the width, overlap 0.48), node-feature (moved 2% of the width, overlap 0.32), node-memory (moved 1% of the width, overlap 0.45), node-normalize (moved 1% of the width, overlap 0.42), node-prediction (moved 0% of the width, overlap 0.22). Fine when it clears a gate error; otherwise move them back.
- warning `blueprint_regions`: The figure differs from the blueprint in 3 region(s): blueprint [1491, 910, 229, 114]: the figure draws something here that the blueprint does not; blueprint [803, 114, 287, 114]: the blueprint draws something here that the figure lacks; blueprint [860, 796, 229, 114]: the blueprint draws something here that the figure lacks. Zoom in with read_blueprint([x, y, w, h]); place what the figure lacks with place_crop, or redraw it.

## Blueprint

![The blueprint](blueprint/blueprint.png)

The blueprint is **c1** (you chose it). The SVG reproduces its layout; the spec decides its content.

| Candidate | Prompt | Screening |
|---|---|---|
| c1 | [c1.txt](blueprint/candidates/c1.txt) | gemini-3-pro-image-preview, direction 1; labels 8/11 found, missing node-input, node-feature, node-prediction, 1 crowded text pair(s) |
| c2 | [c2.txt](blueprint/candidates/c2.txt) | gemini-3-pro-image-preview, direction 2; labels 6/11 found, 2 misspelled or partial, missing node-input, node-feature, node-normalize, 2 crowded text pair(s) |
| c3 | [c3.txt](blueprint/candidates/c3.txt) | gemini-3-pro-image-preview, direction 3; labels 5/11 found, 2 misspelled or partial, missing node-input, node-feature, node-normalize, node-loss, 1 crowded text pair(s) |
| c4 | [c4.txt](blueprint/candidates/c4.txt) | gemini-3-pro-image-preview, direction 4; labels 7/11 found, missing node-input, node-feature, node-normalize, node-prediction |

## Style

The candidates' look came from the image system prompt alone.
Exemplars, one per direction (analysis in [exemplars/analysis.md](exemplars/analysis.md)):
- Direction 1: ![paperbanana-ref/ref_104](exemplars/exemplar-1.png) `paperbanana-ref/ref_104` (From Pretraining to Pathology How Noise Leads to Catastrophic Inheritance in Medical Models)
- Direction 2: ![figurebench-dev/2401.08977](exemplars/exemplar-2.png) `figurebench-dev/2401.08977` (arXiv:2401.08977)
- Direction 3: ![figurebench-dev/2408.17052](exemplars/exemplar-3.png) `figurebench-dev/2408.17052` (arXiv:2408.17052)
- Direction 4: ![paperbanana-ref/ref_248](exemplars/exemplar-4.png) `paperbanana-ref/ref_248` (Self-Training with Dynamic Weighting for Robust Gradual Domain Adaptation)

## Icons and generated pictures

| Id | Kind | Source |
|---|---|---|
| icon-flame-backbone | icon | tabler/flame |
| icon-flame-projection | icon | tabler/flame |
| icon-flame-loss | icon | tabler/flame |
| icon-snow-backbone | icon | tabler/snowflake |
| icon-flame-transfer | icon | tabler/flame |
| icon-flame-inc-projection | icon | tabler/flame |

## Visual review

Round 1, revision r031:

| # | Major point | Answer |
|---|---|---|
| 1 | The 'evaluation' dashed line from the ℓ2 normalization output runs a long way around the ETF and into the output-class icon, and it looks as if it starts at the base-session sphere and ends at an unlabeled arrowhead. Route it from the incremental-session normalization/μ̂ to the argmax output with a visible label, and give the ETF→prediction arrow its own clear path. | declined: The spec's normalize→prediction edge must start at node-normalize; the blueprint has no such arrow. It stays a labeled dashed route; I enlarged the 'evaluation' label. |
| 2 | The 'update' feedback arrow is a thin dashed line that runs from the loss into the projection layer, and the 'Model Transfer' arrow is a thick blue arrow that crosses the group boundary and ends at the incremental projection layer. Together they read as the same kind of flow, so the trainable/frozen story is hard to follow. Give the update and transfer arrows distinct, labeled styles. | fixed: The update arrow is now dark-red dashed with a larger red label, distinct from the thick blue Model Transfer arrow, which keeps its label. |
| 3 | The memory cylinder feeds the projection layer through a thin grey line that joins the base-session projection input from below, and it has no 'old-class features' label. It looks as if memory connects to the base projection layer. Label the line and attach it only to the incremental projection layer. | fixed: Added an 'old-class features' label to the memory arrow. The target must be node-projection per the spec, so it still ends on the upper layer. |
| 4 | The 'fixed target' label is tiny and sits next to the thick gold arrows leading to the two loss boxes, and the argmax label is also small. Enlarge these key labels so the ETF's role as the shared target is readable. | fixed: Enlarged the 'fixed target' and 'evaluation' labels. |

Minor points, left for you:

- Label typography is inconsistent. Math symbols such as f, g, h_i, x_i and the loss L are tiny subscript-like glyphs, and the sizes and styles of 'Feature', 'Projection layer' and 'Input' differ. Unify the font sizes and set the math at normal size.
- The ETF sphere's glossy gold gradient is much heavier than the flat blocks around it, and the loss boxes differ in size and in flame placement. Flatten the sphere style and match the two loss boxes, and keep the flame icons the same size and position.

Round 2, revision r032:

| # | Major point | Answer |
|---|---|---|
| 1 | The 'evaluation' dashed line from the ℓ2 normalization output runs a long, faint route across the base-session loss and the ETF sphere before it reaches the 'argmax ⟨μ,w⟩' / Output class box, so the prediction path is hard to follow; route it cleanly from ℓ2 normalization to the output and label it clearly. | fixed: Evaluation line is now solid, thicker, with a larger bold label; its route is fixed by the spec's normalize→prediction edge. |
| 2 | The 'update' feedback arrow starts at the base-session loss and returns to the projection layer, but the long dashed line is thin and low-contrast and crosses the evaluation line; the incremental session has no matching update arrow, so the loss-to-projection relationship is unclear there. Make the feedback path distinct and show it consistently. | declined: The blueprint has a single update path from the top loss; the incremental session reuses the same loss box, so no second arrow is drawn. |
| 3 | The 'fixed target' label is tiny and sits cramped beside the ETF-to-loss arrow, and the thick gold arrows into the two loss boxes are inconsistent in routing, so the ETF's role as the shared target is hard to read; enlarge the label and give both arrows the same clear style. | fixed: Enlarged the 'fixed target' label. Both gold arrows share one style and bus. |
| 4 | The Output class box is attached to the ETF only by a thick gold arrow and to ℓ2 normalization only by a faint dashed line, so the argmax step appears to come only from the ETF; the two inputs should be visually equal and the prediction node should be labeled 'Prediction: argmax inner product'. | fixed: Evaluation and ETF inputs to the prediction are now both solid arrows, and the prediction is labeled 'Prediction: argmax ⟨μ,w⟩'. |

Minor points, left for you:

- Label typography is inconsistent: math symbols (f, g, h_i, x_i) are tiny or mis-set ('Feature' much smaller than h_i, 'layer g' squeezed, a stray snowflake clipped on the incremental 'Backbone f'), and the italic and bold styles vary between the two sessions; unify the font sizes and styles.
- The layout is unbalanced: the ETF sphere is large and glowing and sits on the session boundary, the legend crowds the top-right corner, and the 'Model Transfer' arrow and flame are heavy in the middle; align the elements, rebalance the spacing, and reduce the visual weight of the glow.

Round 3, revision r035:

| # | Major point | Answer |
|---|---|---|
| 1 | The 'fixed target' arrow from the ETF sphere to the base-session loss is a thick gold block arrow that crosses the session boundary. Its tiny label sits against the Prediction text, so the ETF's role as the shared target is hard to follow; use a thinner arrow with a clearly placed, legible label. | fixed: ETF→loss arrow is thinner; label enlarged. |
| 2 | The ETF-to-incremental-loss arrow and the ETF-to-Prediction arrow are the same thick gold style and run close together on the right. A reader cannot tell the target flow from the evaluation flow, so separate them with distinct styles, routing, and labels. | declined: The blueprint draws both ETF outputs as gold arrows; the target arrow is now thinner than the prediction arrow. |
| 3 | The 'evaluation' label sits on the dark line from the normalization output to Prediction, but it is tiny and appears next to the incremental-session path. The line also runs a long way across the figure, so the evaluation path is hard to read; enlarge the label and route the line more cleanly. | declined: The spec fixes the normalize→prediction edge and its label; label already enlarged and bold. |
| 4 | The Memory cylinder connects to the projection layer through a thin pale-grey vertical line that merges with the Model Transfer arrow and the feature line. The 'old-class features' label floats far from it, so the memory flow is easy to miss; make the line darker and put the label beside it. | fixed: Memory line darker and thicker; label moved next to it. |

Minor points, left for you:

- Text sizes and fonts are inconsistent. Math labels such as 'Backbone f', 'Projection layer g', 'Feature h_i' and 'Input x_i' use mismatched sizes and baselines, and some are tiny (the 'Feature', 'fixed target' and 'Input' labels). Unify the typography and enlarge the small labels.
- The ETF sphere is a heavy glowing gold ball that dominates the figure and crowds the session boundary and the right-hand column. Shrink it and give the right side more room, and keep the loss boxes and the Prediction icon at consistent sizes.

## Questions

Asked before the spec (answers in `brief.json`).

- **Which canvas shape (width/height) should the figure have?** — 1.78 (16:9)
- **What should the figure stress most?** — Fixed ETF classifier as pre-assigned target, shared across sessions

## Requirements summary

You confirmed it (round 1).

### Brief: NC-FSCIL

**Message**: A fixed, pre-assigned ETF classifier (maximally separated prototypes for all classes of all sessions) is the shared target; features from backbone f + projection g are pulled to it by dot-regression loss in base and incremental sessions.

**Shows**: Input x_i → backbone f (h_i) → projection layer g → ℓ2 normalize → μ̂_i → dot-regression loss ℒ vs ETF classifier Ŵ_ETF (fixed, whole label space K0+K'). Base session t=0: f and g trained. Incremental sessions 1≤t≤T: f frozen, g finetuned; memory ℳ of mean old-class features h_c feeds g. Inference: argmax ⟨μ̂, w_k⟩. Formula: ℒ = ½(ŵ_{y_i}ᵀ μ̂_i − 1)² only. Theory, other equations left to caption.

**Composition**: 16:9, left to right; two session bands/panels sharing the central ETF simplex hub. Emphasis on ETF classifier (large simplex-triangle/sphere illustration, fixed lock icon).

**Look**: backbone as feature-map stack, g small MLP, vectors as colored bars; blue = trainable, grey/ice = frozen, gold = ETF prototypes; memory as small cylinder.

**Constraints**: no regularizer; no invented parts.

## Spec

Written by the agent, frozen on 2026-11-21 (sha256 `f50805200654`).

**Overview of NC-FSCIL: a fixed ETF classifier as the shared target across sessions** — reading direction left-to-right, aspect ratio 1.78:1

| Component | Label | Kind | From | Note |
|---|---|---|---|---|
| `node-input` | Input $x_i$ | input | s3 | image thumbnails; base-session data and few-shot incremental data |
| `node-backbone` | Backbone $f$ | module | s3 | feature-map stack; trainable in base session, frozen (snowflake) in incremental sessions |
| `node-feature` | Feature $h_i$ | data | s2 | coloured bar vector |
| `node-projection` | Projection layer $g$ | module | s3 | small MLP/linear; trainable (flame) in all sessions |
| `node-normalize` | $\ell_2$ normalization | operation | s3 | unit-sphere icon; output $\hat{\mu}_i$ |
| `node-etf` | ETF classifier $\hat{W}_{\rm ETF}$ | module | s2 | emphasized: simplex of maximally separated prototype arrows on a sphere, lock icon (fixed), covers whole label space K0+K' |
| `node-loss` | Dot-regression loss $\mathcal{L}$ | loss | s3 | pull arrow from feature to its class prototype; no push term; no regularizer |
| `node-memory` | Memory $\mathcal{M}^{(t)}$ | data | s3 | small cylinder of mean old-class features h_c; incremental sessions only |
| `node-prediction` | Prediction: argmax inner product | output | s3 | evaluation: nearest prototype by inner product |

| Relation | Label | Kind | From |
|---|---|---|---|
| `node-input` → `node-backbone` |  | flow | s3 |
| `node-backbone` → `node-feature` |  | flow | s3 |
| `node-feature` → `node-projection` |  | flow | s3 |
| `node-projection` → `node-normalize` |  | flow | s3 |
| `node-normalize` → `node-loss` |  | flow | s3 |
| `node-etf` → `node-loss` | fixed target | flow | s2 |
| `node-memory` → `node-projection` | old-class features | flow | s3 |
| `node-loss` → `node-projection` | update | feedback | s3 |
| `node-normalize` → `node-prediction` | evaluation | optional | s3 |
| `node-etf` → `node-prediction` |  | optional | s3 |

| Group | Label | From |
|---|---|---|
| `group-base-session` | Base session $t=0$ | s3 |
| `group-incremental-sessions` | Incremental sessions $1\le t\le T$ | s3 |

## Sessions

| Phase | Agent | Model | Time | Claim | Gate | Refusals | Cost |
|---|---|---|---|---|---|---|---|
| spec | pi | commonstack/anthropic/claude-sonnet-5-5 | 2.0 min | success | passed | 0 | $0.27 |
| draw | pi | commonstack/anthropic/claude-sonnet-5-5 | 17.4 min | success | passed | 0 | $2.03 |

Transcripts, traces, and prompts are in `.figo/runs/`; every revision is in `.figo/revisions/`.
