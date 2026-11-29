---
name: image-prompt
description: "Image prompts for the blueprint: distill the paper, idea, or long prompt to the method's core and describe it as a rich drawing with little text. Use when writing the spec's image_prompts."
metadata:
  phases: spec
---

# Image prompt: distill the content, then ask for a rich drawing

The image model draws the blueprint the figure is reproduced from. Every
request carries fixed rules (draw the parts the prompt names, little text,
clean structure) and a look that the style layer supplies: the user's
images and preferences, or a style shared by figures of the layout. Your
image prompt is the user prompt beside them: what this figure is about, its
layout, and what each part is drawn as. Palette, depth, finish, and line
style are not yours to describe: the style layer owns them, and a look you
invent contradicts it. Carry a look only when the user asked for one, in
their words.

## Distill

- Find the core: the few components and flows that carry the method, and what
  is new. Everything else belongs to the caption or the paper.
- Distill the content, not the drawing: drop what does not help a reader
  grasp the idea, then draw what stays richly.
- Labels are short names. No sentences or explanations in the figure.
- Formulas only where a symbol or one short equation is the clearest name for
  something; most of the paper's symbols and equations stay out, and arrows
  rarely carry one. Name in the prompt exactly the formulas of the summary;
  each one is typeset and checked in the figure, which costs the drawing
  session time.

## When the input is already a prompt or a brief

Treat it as the user's intent, not as text to carry over. Keep its message,
its overall structure, and its hard constraints (what must or must not be
shown or implied); distill the rest. A long list of exact texts or equations
in the input is a wish list: keep the ones the figure needs to be understood.
The confirmed summary (`notes/brief.md`) is your source, not the input's
wording; where an answer changed something, write only the new version.

## Describe the drawing

Less text, more drawing, and enough detail that the image model has little
to guess. A full method figure usually lands around 700 to 800 words; a
simpler figure can be shorter. Do not pad to hit a count. The detail goes
into how the existing parts are drawn, never into more parts, labels, or
formulas.

Visual detail is a suggestion, not a rule for every box. Consider a picture
where the paper or brief gives something to show: a data glyph, a small
state, a before/after, a texture, or a local relationship. Simple modules
can stay as a shape with a short label. Pick one to three hero visuals for
the mechanisms that matter most, and let the rest support them. Balance the
regions: give every region enough drawing to hold its place; do not leave one
region crowded and another nearly empty. White space separates groups; it is
not a large blank area.

Use only data, states, and relations the paper or brief supports. Never
invent a module, dataset, result, label, formula, or number to make a panel
richer. A visual treatment (a thumbnail, a heatmap, a texture) is fine when
it depicts something already named; decoration must not add meaning.

Creativity belongs in the composition and the drawing: choose the layout
that fits the method, use insets, loops, mirrors, or a zoom-in where they
clarify it, and let data change visibly along the flow. Do not add modules,
arrows, or labels to be creative. The style layer still owns palette, depth,
and finish.

Write short paragraphs in this order:

1. **The whole**: aspect ratio, layout, reading direction, the figure's
   message, and what the eye meets first.
2. **Each region in turn** (the main flow, an inset, a bottom strip): for
   each component its label as the spec names it, what is drawn (a waveform
   for audio, a token grid for a sequence, a stack of feature maps, a noise
   texture for a noisy latent, a heatmap, a curve, a thumbnail image, a 3D
   block for a network, an icon), how large it is next to its neighbors, and
   where it sits.
3. **The connections**: which part flows into which, what each labelled
   arrow says, and which paths are dashed (gradients, losses, auxiliary).
4. **What is secondary**: the parts that should read as supporting, not as
   the method, and what to leave out.

A label is a short name, never a sentence. When a fact is a phrase from the
paper, make it the data the figure shows (a speech bubble, a query card, a
caption inside a data glyph), not a caption under a box. Put the visual
richness in your prompt: a thumbnail, glyph, chart, token grid, or texture for
each part that deserves one; more drawing does not mean more labels.

## Fixed backdrop and arrows

The user's standing preferences may fix the backdrop, depth, and arrow
routing. Treat them as constraints, not style suggestions:

- Group frames are outlines only; interiors stay white or a very light
  neutral (#F7F7F7), never a palette-hued fill.
- Every arrow is a straight run or a right-angle elbow; never a curve,
  including feedback and loops. Route loops around nodes.
- Keep the look flat: simple fills, thin dark outlines, modest rounding; no
  shadows, gradients, glossy cards, or layered depth.
- Align rows and columns; one reading direction.

Do not describe a tinted zone, a shadow, a gradient, or a curved arrow that
these rules exclude.

## Text budget

The figure may carry only two kinds of text: component labels and short
panel/group titles. Everything else belongs to the caption or the paper.

- A component's `note` is a drawing hint, not a caption. For example:
  - "mark Training only" becomes a badge, icon, or dashed style;
  - "Same class / Different classes" becomes color, grouping, or position;
  - "FIFO / Momentum update" becomes a loop or update arrow.
  These are examples of the translation, not text to paste into the prompt.
- Never write status labels, annotation phrases, sublabels, explanations, or
  font-size instructions into the image prompt. Do not write "Use words
  only"; write what to draw, not what to say.
- If a fact cannot be a short component label or a visual cue, leave it to
  the caption. Prefer a symbol, icon, or spatial relation over a word.

Do not end with a checklist of global prohibitions such as "No title", "No
claims", or "Only N equations". The system prompt already carries those rules;
repeating them makes the prompt denser without changing the figure. A negative
belongs in your prompt only when it is specific to this paper, this figure, or
an explicit user request.

Group titles name panels; they do not contain every part of the figure. Shared
inputs, the decoder, and the output may sit outside every group. Do not make
the prompt say that all content belongs to the A/B/C stages.

## Layouts and domain style

Each direction is one of the four layouts most method figures use. Open its
`layout-*` skill before writing the prompt; it says how to prompt that
layout.

Read the `style-*` skill of the paper's topic too: what papers of that kind
draw. The user's own style wins over it.

The spec names the parts; how the drawing groups them is decided later, from
the chosen blueprint, so the same summary serves every layout.

## Exemplars come later

After the spec is frozen, a style session picks a set of other papers'
figures for each direction and appends the style they share to that
direction's prompt. So the prompt stays about this figure and its layout:
never mention another paper's figure.

## With style references

The user's reference images go to the image model with every request, but a
picture alone is ambiguous: the model may copy its content or average its
quirks. First write `notes/style.md`: what the references share in layout
direction, palette (with rough colors), shapes and corner radii, outline and
arrow weight, typography, icon use, and density; note what differs between
them and which to follow. Then describe that style in your own words in the
image prompts. Never take their content: module names, text, data, or the
method they show.

## Done

The prompts are done when each one opens with its layout, places every
`Must show` component of the summary in it with its exact label and what is
drawn for it, says what crosses between its regions, and differs from the
others only in layout.
