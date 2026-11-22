# Reverse diffusion process for scene flow estimation, with the detailed two-stage denoising block f_θ

**Passed.** The figure meets every class of the gate.

![The figure](exports/figure.png)

| | |
|---|---|
| Input | Idea (`input/idea.md`): Proposed Method |
| Sketch | none |
| Printed width | 17.5 cm |
| Files | `figure.svg` · `exports/figure.pdf` · `exports/figure.png` |

## Verdict

| Agent claim | Gate verdict | Your decision |
|---|---|---|
| **success**: `figure.svg` (1200 × 515) passes the layout, coverage, size and asset checks with 0 errors and 5 warnings. | **passed** at revision 19 | not needed |

| Gate class | Result | Errors | Warnings |
|---|---|---|---|
| Coverage | pass | 0 | 0 |
| Layout | pass | 0 | 5 |
| Size | pass | 0 | 0 |
| Assets | pass | 0 | 0 |
| Export | pass | 0 | 0 |

### The agent's summary

`figure.svg` (1200 × 515) passes the layout, coverage, size and asset checks with 0 errors and 5 warnings. The export check, which failed once on an unembedded font, hasn't been reported since I replaced the missing characters. The figure reproduces the blueprint: the "Denoising block f_θ" panel with its Initial estimation and Refinement groups on top, and the Reverse process chain below a dashed separator. All 16 components, 18 relations and 4 groups are drawn with their spec ids and labels, and every formula is typeset with place_formulas.

**Fixes from the two review rounds:**
- **Lower Noisy flow V_t arrow:** it now ends at the bottom edge of the denoising block instead of at V̂_init.
- **P_source branch:** the line to the second Warp branches, with a junction dot, from the P_source → first Warp arrow.
- **P_target branch:** the arrow to the second Feature Extraction splits off the P_target line inside the panel and runs along the panel's bottom, clear of the V_t arrow.
- **V_t thumbnail arrow:** it now leaves the top-left thumbnail at mid-height and runs into the first Warp. It still crosses the P_source branch once, which can't be avoided with these positions.

Departures from the blueprint:
- **Noisy flow → first Warp:** this spec relation has no arrow of its own. I treated the denoising block as the expanded view of the Noisy flow step, so the block stands for that relation; the top-left thumbnail and its arrow into the first Warp are kept as in the blueprint.
- **Warped point-cloud pictures:** these two small pictures sit just above the Warp → Feature Extraction arrows instead of on them, because an arrow can't cross a picture.
- **Hand rewrite:** the first compiled SVG was far off (odd traced group shapes, text inside the picture boxes), so I rewrote it by hand. The ids, colours and blueprint crops are kept.
- **Font:** all text uses the canvas serif, as the style guide asks; the blueprint's top panel is sans-serif.

The remaining warnings:
- Four arrows start or end at the Warp circles, whose frames extend 9 units into the circle to fit the "Warp" text; the arrows still visibly touch the circles.
- Small drift from the blueprint for V̂_init, V̂_pred and the two Warp nodes, because their frames now include their labels.

Findings, errors first:

- warning `edge_anchors`: edge-noisy-flow-input-warp-init ends 9 units inside node-warp-init; the arrowhead may be hidden.
- warning `edge_anchors`: edge-warp-init-feature-extraction-init starts 9 units inside node-warp-init; the arrowhead may be hidden.
- warning `edge_anchors`: edge-initial-estimate-warp-refine ends 9 units inside node-warp-refine; the arrowhead may be hidden.
- warning `edge_anchors`: edge-warp-refine-feature-extraction-refine starts 9 units inside node-warp-refine; the arrowhead may be hidden.
- warning `blueprint_fidelity`: 4 object(s) drifted from the blueprint's layout: node-prediction (moved 2% of the width, overlap 0.67), node-initial-estimate (moved 2% of the width, overlap 0.67), node-warp-init (moved 1% of the width, overlap 0.17), node-warp-refine (moved 1% of the width, overlap 0.20). Fine when it clears a gate error; otherwise move them back.

## Blueprint

![The blueprint](blueprint/blueprint.png)

The blueprint is **c3** (you chose it). The SVG reproduces its layout; the spec decides its content.

| Candidate | Prompt | Screening |
|---|---|---|
| c1 | [c1.txt](blueprint/candidates/c1.txt) | gemini-3-pro-image-preview, direction 1; labels 20/20 found |
| c2 | [c2.txt](blueprint/candidates/c2.txt) | gemini-3-pro-image-preview, direction 2; labels 20/20 found |
| c3 | [c3.txt](blueprint/candidates/c3.txt) | gemini-3-pro-image-preview, direction 3; labels 20/20 found |
| c4 | [c4.txt](blueprint/candidates/c4.txt) | gemini-3-pro-image-preview, direction 4; labels 19/20 found, missing group-initial-estimation, 2 crowded text pair(s) |

## Style

The candidates' look came from the image system prompt alone.
Exemplars, one per direction (analysis in [exemplars/analysis.md](exemplars/analysis.md)):
- Direction 1: ![figurebench-dev/2403.19417](exemplars/exemplar-1.png) `figurebench-dev/2403.19417` (arXiv:2403.19417)
- Direction 2: ![figurebench-dev/2403.04765](exemplars/exemplar-2.png) `figurebench-dev/2403.04765` (arXiv:2403.04765)
- Direction 3: ![figurebench-dev/2407.11502](exemplars/exemplar-3.png) `figurebench-dev/2407.11502` (arXiv:2407.11502)
- Direction 4: ![figurebench-dev/2403.19474](exemplars/exemplar-4.png) `figurebench-dev/2403.19474` (arXiv:2403.19474)

## Visual review

Round 1, revision r017:

| # | Major point | Answer |
|---|---|---|
| 1 | The arrow from the lower 'Noisy flow V_t' panel up into the V̂_init box suggests V_t feeds the initial estimate directly; remove it or route it to the 'Warp' node of Initial estimation. | fixed: The arrow from the lower Noisy flow V_t box now ends at the bottom edge of the Denoising block f_θ frame. It reads as V_t entering f_θ, and the denoising block's top-left 'Noisy flow V_t' input feeds the first Warp. |
| 2 | The long line along the top of the denoising block, from the left input column to the refinement 'Warp' node, does not clearly come from P_source rather than the noisy flow V_t; start it at the P_source render so the second warp clearly reads P_source + V̂_init. | fixed: The long line now branches, with a junction dot, from the P_source → Warp arrow just right of the P_source render, so the second Warp clearly takes P_source. |

Minor points, left for you:

- The P_target line to the refinement Feature Extraction runs along the bottom edge of the Initial estimation panel and outside the gray frame; route it inside the denoising block, clear of the panel border.
- The saturated salmon fill of the Local-Global-Cross Transformer competes with V̂_pred for attention; soften it so V̂_pred stays the strongest accent.
- The captions under the bottom-row panels repeat the titles above them in a different style (italic V_t and V_{t-1} below, bold above); drop the duplicates or make one style consistent.
- The small thumbnails above the first Feature Extraction and next to the refinement Warp have no label or arrow; label them as warped source or remove them.

Round 2, revision r018:

| # | Major point | Answer |
|---|---|---|
| 1 | The line from P_target runs down below the panel and along the dashed separator into the upward arrow from Noisy flow V_t, so target and noisy flow appear merged; remove this stray route and keep only the target arrows into the two Feature Extraction pairs. | fixed: The P_target arrow to the second Feature Extraction now splits off, with a junction dot, from the P_target arrow just before the first Feature Extraction pair. It runs along the bottom of the panel, well above the dashed separator, so it no longer meets the V_t arrow. |
| 2 | The top-left Noisy flow V_t thumbnail has no clear arrow into the first Warp node, and the source line splits at the same spot; draw one explicit arrow from V_t into Warp so it reads P_source + V_t. | fixed: The arrow from the Noisy flow V_t thumbnail now leaves at mid-height (y=95) and runs down into the left side of the first Warp. It crosses the P_source branch cleanly rather than running beside it at the top, and P_source enters Warp from below, so the node reads P_source + V_t. |

Minor points, left for you:

- The long source line along the top of the Initial estimation panel to the refinement Warp crosses the whole panel; route it along the panel's outer top edge or label it so it is not read as an Initial estimation connection.
- The bottom-row captions repeat the titles above each image and mix styles (bold V_{t-1} above, italic V_{t-1} below); drop the duplicate captions or keep only the extra information, such as V_T ~ N(0, I) and V_0 = V_GT, in one consistent style.
- The warped-source thumbnails beside each Warp node are tiny and their frames are inconsistent with the other image frames; enlarge them slightly and match the border weight.
- The inner layer stacks inside each Feature Extraction pair use different colours (blue vs orange, purple vs salmon), which weakens the shared-weights cue; keep the stacks neutral or identical within each pair.

Round 3, revision r019:

Minor points, left for you:

- The arrow from the bottom 'Noisy flow V_t' stops at the lower edge of the 'Denoising block f_θ' panel, while a separate 'Noisy flow V_t' thumbnail feeds the Warp at top-left; route the bottom arrow to the first Warp node, or mark the top-left thumbnail as the same input.
- The captions under the bottom-row images (V_t, V_{t-1}, V_0 = V_GT) repeat the titles above them in italic instead of bold; drop them or match the bold notation of the titles.
- The small unlabeled thumbnails above each Warp node (the noisy-flow car and the blue car) look like extra components; remove them or caption them as the warped source.
- The long P_source and P_target lines that run along the top and bottom edges of the 'Initial estimation' panel to reach the Refinement stage crowd those edges; give them more clearance or a clearer bus-style routing.
- The saturated salmon fill of the Local-Global-Cross Transformer competes with V̂_pred for attention; tone it down so the blue-framed V̂_pred stays the strongest accent.

## Questions

Asked before the spec (answers in `brief.json`).

- **Should the figure show only the reverse (inference) process with the detailed denoising block, as the caption says, or also the forward noising process and the training loss?** — Reverse process + detailed denoising block only (as the caption)
- **What should a reader notice first?** — The denoising block's two-stage design (initial estimate, then refined prediction)
- **How deep should the denoising block go: keep Feature Extraction, Local-Global-Cross Transformer and Global Correlation as labelled boxes, or open Global Correlation into its similarity matrices M_cross / M_self?** — Labelled boxes only, with small icons

## Requirements summary

You confirmed it (round 1).

### Brief: DiffSF reverse process with detailed denoising block

**Message (5 s):** Scene flow is recovered by iterative denoising, and each denoising step is a two-stage network: a coarse initial estimate V̂_init, then a refined prediction V̂_pred.

**Shows**
- Reverse-process chain (small, a strip): Gaussian noise V_T → … → V_t → V_{t-1} → … → V_0 (scene flow). One step V_t → V_{t-1} is expanded into the denoising block f_θ.
- Denoising block f_θ (largest area, the focus), inputs: V_t, P_source, P_target.
  - Stage 1 (initial estimate): Warp P_source with V_t → Feature Extraction (shared weights, colour A) on the warped source and on P_target → Global Correlation → V̂_init.
  - Stage 2 (refined prediction): Warp P_source with V̂_init → Feature Extraction (shared weights, colour B, different from A) on both clouds → Local-Global-Cross Transformer → Global Correlation → V̂_pred.
  - V̂_pred feeds the posterior step μ̃_t(V_t, V̂_pred) (+ noise z) → V_{t-1}.
- Symbols: V_T, V_t, V_{t-1}, V_0, P_source, P_target, V̂_init, V̂_pred, f_θ. No equations; the loss, forward process, M_cross/M_self and the transformer equations stay in the caption/text.

**Composition:** left-to-right; a reverse-chain strip with the zoomed denoising block beneath/beside it; inside the block, stage 1 then stage 2. Aspect ratio 2.33 (17.5 cm wide).

**Look:** point clouds drawn as dot clouds (source blue, target orange); scene flow as small arrow fields on points; noise as scattered random arrows; Feature Extraction as identical twin boxes colour-coded for shared weights (stage 1 one hue, stage 2 another); Transformer as an attention-block icon; Global Correlation as a small matrix-grid icon; Warp as a ⊕ / warp operation node. Flat, light palette, little text.

**Constraints:** reverse process only (no forward process, no loss) — user's choice. Global Correlation stays a labelled box (no matrices). Shared weights shown by identical colour, the two Feature Extraction pairs in different colours. Building blocks are from GMSF; don't imply they're new.

## Spec

Written by the agent, frozen on 2026-11-20 (sha256 `197bd88b3fdb`).

**Reverse diffusion process for scene flow estimation, with the detailed two-stage denoising block f_θ** — reading direction left-to-right, aspect ratio 2.33:1

| Component | Label | Kind | From | Note |
|---|---|---|---|---|
| `node-noise` | Gaussian noise $\mathbf{V}_T$ | input | s3 | random, incoherent arrows on the source points; start of the reverse chain |
| `node-noisy-flow` | Noisy flow $\mathbf{V}_t$ | data | s3 | partly noisy arrow field on the source points; the step that is expanded |
| `node-denoised-step` | $\mathbf{V}_{t-1}$ | data | s3 | slightly cleaner arrow field |
| `node-scene-flow` | Scene flow $\mathbf{V}_0$ | output | s3 | clean, coherent flow arrows on the source point cloud; end of the chain |
| `node-source` | $\mathbf{P}_\mathrm{source}$ | input | s3 | blue point cloud render |
| `node-target` | $\mathbf{P}_\mathrm{target}$ | input | s3 | orange point cloud render |
| `node-warp-init` | Warp | operation | s3 | small circled-plus node: P_source + V_t |
| `node-feature-extraction-init` | Feature Extraction | module | s3 | drawn as two identical boxes (warped source, target) in the SAME colour A = shared weights; DGCNN-style |
| `node-global-correlation-init` | Global Correlation | module | s3 | small similarity-matrix grid icon |
| `node-initial-estimate` | $\hat{\mathbf{V}}_\mathrm{init}$ | data | s3 | coarse arrow field on the source points; first accent |
| `node-warp-refine` | Warp | operation | s3 | small circled-plus node: P_source + V̂_init |
| `node-feature-extraction-refine` | Feature Extraction | module | s3 | two identical boxes in the SAME colour B (different from A): shared within the pair, different weights from the first pair |
| `node-transformer` | Local-Global-Cross Transformer | module | s3 | attention block icon: columns of tokens with attention curves between source and target |
| `node-global-correlation-refine` | Global Correlation | module | s3 | same look as the first Global Correlation |
| `node-prediction` | $\hat{\mathbf{V}}_\mathrm{pred}$ | output | s3 | refined arrow field; strongest accent; output of f_θ |
| `node-posterior-step` | Update $\tilde{\mu}_t$ | operation | s3 | small tag: V_{t-1} = μ̃_t(V_t, V̂_pred) + z, written only as 'Update μ̃_t' |

| Relation | Label | Kind | From |
|---|---|---|---|
| `node-noise` → `node-noisy-flow` | … | flow | s3 |
| `node-noisy-flow` → `node-warp-init` |  | flow | s3 |
| `node-source` → `node-warp-init` |  | flow | s3 |
| `node-warp-init` → `node-feature-extraction-init` |  | flow | s3 |
| `node-target` → `node-feature-extraction-init` |  | flow | s3 |
| `node-feature-extraction-init` → `node-global-correlation-init` |  | flow | s3 |
| `node-global-correlation-init` → `node-initial-estimate` |  | flow | s3 |
| `node-initial-estimate` → `node-warp-refine` |  | flow | s3 |
| `node-source` → `node-warp-refine` |  | flow | s3 |
| `node-warp-refine` → `node-feature-extraction-refine` |  | flow | s3 |
| `node-target` → `node-feature-extraction-refine` |  | flow | s3 |
| `node-feature-extraction-refine` → `node-transformer` |  | flow | s3 |
| `node-transformer` → `node-global-correlation-refine` |  | flow | s3 |
| `node-global-correlation-refine` → `node-prediction` |  | flow | s3 |
| `node-prediction` → `node-posterior-step` |  | flow | s3 |
| `node-noisy-flow` → `node-posterior-step` |  | flow | s3 |
| `node-posterior-step` → `node-denoised-step` |  | flow | s3 |
| `node-denoised-step` → `node-scene-flow` | … | flow | s3 |

| Group | Label | From |
|---|---|---|
| `group-reverse-process` | Reverse process | s3 |
| `group-denoising-block` | Denoising block $f_\theta$ | s3 |
| `group-initial-estimation` | Initial estimation | s3 |
| `group-refinement` | Refinement | s3 |

## Sessions

| Phase | Agent | Model | Time | Claim | Gate | Refusals | Cost |
|---|---|---|---|---|---|---|---|
| spec | pi | commonstack/anthropic/claude-opus-5-5 | 6.1 min | success | passed | 0 | $0.87 |
| draw | pi | commonstack/anthropic/claude-opus-5-5 | 33.6 min | success | passed | 1 | $3.82 |

Transcripts, traces, and prompts are in `.figo/runs/`; every revision is in `.figo/revisions/`.
