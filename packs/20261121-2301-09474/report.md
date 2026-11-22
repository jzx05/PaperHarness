# Overview of the energy-constrained geometric diffusion transformer (DIFFormer)

**Passed.** The figure meets every class of the gate.

![The figure](exports/figure.png)

| | |
|---|---|
| Input | Idea (`input/idea.md`): Energy Constrained Geometric Diffusion Transformers |
| Sketch | none |
| Printed width | 17.5 cm |
| Files | `figure.svg` · `exports/figure.pdf` · `exports/figure.png` |

## Verdict

| Agent claim | Gate verdict | Your decision |
|---|---|---|
| **success**: figure.svg (1200 x 674) is done and passes the gate: no errors, one region warning left. | **passed** at revision 4 | not needed |

| Gate class | Result | Errors | Warnings |
|---|---|---|---|
| Coverage | pass | 0 | 0 |
| Layout | pass | 0 | 1 |
| Size | pass | 0 | 0 |
| Assets | pass | 0 | 0 |
| Export | pass | 0 | 0 |

### The agent's summary

figure.svg (1200 x 674) is done and passes the gate: no errors, one region warning left. It follows the blueprint: the input panel, the blue "Energy-constrained diffusion (× K layers)" group holding the layer stack and the energy curve, final states, MLP, and a peach Prediction group. Below sits a green per-layer panel holding diffusivity inference, state conservation and state propagation, with a curved "next layer" feedback arrow. Dot scatters, the heatmap, the self-loops, the dense graph and the layer cards are crops of the blueprint.

Where it departs from the blueprint, to fit the spec and the checks:
- **"guides" arrow:** the blueprint's straight orange arrow from the heatmap to the conservation dots is gone. The spec gives "guides" to the Regularized energy → Diffusivity inference relation, so that arrow is new: orange, running from the energy label down to the heatmap box.
- **Diffusivity inference → State propagation:** this arrow now passes over the top of the conservation dots, since a straight line would cut through them.
- **Green panel:** it is a plain background shape with a text title, not a tagged object, because the spec has no component or group for it.
- **Final instance states:** an invisible outer frame takes in the title above the box, so the title counts as inside its node.
- **Predictions:** the peach panel is the "Prediction" group. The "Predictions" node label now sits below the coloured clusters, so both words appear in the panel.

The remaining warning is for the area left of the green panel, where the new "guides" arrow and its label sit and the blueprint has nothing. One small leftover: the start of the blueprint's old orange arrow still shows at the right edge of the heatmap crop.

Findings, errors first:

- warning `blueprint_regions`: The figure differs from the blueprint in 1 region(s): blueprint [573, 853, 172, 341]: the figure draws something here that the blueprint does not. Zoom in with read_blueprint([x, y, w, h]); place what the figure lacks with place_crop, or redraw it.

## Blueprint

![The blueprint](blueprint/blueprint.png)

The blueprint is **c1** (you chose it). The SVG reproduces its layout; the spec decides its content.

| Candidate | Prompt | Screening |
|---|---|---|
| c1 | [c1.txt](blueprint/candidates/c1.txt) | gemini-3-pro-image-preview, direction 1; labels 9/10 found, missing group-prediction, 1 crowded text pair(s) |
| c2 | [c2.txt](blueprint/candidates/c2.txt) | gemini-3-pro-image-preview, direction 2; labels 10/10 found |
| c3 | [c3.txt](blueprint/candidates/c3.txt) | gemini-3-pro-image-preview, direction 3; labels 10/10 found, 2 crowded text pair(s) |
| c4 | [c4.txt](blueprint/candidates/c4.txt) | gemini-3-pro-image-preview, direction 4; labels 10/10 found |

## Style

The candidates' look came from the image system prompt alone.
Exemplars, one per direction (analysis in [exemplars/analysis.md](exemplars/analysis.md)):
- Direction 1: ![paperbanana-ref/ref_181](exemplars/exemplar-1.png) `paperbanana-ref/ref_181` (OPTFM A Scalable Multi-View Graph Transformer for Hierarchical Pre-Training in Combinatorial Optimization)
- Direction 2: ![figurebench-dev/2403.05026](exemplars/exemplar-2.png) `figurebench-dev/2403.05026` (arXiv:2403.05026)
- Direction 3: ![paperbanana-ref/ref_21](exemplars/exemplar-3.png) `paperbanana-ref/ref_21` (Adversarial Paraphrasing A Universal Attack for Humanizing AI-Generated Text)
- Direction 4: ![paperbanana-ref/ref_13](exemplars/exemplar-4.png) `paperbanana-ref/ref_13` (ALTER All-in-One Layer Pruning and Temporal Expert Routing for Efficient Diffusion Generation)

## Visual review

Round 1, revision r004:

Minor points, left for you:

- The arrow from Diffusivity inference to State propagation is drawn in the same orange as the Regularized energy 'guides' arrow, so it reads as part of the energy guidance; draw it in the dark navy used for the other flow arrows.
- The diffusivity→propagation arrow starts from a faded stub beside the heatmap and then runs up and over State conservation; start it cleanly at the All-pair weights box edge and route it more directly, so it does not skip past the conservation step without explanation.
- Final instance states is the only stage without a titled frame, and its title floats above the box; give it a frame like the neighbouring panels, or align its title with the other panel titles.
- The Prediction group title and the inner 'Predictions' label say the same thing; drop the inner label or rename the group.
- The 'after K layers' label is cramped into the short gap between the diffusion group and Final instance states; widen that gap or shorten the label so it sits clearly on its arrow.

## Questions

Asked before the spec (answers in `brief.json`).

- **What should a reader see first in the figure?** — The whole dataset diffusing layer by layer with all-pair links, and the energy falling as the layers go on (balanced, like the caption)
- **Should the figure show the optional observed input graph G?** — Leave it out; the figure shows no input graph
- **How much math should the figure carry?** — No math at all, words only
- **Which canvas shape (width / height) should the figure have at 17.5 cm print width?** — 16:9 (1.78)

## Requirements summary

You confirmed it (round 1).

### Brief: DIFFormer method overview figure

**Message**: The model takes a whole dataset (or batch) of instances at once and passes it through K diffusion layers. In each layer every instance exchanges features with every other instance, weighted by an inferred diffusivity, and the regularized energy drops from layer to layer. The final states give a prediction for each instance.

**Shows** (words only, no math; per the user):
- **Input instances**: a whole dataset or batch drawn as a scatter of points. A few points are coloured (labeled) and most are grey (unlabeled). No input graph is drawn.
- **Energy-constrained diffusion layers (× K)**, the main stage. Inside one layer:
  - **Diffusivity inference**: all-pair weights computed from the distances between instance states, drawn as an N×N heatmap with a small distance glyph.
  - **State conservation**: each instance keeps part of its own state, drawn as a self-loop.
  - **State propagation**: each instance takes in states from all other instances, drawn as dense links between all pairs with thickness set by the weights.
  - Layers repeat: the updated states feed the next layer's diffusivity inference. Show this as a loop arrow labelled "next layer", or as a short stack of layer snapshots where clusters tighten from layer to layer.
- **Regularized energy**: a descending curve or downhill landscape under the layers that falls at each step. The diffusivity is derived from it, shown with a thin arrow labelled "guides".
- **Final instance states**: the cleaned-up embedding scatter after K layers, with clusters well separated.
- **MLP predictor**: a small block.
- **Predictions**: every instance coloured by its predicted class.
- **Left out** (for the caption or paper): all equations and symbols, the step size τ, the weight λ, the function f, the theorem, and the optional observed graph.

**Composition**: Reads left to right on a 16:9 canvas (1.78) at 17.5 cm print width. Input on the left, a wide central diffusion stage that dominates, the energy curve running beneath it, and the predictor and predictions on the right.

**Look**: Instances are drawn as dots throughout, with pale blue tints for the diffusion stage, a warm orange accent reserved for the energy curve, and class colours on labeled and predicted points. Soft card shadows and light gradients; very few words.

**Constraints**: All-pair links between arbitrary instances, not a sparse graph. Nothing implies that an input graph is required. Energy falls monotonically across layers.

**Related figures**: one kept exemplar per layout direction (see use_exemplars); listed after the exemplars are chosen.

## Spec

Written by the agent, frozen on 2026-11-21 (sha256 `4effb0da6fb6`).

**Overview of the energy-constrained geometric diffusion transformer (DIFFormer)** — reading direction left-to-right, aspect ratio 1.78:1

| Component | Label | Kind | From | Note |
|---|---|---|---|---|
| `node-input-instances` | Input instances | input | s3 | a whole dataset or batch as a scatter of dots: a few coloured (labeled), most grey (unlabeled); no input graph edges |
| `node-diffusivity-inference` | Diffusivity inference | operation | s3 | all-pair weights from pairwise distances between states: small N x N heatmap with a ruler or distance glyph |
| `node-state-conservation` | State conservation | operation | s3 | each dot keeps part of its own state: self-loop arrow on a dot |
| `node-state-propagation` | State propagation | operation | s3 | dense all-pair links between every pair of dots, thickness by weight |
| `node-regularized-energy` | Regularized energy | other | s3 | warm orange descending curve or downhill landscape, one marker per layer, falling monotonically |
| `node-final-states` | Final instance states | data | s3 | embedding scatter after K layers with tighter, well-separated clusters |
| `node-mlp` | MLP | module | s3 | small block |
| `node-predictions` | Predictions | output | s3 | every dot coloured by its predicted class |

| Relation | Label | Kind | From |
|---|---|---|---|
| `node-input-instances` → `group-diffusion` |  | flow | s3 |
| `node-diffusivity-inference` → `node-state-propagation` |  | flow | s3 |
| `node-state-propagation` → `node-diffusivity-inference` | next layer | feedback | s3 |
| `node-regularized-energy` → `node-diffusivity-inference` | guides | flow | s3 |
| `group-diffusion` → `node-final-states` | after K layers | flow | s3 |
| `node-final-states` → `node-mlp` |  | flow | s3 |
| `node-mlp` → `node-predictions` |  | flow | s3 |

| Group | Label | From |
|---|---|---|
| `group-diffusion` | Energy-constrained diffusion (× K layers) | s3 |
| `group-prediction` | Prediction | s3 |

## Sessions

| Phase | Agent | Model | Time | Claim | Gate | Refusals | Cost |
|---|---|---|---|---|---|---|---|
| spec | pi | commonstack/anthropic/claude-opus-5-5 | 13.2 min | success | passed | 0 | $0.66 |
| draw | pi | commonstack/anthropic/claude-opus-5-5 | 12.8 min | success | passed | 0 | $0.99 |

Transcripts, traces, and prompts are in `.figo/runs/`; every revision is in `.figo/revisions/`.
