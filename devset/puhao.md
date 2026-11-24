Create an exceptionally high-quality, publication-ready scientific framework diagram for a top-tier computer vision conference or journal (CVPR, ICCV, TPAMI, IEEE TMM).

**Paper:** Beyond Visual Tokens: Evidence-Aware Token–Depth Compression for Pixel Grounding

**Framework:** QSRC-EE (Query-Conditioned Set Residual Coverage with Segmentation-Prompt Early Exit)

### 1. Overall visual design

Design a sophisticated, clean, vector-like scientific architecture diagram, comparable to the finest methodology figures in CVPR and ICCV papers.

- Ultra-wide landscape composition, approximately 3:1 aspect ratio, suitable for a full-width two-column IEEE paper.
- Pure white background, restrained academic color palette.
- Professional scientific vector graphics with clean geometric structures, delicate outlines, precise arrows, and strong visual hierarchy.
- Colors: teal and cyan for visual token selection, warm coral for query relevance, indigo/violet for LLM depth reduction, muted blue-gray for standard model components, and pale gray for removed computations.
- Elegant flat design, subtle pastel fills, minimal shadows, restrained gradients, consistent corner radii.
- High-density scientific information without clutter.
- Precise spacing, consistent alignment, and clear left-to-right computational flow.
- Legible typography, concise English labels, readable mathematical notation.
- No cartoon style, no exaggerated 3D objects, no decorative neural-brain icons, no unnecessary visual effects.

The diagram must communicate TWO complementary compression dimensions: fewer visual tokens and fewer executed language-model layers.

Organize the figure into three connected stages:

(A) Query-Conditioned Set Residual Coverage

(B) Segmentation-Prompt Early Exit

(C) Dense Mask Decoding

Make stages A and B the primary innovative components. Stage C should visually represent the unchanged dense segmentation pathway.

### 2. Input representation

On the far left, place a small, realistic example RGB image showing a desk with a red mug, another object, a laptop, and surrounding contextual objects.

Below the image, show a referring expression in a clean rounded speech box:

"the red mug beside the laptop"

The image and referring expression should visibly feed into both feature extraction and language understanding.

The RGB image must have separate branches for:
1. Frozen CLIP patch features used for token scoring.
2. Native visual embeddings that will be indexed by the selected token set.
3. Full-image dense features used by the segmentation decoder.

The referring expression feeds both the frozen CLIP text encoder and the MLLM language input.

Show these branches clearly without unnecessary line crossings.

### 3. Stage A — QSRC: Query-Conditioned Set Residual Coverage

This is the first major contribution and should be the most visually distinctive component.

Create a structured teal-tinted module with three submodules.

**A1. Query-Conditioned Priority**

Show:

- Frozen CLIP Image Encoder producing patch features v_i.
- Frozen CLIP Text Encoder producing query embedding e_q.
- Patch-query dot-product similarity.
- Reverse-similarity percentile ranking.

Include the concise equation:

r_i = PctRank(−v_iᵀ e_q)

Use a small color-coded heatmap over the image patch grid to illustrate query-conditioned priority.

Important: the priority uses REVERSED raw CLIP dot-product similarity, not conventional highest-positive-similarity selection.

The patch priority distribution should be conceptually distinct from conventional object-attention heatmaps.

Label this section:

"Query Priority"

**A2. Selected-Set Residual Coverage**

Next to Query Priority, create a complementary feature-coverage illustration.

Depict several visual patch embeddings as small colored points in a simplified 2D feature space.

Show:
- Already selected features as solid teal circles.
- Redundant nearby candidate features as muted gray circles.
- Complementary, distant candidate features as highlighted coral or teal outlined circles.
- Thin distance indicators connecting a candidate to its nearest selected feature.

Include:

δ(i,S) = min[j∈S] max(0, 1 − z_iᵀ z_j)

Label:

"Selected-Set Residual Coverage"

Clearly convey that residual coverage is calculated RELATIVE TO THE CURRENT SELECTED SET, rather than being a fixed independent token score.

Use a small circular update arrow or short iterative annotation to indicate the residual changes after selecting each new token.

**A3. Priority-Weighted Greedy Selection**

Connect the Query Priority branch and Residual Coverage branch to a central scoring and iterative selection block.

Prominently display:

R_i(S) = r_i² · δ(i,S)

Underneath, draw a compact visual representation of iterative greedy token selection:

"Select → Update Residual → Repeat"

Show the outcome as a 24×24 visual-patch grid representing 576 original visual tokens.

Highlight exactly the CONCEPT of a sparse selected subset using well-distributed teal patches, including patches associated with the target referent and complementary contextual regions.

Unselected patches should be pale gray.

The illustrated retained-token pattern must NOT consist exclusively of the target object. It should demonstrate preservation of complementary contextual evidence.

Add a short output label:

"Selected Indices S_K, |S_K| = K"

Show that selected indices gather the corresponding native visual embeddings:

"X_K = U(I)[S_K]"

The CLIP feature vectors are for scoring and selection; the selected tokens supplied to the MLLM must come from the NATIVE visual embeddings, not directly from the CLIP scoring features.

Add a small compact annotation:

"Visual Tokens: 576 → 128"

### 4. Stage B — Segmentation-Prompt Early Exit

Create a visually compelling indigo/violet module showing the language backbone as a sequence or stacked array of Transformer blocks.

Input:
- Retained native visual tokens X_K.
- Referring expression q.

Show their fusion into the MLLM backbone.

Draw the complete conceptual 32-layer backbone, but clearly separate executed and skipped layers.

Executed part:
- Layers 1–20.
- Rich blue/indigo blocks.
- Solid arrows indicating normal execution.

Skipped part:
- Layers 21–32.
- Very pale gray blocks.
- Dashed outlines, subtle crossed-out or faded appearance.
- Absolutely no active forward flow through these layers.

Use a prominent early-exit arrow at Layer 20 that bypasses the gray tail layers.

Add a small callout:

"Fixed Early Exit: L20/32"

The early exit must be fixed in advance, not a dynamically predicted or confidence-based routing decision.

At the exit point, show the intermediate segmentation-facing hidden state:

"h_seg^(20)"

Connect this state to a small projection box:

"Native Segmentation Readout R"

Then show its output:

"Segmentation Prompt P_20"

Include a concise small equation if readable:

"P_20 = R(h_seg^(20))"

Visually emphasize that the native segmentation readout remains intact and that no new learned prediction head is introduced.

The main visual message:

"Only a Shorter LLM Prefix Is Executed"

Provide an elegant depth-compression annotation:

"LLM Depth: 32 → 20"

Make this module immediately understandable even at reduced printed size.

### 5. Stage C — Dense Mask Decoding

Create a clean, compact segmentation module on the right.

The original RGB image should also travel through a SEPARATE bottom pathway, bypassing QSRC and the compressed language backbone.

Show:

"Full RGB Image I"
↓
"Dense Image Encoder E_dense"
↓
"Dense Image Features"

This entire lower pathway remains unchanged.

Merge two inputs into the original mask decoder:
1. Segmentation Prompt P_20 from Stage B.
2. Full-image dense features from E_dense(I).

Show a clear two-input convergence into:

"Native Mask Decoder"

Then output:

"Predicted Segmentation Mask"

Use a realistic miniature output image with a clean, semi-transparent colored segmentation mask precisely covering the red mug.

The surrounding desk, laptop, and other objects should remain visible but unsegmented.

Include a concise annotation:

"Unchanged Dense Image Branch"

Make the key architectural distinction unmistakable: visual-token pruning reduces only the sparse MLLM input, while the dense image encoder still processes the original full image for pixel-level segmentation.

### 6. Visual storytelling and hierarchy

The scientific narrative must read naturally from left to right:

Input Image + Referring Expression
→ Query Priority + Residual Coverage
→ Greedy Token Selection
→ Retained Native Visual Tokens
→ Shortened LLM Prefix
→ Native Segmentation Prompt
→ Native Mask Decoder
→ Pixel-Level Segmentation

At the same time, the original image must feed an independent lower dense-image branch into the native mask decoder.

Use clean numbered stage labels (A), (B), (C), but do not overuse numbers.

The two key innovations should be visually highlighted using restrained colored module backgrounds and slightly stronger outlines.

The unmodified components should use softer neutral styling.

All arrows must be logically correct. Use solid arrows for actual computation and dashed arrows only for conceptual relationships or deliberately skipped layers.

Avoid depicting a learned token selector, a retrained backbone, adaptive layer gating, or a newly designed segmentation decoder.

### 7. Typography and publication constraints

Use exact scientific terminology.

Keep figure text short, compact, and fully readable.

Use consistent professional sans-serif typography such as Arial, Helvetica, or Inter.

Mathematical expressions must be typeset cleanly and correctly with subscripts and superscripts.

Use a clear visual hierarchy:
- Stage titles: bold.
- Component names: medium weight.
- Mathematical notation: precise and compact.
- Secondary annotations: small but readable.

Keep sufficient negative space between modules.

Ensure the figure remains legible when reduced to approximately 175 mm wide in a two-column journal.

Do not include the paper title as a giant heading inside the figure.

Do not add a figure caption, experimental tables, performance claims, decorative legends, author names, or institutional logos.

### 8. Critical scientific correctness requirements

The framework is training-free.

QSRC combines reverse-similarity query priority with feature-space residual coverage dependent on the selected set.

QSRC uses greedy exact-budget selection.

CLIP scoring features must remain conceptually separate from the native visual embeddings gathered for MLLM input.

Early exit occurs at a preselected fixed LLM depth.

Segmentation prompts are extracted using the existing native readout.

The native dense image encoder and native mask decoder remain unchanged.

No additional training, no learned routing network, no confidence-based early exit, and no modified SAM architecture.

### 9. Final rendering quality

Produce an aesthetically outstanding, camera-ready research diagram with precise scientific information design.

Extremely clean vector-style rendering, professional computer vision publication aesthetic, excellent alignment, sophisticated restrained colors, balanced information density, and elegant multi-stage visual storytelling.

The result should look like a carefully designed scientific illustration created by an expert researcher in Adobe Illustrator or Figma, not a generic automatically generated flowchart.