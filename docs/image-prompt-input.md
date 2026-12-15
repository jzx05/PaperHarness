# The image model's complete input (a blueprint candidate)

What the image model sees when a blueprint candidate goes out. Below is a complete input rebuilt by the current code on direction 1 of the real pack `packs/paper/test_6` (the model itself was not called), with the source of each piece of text marked layer by layer. It was reorganized once on 2026-11-29 after two rounds of grilling; the reasons and what changed are at the end, and the decisions are recorded in [design.md](design.md) §10.

- Assembly code: `compose_prompt`, `system_prompt` and `_draw` in `figo/figure/blueprint.py`; `figo/figure/style.py`; `figo/figure/exemplars.py`; the request format is in `figo/imagegen.py`.
- Example: model `gemini-3-pro-image`, direction 1 (`stage_panels`), 16:9. This pack has no sketch, no `--ref`, no favorited `*.png` at the root of `preferences/`, and no `--style` or `--style-preset`; `preferences.md` holds the Tableau 10 palette.
- Difference from the new rules (this pack ran before the reorganization): the direction prompt is only 450 words, and today's `submit_spec` would reject it (15 components need at least 600 words).

## What one request contains

| Part | Contents | Source |
| --- | --- | --- |
| System prompt | Content and structure rules; the house shapes (square corners, right-angle arrows) unless a picture sets the look; the default look when there is no style input at all | `figo/figure/guides/image_system.md`, `image_shapes.md`, `image_look.md` |
| User prompt | Direction prompt, style inputs, contract, guard, precedence (see below) | `compose_prompt` |
| Input image | The sketch, or the parent candidate when editing; none in this example | `_sketch(pack)` |
| Reference image | Style references (`--ref` or favorites, none here) plus the 1 reference image the user picked from this direction's 5 (picking none is allowed), long side scaled to 1600 px | `style.images` + `exemplars.for_prompt(direction).images` |

Gemini's request body (`_gemini`): `systemInstruction` carries the system prompt; `contents` holds one `user` message whose `parts` are, in order, the user prompt text, the input image, and the reference images (PNG, `inline_data`); `generationConfig` asks for an image and nothing else, with `aspectRatio` and `imageSize`.

gpt-image (`_openai`) has no system-prompt field, so the system prompt is put in front of the user prompt with one blank line between them; with an input or reference image it goes through `/images/edits` (multipart, the `image` field repeated in the order input image, then reference images), and with no input image it first lays down a blank canvas and adds a sentence in front of the prompt: "The attached image is a blank white canvas ...".

## The system prompt (verbatim)

This example has style input (preferences and contract), so there is no `DEFAULT LOOK` section. With no style input at all, the end of the system prompt also gets `figo/figure/guides/image_look.md`: a single default palette (one class of part per hue, plus one accent color). Editing a candidate (the user gave feedback) does not add the default look; the parent candidate already has its own.

```text
You draw the method overview figure of a machine-learning paper, as an expert
designer would for a top-venue publication. The user prompt is the brief: the
method, the layout, and what each part is drawn as. These rules come first,
and no brief or style overrides them. A style decides how the figure looks,
never what it shows.

CONTENT
- Draw every module, step, and arrow the brief names, and nothing else. Never
  invent a module, dataset, result, label, formula, or number.
- Draw, don't box: show each part by what it is or does, as vividly as the
  brief allows. A bare labeled box is the last resort.
  - Inputs and outputs are concrete pictures: a photo-like thumbnail of the
    scene, a robot arm, a rendered object, a document page, a point cloud, a
    waveform. Never an icon or a word where a picture can stand.
  - Data looks like data: token strips, grids of cells, stacks of feature
    maps, heatmaps, trajectories, point sets.
  - A module shows its work inside it: cells changing as they pass, a small
    graph in a graph network, a short chain of states in an iterative block.
- Let the data change visibly along the flow. The picture leaving one part is
  the picture entering the next, transformed: noisy to clean, coarse to fine,
  scattered to aligned.
- Explain the key mechanism with a small picture inside or beside its part: a
  before/after pair, a few steps of a process, one input under two
  transformations. It adds no module and no label.
- Give the richest drawing to the parts the brief stresses.

TEXT
- Text only names things: the component labels and short region titles,
  spelled exactly as in the brief. No sentences, notes, status words,
  sublabels, or arrow captions the brief does not name.
- Formulas only where the brief names one, with real subscripts and
  superscripts, never LaTeX source.
- English only, every letter in a Roman serif face like Times, regular or
  bold.

COMPOSITION
- Follow the layout the brief names: side-by-side panels, stacked bands, a
  main flow with a zoom-in inset, or the method's own shape (a loop, mirrored
  branches, a hub).
- Keep one reading direction, with parts on a shared grid: their edges and
  centers line up in rows and columns, and arrows between neighbors are
  short.
- Each region has a short title and an outline. Letter regions (a), (b), (c)
  only when the brief asks.
- An inset opens a part into the two or three steps the brief states for it,
  no further, and is linked to the part by a dashed callout.

SIZE AND DENSITY
- Modules are the largest shapes. Input, output, and data pictures are small,
  about half the height of the module they connect to or less, and have no
  frame of their own unless the brief asks for a card.
- Fill space with detail, not size: where a region has room, draw more inside
  its parts (more cells, a few steps, a small glyph). Never enlarge a shape or
  a picture to fill a gap.
- Pack the parts tightly and evenly: neighbors sit one small gap apart, about
  a label's height, and the gap is the same throughout a region. A region's
  outline hugs its parts with a narrow margin.
- Size each region to its content: a region with less to show is narrower
  or shorter, never stretched to match a neighbor, so no frame holds an
  empty corner or strip. White space separates groups; it is never a large
  blank area.

LOOK
- Outlines may be thin or bold, solid or dashed, as the style chooses. A
  shape that carries meaning keeps it: a tapered encoder, a round node, a
  database cylinder.
- Flat, plain fills. No shadows, gradients, glow, glossy surfaces, or 3D
  blocks; a stack of feature maps is drawn as offset flat sheets.

ARROWS
- Solid for data flow; dashed for losses, gradients, and auxiliary paths.
- An arrow starts and ends on the parts it connects. It never crosses a shape,
  a picture, or text, and avoids crossing other arrows. Where placement
  already shows the flow (a part inside its stage, a module beside the next),
  leave the arrow out.

SHAPES
- Boxes are rectangles with sharp, square corners, never rounded: modules,
  region frames, insets, and data cards alike.
- Every arrow runs straight or bends at right angles, feedback and loops
  included; never a curve. Route a loop around the parts in right-angle
  segments.
```

`SHAPES` (`figo/figure/guides/image_shapes.md`) is the house shape and is added only when the request carries no picture to take the look from. A reference the user picked from the library, the user's own `--ref`, and the parent candidate of an edit all leave it out: the picture's own corners and curves win there (since 2026-12-15).

## The user prompt (verbatim)

`compose_prompt`'s output, with one blank line between the sections.

```text
Draw a 16:9 method comparison for a printed width of 17.5 cm using a stage-panels layout. Three independent side-by-side panels read left to right: ‘Diffusion Policy’, ‘Our method’, ‘Equivariant Diffusion Policy’. Their processing flows downward, with comparable components aligned across columns. Give the middle panel a little more room. The immediate message is that our method changes the visual encoder while retaining the original standard diffusion backbone; the right baseline uses equivariant perception and denoising. These are alternative methods, so their panels have no interconnecting arrows.

In the left panel, place ‘Image observation’ at the top as a generic manipulation-image thumbnail. Below it draw ‘CNN vision encoder’, a compact encoder silhouette with a small bank of generic feature tiles inside. Below the encoder put ‘Diffusion backbone’, a network block holding a trajectory-and-noise motif. Place ‘Noisy action’ as a small side-input card next to the backbone, containing a disordered trajectory glyph. Finish below with ‘Noise-free action’, an orderly short trajectory or pose sequence. The baseline input and action drawings leave the camera configuration and action coordinate frame unspecified.

In the middle panel, ‘Eye-in-hand image’ is a thumbnail card with a small camera attached to a gripper pictogram inside that card. Beneath it place ‘Equivariant CNN’, drawn with an ordered bank of orientation-sensitive feature tiles inside its encoder silhouette. Make these tiles the main visual explanation of symmetry-aware perception, without adding a separate feature box. Below sits ‘Diffusion backbone’, using the same shape and internal glyph as the left panel's ordinary backbone. Its side input ‘Noisy action (gripper frame)’ contains a disordered trajectory and a local coordinate triad attached to a gripper silhouette. The output ‘Noise-free action (gripper frame)’ below contains an orderly trajectory and the same gripper-anchored triad. The paired local references show that both actions use the gripper frame.

In the right panel, the top ‘Image observation’ card contains generic manipulation imagery. It feeds ‘Equivariant vision encoder’, whose schematic encoder contains orientation-sensitive tiles related to the middle encoder's motif. Beneath it draw ‘Equivariant diffusion backbone’, a network block with orientation-sensitive feature structure as well as the denoising motif. A ‘Noisy action’ side card with a disordered trajectory enters this backbone. A ‘Noise-free action’ card beneath it shows an orderly trajectory. Leave the baseline camera and action frame unspecified.

In each panel, connect image to encoder, encoder to backbone, noisy action to backbone, and backbone to noise-free action. Keep these as separate observation-conditioning and noisy-action inputs to the backbone. The image card in the middle is the sole observation input. Treat the three trajectory outputs as essential endpoints of denoising, with no extra execution stage. Frame Averaging, proprioception, transformation proofs, performance claims, and training details remain in the caption or paper.

The user's standing preferences:

PALETTE
- Start from this palette for the figure's main fills.
- Base colors (accents, outlines, small marks): #4E79A7 #F28E2B #E15759 #76B7B2 #59A14F #EDC948 #B07AA1 #FF9DA7 #9C755F #BAB0AC
- Pastel fills (large shapes; text #222222): #CAD7E5 #FBDDBF #F6CDCD #D6E9E8 #CDE3CA #FAEFC8 #E7D7E3 #FFE2E5 #E1D6CF #EAE7E6
- Neutral: #E4E6E9.
- Use 8-12 of these hues for large fills; up to 14 base hues for small marks, each paired with a label or a distinct shape.

COLOR USE
- Other colors are fine where the drawing needs them: dark #222222 text and outlines, and the colors inside pictures.
- Neighboring or sibling modules take different hues; reuse a hue only for parts of the same kind. Text stays high-contrast on its fill.

TEXT
- Set text in a Roman serif face (Times-like); italic for mathematical identifiers.

SHARED STYLE
The look below is shared by 5 method figures of this layout from top-venue papers; one of them is attached. Draw this figure in that look.

Richness:
- Give each important processing shape a small internal schematic glyph or data motif so the computation is visible without long annotations.

Finish:
- Keep the drawing flat with thin dark outlines, modest corner rounding, and clean white or very light neutral interiors.
- Use restrained neutral outlines or dashed boundaries to separate detail regions while leaving generous white gaps around them.

Lines and text:
- Use sparse short labels in a Times-like serif face, with titles visibly larger or heavier than component labels.
- Use thin solid connectors with small filled heads, routed as straight runs or right-angle elbows between aligned elements.

Take only the look from these figures: never their modules, labels, or text.

Where looks differ, follow this order: the user's reference images, then the user's preferences and style note, then the shared style above. No style changes which modules, arrows, and labels the figure has, or the rules you were given.
```

## Reference image

The 1 image the user picked goes after the user prompt, and the prompt's `LOOK` section points at it (since 2026-12-15; the example above predates that and still shows the shared style). When the user picks "none", the shared style is sent instead and no image. The pack's `exemplars/` keeps the original, and it is scaled to a long side of 1600 px only when sent to the image model (`REFERENCE_SIDE`).

| File | Figure in the library | Original size | Sent size |
| --- | --- | --- | --- |
| `set-1-5.png` | `figurebench-dev/2406.01062` | 2813×971 | 1600×552 |

## Where each layer of the user prompt comes from

In order (`compose_prompt`):

1. **Sketch redraw line**: only when `input/sketch.png` exists.
2. **Direction prompt**: the image prompt the agent wrote for this direction in the spec session (`image_prompts` in `figure_spec.json`), written to the `image-prompt` skill: what is drawn inside and beside each component, how large it is relative to its neighbors, where it sits, how it connects, and the novel mechanism as a small picture; no colors, finish, background or arrow shapes. A complete method figure runs 700 to 800 words; `submit_spec` rejects a direction prompt that gives under 40 words per component (the requirement caps at 600), contains an excluded look term, or has text in `labelled '…'` that the spec does not have.
3. **Style input**: the reference-image sentence (with `--ref` or favorites), the `--style-preset` snippet, the hand-written `preferences.md` (its own block starting with "The user's standing preferences:", holding PALETTE / COLOR USE; left out when the user picked a library figure for this direction), and the `--style` note.
4. **The picked figure's look** (when the user picked one): `LOOK`, "draw this figure in the look of the attached figure ... Color the data marks (cells, bars, vectors) the way it does", then the four look sections of that figure's own library analysis (Palette, Text, Arrows, Depth and finish), introduced by "Its own parts are named only to show where each color and line goes; draw none of them". The analysis was written by the judge model when the library was built (`figo library analyze`); the pack keeps a copy in `exemplars/analysis.md`, which is what is read, so a resumed run sends the same words. Composition and Visual vocabulary describe that figure's layout and parts and stay out. An analysis without these sections (25 of 648 use other headings) leaves only the `LOOK` paragraph. It replaces items 4 and 5 below.
4. **Shared style contract** (when no figure is picked): starts with `SHARED STYLE`, then palette, richness, finish, lines and text, and ends with the guard "Take only the look ..." (`SET_GUARD`). When `preferences.md` has hex values, the palette block is not sent at all—one request carries one palette, and which part takes which color is left to the model. The contract does not say what a part is drawn as; that is the direction prompt's job. It comes from `exemplars.json`; `induce_style` refuses entries that ask for an excluded look.
5. **One line of precedence**: with a picked figure, `PICKED_PRECEDENCE`, only when the user has a `--style` note, a preset or their own `--ref`: those first, then the attached figure. Without one, `PRECEDENCE`, added only when the user has styles of their own: when looks conflict, the user's reference images come first, then the user's preferences and note, then the shared style; no style changes which modules, arrows and labels the figure has, or the rules that were given.

The STRUCTURE section is not sent to the image model; components and connections stay only in `figure_spec.json`, for the later SVG reconstruction and the gate.

## The 2026-12-15 change: a picked figure sets the look

Candidates drawn with a picked reference still looked far from it in color and shape (`packs/paper/a-pre-training-framework-for-relational-2`: three references in soft lavender and yellow, per-column tints, red and yellow; three candidates all in the same red, teal and navy, with square corners and grey panels). The text was overruling the picture:

| Problem | Fix |
| --- | --- |
| The standing palette in `preferences.md` outranked the reference's own colors, so every direction came out in one palette | With a picked figure, `preferences.md` is left out and the prompt carries the look sections of that figure's own library analysis: each color with its role, small accents included. (A first version measured colors from the pixels; it counted a dark red as black ink and dropped accents under 2% of the area, so it was replaced the same day.) |
| The system prompt always demanded square corners and right-angle arrows; the references had rounded corners and curved callouts | Those two rules moved to `image_shapes.md`, added only when no picture sets the look |
| The shared style described an average of 5 figures ("very light borderless fields" became grey panels) and called the attached one "one of them" | With a picked figure the shared style is not sent; the prompt says "draw in the look of the attached figure" |
| The `--style` note ranked below reference images | The note, then the user's own `--ref`, then the picked figure |

With "none" picked, nothing changed: palette, shared style and house shapes as before.

## The 2026-11-29 cleanup

`test_6`'s candidates were thin and their thumbnails oversized; the same rule was stated once in each of three layers, and there were two palettes. What was done about it:

| Problem | Fix |
| --- | --- |
| White background, flat rendering and right-angle arrows were each stated three times: in the system prompt, the preferences and the contract | The fixed look is stated once, in the system prompt (the LOOK and ARROWS sections); `preferences.md` keeps only colors, color use and the typeface |
| Two sets of hex in one request; the contract's drawing vocabulary repeated and conflicted with the direction prompt ("thumbnail with a frame") | When the user supplies a palette, the contract's palette block is not sent at all; the drawing vocabulary is removed from the contract |
| The contract brought back band tints and extruded slabs | `induce_style` rejects them per `EXCLUDED_LOOKS` |
| Direction prompts leaked tints, 3D blocks, circular arrows and invented arrow captions | `submit_spec` rejects them against the same table, and also rejects `labelled` text the spec does not have |
| Thin content: the novel mechanism cut down into the caption, parts left empty inside | `Must show` keeps the mechanism explained; the system prompt asks for content inside every part and one small picture for the key mechanism |
| Oversized thumbnails: few nodes on a large canvas, so the model enlarges to fill | The system prompt gains SIZE AND DENSITY (data pictures about half the height of their module, no frame of their own, gaps filled with detail); direction prompts state relative sizes; 21:9 is recommended when nodes are few; a direction prompt under 40 words per component is rejected |

## The 2026-11-24 cleanup


An earlier request took its look from six places (system prompt, direction prompt, preferences, contract, borrow list, reference images) that contradicted each other, with no clear precedence, and it passed reference images through as originals. What was done about it:

| Problem | Fix |
| --- | --- |
| The same thing said several times | The look belongs to the style layer: the system prompt keeps only content and structure rules; the default look moves into `image_look.md` and is added only when there is no style input at all; the borrow list (`borrow`) is deleted, since the direction prompt already says what each component is drawn as |
| Direction prompts carried look words of their own | The `image-prompt` and `intent` skills and the spec session's prompts now describe only the drawing, not the look |
| Contradictions (gradient shadows against flat, "no white space" against white space) | Gradients, shadows, depth and "fill it up" move to the default look; the style session sees the preferences, and the contract agrees with them |
| Unclear precedence | `PRECEDENCE` gives the order in one line; the opening of the system prompt narrows to "these rules come before the brief and any style; a style decides how a figure is drawn, never what it shows" |
| Reference images passed through as originals | Reference images are scaled to a long side of 1600 px (`REFERENCE_SIDE`); since 2026-11-24 the user picks 1 per direction or none, and the pack still keeps the original |
| A large total constraint | The direction prompt gained detail, but the look now comes from one place: the system prompt is about 2650 characters, the user prompt about 3500 |

Whether the images got better has to wait for a new real run.
