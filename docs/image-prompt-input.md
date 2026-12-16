# The image model's complete input (a blueprint candidate)

What the image model sees when a blueprint candidate goes out. Below is a complete input rebuilt by the current code from a real figure spec, direction 1, with the reference figure the user picked (the model itself was not called), with the source of each piece of text marked layer by layer. The decisions behind the layers are in [design.md](design.md) (the image prompt and the style).

- Assembly code: `compose_prompt`, `system_prompt` and `_draw` in `figo/figure/candidates.py`; `figo/figure/style.py`; `figo/figure/exemplars.py`; the request format is in `figo/imagegen.py`.
- Example: model `gemini-nano-banana-3`, direction 1 (`stage_panels`), 21:9. There is no sketch, no `--ref`, no favorited `*.png` at the root of `preferences/`, no `preferences.md`, and no `--style` or `--style-preset`; the user picked one figure from the direction's set of 5 as the reference.

## What one request contains

| Part | Contents | Source |
| --- | --- | --- |
| System prompt | Content and structure rules; the default look unless a picture sets the look | `figo/figure/guides/image_system.md`, `image_look.md` |
| User prompt | Direction prompt, style inputs, the picked figure's look or the shared style, precedence (see below) | `compose_prompt` |
| Input image | The sketch, or the parent candidate when editing; none in this example | `_sketch(pack)` |
| Reference images | Style references (`--ref`, else favorites; at most 3) plus the 1 figure the user picked from this direction's set (picking none is allowed), long side scaled to 1600 px | `style.images` + `exemplars.for_prompt(direction).images` |

Gemini's request body (`_gemini`): `systemInstruction` carries the system prompt; `contents` holds one `user` message whose `parts` are, in order, the user prompt text, the input image, and the reference images (PNG, `inline_data`); `generationConfig` asks for an image and nothing else, with `aspectRatio` and `imageSize`.

gpt-image (`_openai`) has no system-prompt field, so the system prompt is put in front of the user prompt with one blank line between them. A blueprint request always goes through `/images/edits` (multipart, the `image` field repeated in the order input image, then reference images); with no input image a blank white canvas goes first and the prompt opens with "The attached image is a blank white canvas ...", because the relay's model in front of the image endpoint reads a prompt that describes photos inside a figure as a request to edit a photo it was not given, and refuses it.

## The system prompt (verbatim)

`figo/figure/guides/image_system.md`:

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
- English only.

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
- Fills may be flat or softly graded, and corners square or rounded, as the
  style chooses. No drop shadows, glow, glossy surfaces, or 3D blocks; a
  stack of feature maps is drawn as offset sheets.

ARROWS
- Solid for data flow; dashed for losses, gradients, and auxiliary paths.
- An arrow starts and ends on the parts it connects. It never crosses a shape,
  a picture, or text, and avoids crossing other arrows. Where placement
  already shows the flow (a part inside its stage, a module beside the next),
  leave the arrow out.
```

It fixes neither the typeface, nor flat fills, nor square corners and right-angle arrows: a reference picture, the user's style, or the default look decides them. What it excludes is drop shadows, glow, gloss, and 3D blocks.

**The default look.** Whenever no picture sets the look (no figure picked from the library, no `--ref`, no favorite), `figo/figure/guides/image_look.md` is appended to the system prompt, and the contract's Palette section is not sent (one request carries one palette). The example above has a picked figure, so it is not appended; the text is:

```text
DEFAULT LOOK
The look of this figure. Where the user's standing preferences or style say
otherwise, follow them; a shared style in the brief adds only what this look
leaves open, and its colors give way to these.
- A soft pastel palette: pale blue, cream, peach, and lavender, with one
  warm accent (a yellow or orange mark) for the key step or the output.
  Dark navy outlines and near-black text.
- Modules are rounded rectangles with a dark outline and a soft horizontal
  wash from pale blue through cream to pale lavender or peach. Data cells
  take the same pastels, one hue per field, repeated along a sequence.
- Each region sits in a large rounded frame with a thin tinted outline and a
  near-white interior with faint diagonal hatching. Its title is large, bold,
  serif, centered along the top edge.
- Component labels are short, in an informal, hand-lettered rounded face;
  math symbols are serif italic.
- Arrows are medium gray with straight solid shafts and small triangular
  heads; the one path the method hinges on is thicker, in the pale accent.
  Grouped items sit inside dashed gray rounded outlines.
```

It defers to the user's preferences and style where they speak, and lets a shared style add only what it leaves open. Editing a candidate (the user gave feedback) does not add it; the parent candidate already has its look.

## The user prompt (verbatim)

`compose_prompt`'s output, with one blank line between the sections.

```text
Stage panels, 21:9 at 17.5 cm printed width. Draw one D-RF neuron as a continuous left-to-right computation across two adjacent, equal-height panels with aligned tops. The reader should first see one waveform separating into parallel resonant processing lanes, then a cluster of candidate spikes reduced to isolated output ticks by a threshold computed across time. Give Dendritic input just under half the width and Spike generation the slightly wider remainder. Place those two titles at the tops of the respective regions. Use the quoted component names as the complete labeling of the pictures.

Within Dendritic input put ‘Input 𝒯[t]’ halfway up the far left. Give it a short waveform about half the height of the resonator bank. Superpose quick ripples on slower broad excursions so one sequence visibly carries multiple frequencies. Deliver the entire waveform to each of three illustrative lanes under ‘Dendritic branches ωᵢ’. Stack the lanes at even intervals and let them occupy most of this panel’s height. Give the bank about half the panel width. In its left column sketch a slowly oscillating damped kernel, a moderately oscillating one and a faster one. Start each with a strong lobe and let subsequent alternating lobes diminish. Use identical horizontal spans to make their different periods immediately legible.

Within that bank place ‘FFT convolution’ once across the response column. Each kernel works on the common input. Lead each kernel to its own full sequence of real responses beside it. These strips have the same duration but emphasize different oscillations of the input, with amplitude growing where the input matches that branch. Keep the response strips at least as wide as the kernels. At their right ends put three small individual weighting marks, one per response, under the single name ‘Branch weights 𝒞ᵢ’. Bring all three weighted paths together at ‘Soma H[t]’, just inside the panel boundary. Draw a single irregular summed waveform there, wider than a kernel thumbnail, with a cluster of peaks, a quiet interval and a later isolated peak.

In Spike generation fork this one waveform at the boundary. Carry the unchanged soma potential across the upper part directly to ‘Firing’ near the upper right. Below that direct path, begin ‘Preliminary spikes at Vₚᵣₑ’ near the left edge. Redraw the same waveform against a constant original level, with a short row of vertical event ticks aligned below the samples that exceed it. Include close neighbors in the early cluster and a distant final event. Give this miniature about a third of the panel width.

Directly below the preliminary train, devote the broadest detailed area to ‘Causal Conv1d’. Keep the event locations in register. Show two copies of the same short row of positive taps shifted along the event sequence, their relative heights unchanged. In each example show the window covering only earlier cells, ending immediately before its distinct target cell. Set the examples in parallel, with each target taking its own history rather than the other target’s result. Beside these windows place ‘Adaptive threshold Vₜₕ[t]’, a trace slightly narrower than the tap diagram. Show the original level with a varying stepped contribution above it, lifted following recent events and back to its original level once they leave the window.

Feed this threshold up into the direct soma path at ‘Firing’. Make the comparison the largest single plot, with the irregular soma trace and the adaptive threshold sharing one time span. The first peak clears the threshold. A close neighbor still above the original level is now below the lifted threshold. The late isolated peak clears it again. Immediately beneath this plot, align ‘Sparse spikes S[t]’ at the same width but less than half the height. Draw just the two surviving ticks, leaving a visible gap at the suppressed event.

Keep the two soma destinations and the two inputs to firing explicit. The small weight marks and endpoint signals support the two main pictures: parallel kernel responses and the shifted history windows. Use the same event timing throughout. End the computation at the sparse train.

LOOK
Draw this figure in the look of the attached figure, a method figure from a top-venue paper: its shapes and corners, its outline and arrow styles, its typefaces, and how it fills regions and parts. Color the data marks (cells, bars, vectors) the way it does.

Palette: The two background fields are extremely pale pink, approximately `#FFF5F4`, and icy blue, approximately `#EFF6FF`. Prompt cards use a light salmon fill near `#F8D8D2` with muted brick-red outlines near `#AC5147`; response cards use powder blue near `#D8E7FA` with desaturated blue outlines near `#7894B7`. Small data marks add cyan `#ADDCEC`, pale green `#D6E8CD`, and warm orange `#EDAF68`. Saturated signal color is concentrated in bright red perturbation waveforms, approximately `#FF0000`, with deeper crimson `#AE0028` identifying selected gradient entries. Text, connectors, and structural outlines remain black.

Text: Typography is consistently serif, resembling Times New Roman. The largest text is reserved for the two bottom section titles; model names are slightly smaller and centered within their rectangles. Process labels are mostly short, regular-weight phrases placed next to arrows or beneath data strips. Input and response examples use bold, centered multiline text, with the longest prompt wrapping into several compact lines. The tall model block breaks its name across three lines. The figure is text-heavy at the inputs and outputs but avoids explanatory paragraphs elsewhere.

Arrows: Connections are thin-to-medium solid black lines with small filled arrowheads. Straight vertical arrows establish the left panel’s upward processing sequence; horizontal and vertical arrows connect the right panel’s inputs, model, loss, and gradient strips. Longer feedback connections use square, right-angle bends around the panel perimeter rather than curves. Arrowheads explicitly show the bottom loop moving right-to-left before turning upward into the perturbation update. Short labels distinguish operations such as conversion, downsampling, selection, and updating; line style does not encode these differences. Dashed strokes are reserved for data enclosures, not connections.

Depth and finish: The drawing is flat and diagrammatic, without visible gradients, shadows, perspective, or stacked-card depth. Its finish comes from softly tinted panel backgrounds, restrained colored fills, and consistent enclosure styles. Model rectangles have square corners and solid black outlines around two pixels thick. Input cards have generously rounded corners and thin colored borders; response banners have tighter rounding. Dashed data containers use medium black strokes, short evenly spaced dashes, and moderately rounded corners. Individual tokens have fine outlines, while waveform strokes have fully rounded caps. Open space, rather than extra framing, separates stages.
```

## Reference image

The 1 image the user picked goes after the user prompt, and the prompt's `LOOK` section points at it. When the user picks "none", the direction's shared style is sent instead and no image. The pack's `exemplars/` keeps the original, and it is scaled to a long side of 1600 px only when sent to the image model (`REFERENCE_SIDE`): a figure's text and thin lines survive that, and a 9000 px original is not sent whole.

| File | Figure in the library | Original size | Sent size |
| --- | --- | --- | --- |
| `set-1-2.png` | `figo-ref/icml-65673-fig01` | 2200×1099 | 1600×799 |

## Where each layer of the user prompt comes from

In order (`compose_prompt`):

1. **Sketch redraw line**: only when `input/sketch.png` exists.
2. **Direction prompt**: the image prompt the agent wrote for this direction in the spec session (`image_prompts` in `figure_spec.json`), written to the `image-prompt` skill: what is drawn inside and beside each component, how large it is relative to its neighbors, where it sits, how it connects, and the novel mechanism as a small picture; no colors, finish, background or arrow shapes. A complete method figure runs 700 to 800 words. `submit_spec` rejects a direction prompt that has under 40 words per component (the requirement caps at 600; a 450-word prompt for 15 components drew large, empty cards), asks for an excluded look (`EXCLUDED_LOOKS`: shadows, 3D blocks, gloss or glow, which contradict the system prompt), or has text in `labelled '…'` that the spec does not name (the image model draws every quoted label it is given).
3. **Style input**: the reference-image sentence (with `--ref` or favorites), the `--style-preset` snippet, the hand-written `preferences.md` (its own block starting with "The user's standing preferences:", holding PALETTE / COLOR USE; left out when the user picked a library figure for this direction), and the `--style` note.
4. **The picked figure's look** (when the user picked one): `LOOK`, "draw this figure in the look of the attached figure ... Color the data marks (cells, bars, vectors) the way it does", then the four look sections of that figure's own library analysis (Palette, Text, Arrows, Depth and finish). The analysis was written by the judge model when the library was built (`figo library analyze`); the pack keeps a copy in `exemplars/analysis.md`, which is what is read, so a resumed run sends the same words. Composition and Visual vocabulary describe that figure's layout and parts and stay out. An analysis without these sections leaves only the `LOOK` paragraph. It replaces the shared style below.
5. **Shared style contract** (when no figure is picked): starts with `SHARED STYLE`, then palette, richness, finish, lines and text, and ends with the guard "Take only the look ..." (`SET_GUARD`). The palette block is sent only when nothing else colors the figure: with the default look, or a `preferences.md` that names hex colors, it stays in the pack. The contract does not say what a part is drawn as; that is the direction prompt's job. It comes from `exemplars.json`; `induce_style` refuses entries that ask for an excluded look and traits fewer than half the set show.
6. **One line of precedence**: with a picked figure, `PICKED_PRECEDENCE`, only when the user has a `--style` note, a preset or their own `--ref`: those first, then the attached figure. With the shared style, `PRECEDENCE`, only when the user has their own reference images: when looks conflict, the user's reference images come first, then the user's preferences and note, then the shared style; no style changes which modules, arrows and labels the figure has, or the rules that were given.

Components and connections are not sent to the image model; they stay in `figure_spec.json`, for the later SVG reconstruction and the gate.

## Why the layers are built this way

- **A picked figure sets the look, and the text gives way to the picture.** A standing palette in `preferences.md` outranked the reference's own colors, so every direction came out in one palette; with a picked figure `preferences.md` is left out, and the prompt carries that figure's own analysis (each color with its role, small accents included; measuring colors from pixels counted a dark red as black ink and dropped accents under 2% of the area). The shared style describes an average of 5 figures ("very light borderless fields" became grey panels), so it is not sent with a picked figure. Where looks differ the order is the `--style` note, then the user's own `--ref`, then the picked figure.
- **The system prompt states content and structure, not look.** A fixed square-corner, right-angle rule beat references that were rounded and curved. The fixed rules are stated once, in the system prompt; the style layer owns the look, and the order between them is one line (`PRECEDENCE`), with "these rules come first, a style decides how the figure looks, never what it shows" opening the system prompt.
- **One palette per request.** Two sets of hex in one request contradict each other, so a palette from the user or the default look replaces the contract's.
- **Parts are drawn, not boxed, and kept small.** The system prompt asks for content inside every part and one small picture for the key mechanism; SIZE AND DENSITY keeps data pictures about half the height of their module with no frame of their own, because with few nodes on a large canvas the model enlarges shapes to fill the space. the `intent` skill recommends a wide ratio (21:9) when a figure has few parts.
