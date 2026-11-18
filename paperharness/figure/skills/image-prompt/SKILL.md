---
name: image-prompt
description: Distill the user's input (a paper, an idea, or a long image prompt) into the spec's image prompts, focused on the method's core and drawn richly, with little text; use it while writing figure_spec.json.
---

# Image prompt: distill the content, then ask for a rich drawing

The image model draws the blueprint the figure is reproduced from. Every
request carries a fixed system prompt (`paperharness/figure/image_system.md`)
that asks for a richly drawn method figure: illustrations and data glyphs,
panels, a zoom-in inset, depth, and little text. Your image prompt is the user
prompt beside it: it says what this figure is about and what each part looks
like. Write it in the same spirit.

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

## Describe the look

Less text, more drawing. For each component, say what is drawn, not only its
name: a waveform for audio, a token grid for a sequence, a stack of feature
maps, a noise texture for a noisy latent, a heatmap, a curve, a thumbnail
image, a 3D block for a network, an icon. Then the composition and reading
direction, the palette and what each hue means, depth (soft gradients, card
stacks, light shadows), and what should feel pale or secondary.

## Layouts

Four layouts compose 82% of the 298 reference figures of PaperBanana-Bench
(`research/ref_layouts_2026-11.md`). Each direction is one of them, with the
same content; pick the ones that fit the method, best first:

1. **Pipeline with an inset** (14%): the main flow in one band, and a zoom-in
   inset that opens the key module's internals (only what the paper states),
   linked to it by a callout. First when one module carries the method's
   novelty and the paper states its internals.
2. **Stage panels** (28%): side-by-side framed panels, one per stage or part,
   each with a short title, unlettered, read left to right; usually two to
   four. Fits methods in distinct phases.
3. **Stacked rows** (26%): two or three full-width horizontal bands, e.g.
   training above inference, or one band per branch or data stream, each on
   its own light tint with a title tab. Fits a method with two modes or
   parallel paths that share modules.
4. **Method-shaped** (16%): the drawing takes the method's own shape: a
   closed loop for an agent and its environment or iterative refinement;
   mirrored branches that fork and merge for dual encoders or
   teacher-student; a hub with spokes for a central module. With fewer than
   four directions, use it only when the method has that shape; with four,
   draw the shape the method comes closest to.

Whatever the layout, the key module may be drawn twice, as a block in the
flow and opened up beside it (an inset, or the panel that details it). The
spec names the parts; how the drawing groups them is decided later, from the
chosen blueprint.

## With related figures

The exemplars you keep (`use_exemplars`) go to the image model with every
request, with their captions and an excerpt of their method text, and the
request tells it to borrow composition and visual vocabulary only. Choose
them for structure first: a figure composed the way you want this one
(three panels, a pipeline with an inset, data drawn as glyphs) helps more
than one on the same topic drawn differently. Say in the image prompt what
to take from each, in your own words; never name their modules or copy
their labels.

## With style references

The user's reference images go to the image model with every request, but a
picture alone is ambiguous: the model may copy its content or average its
quirks. First write `notes/style.md`: what the references share in layout
direction, palette (with rough colors), shapes and corner radii, outline and
arrow weight, typography, icon use, and density; note what differs between
them and which to follow. Then describe that style in your own words in the
image prompts. Never take their content: module names, text, data, or the
method they show.

## Shape of a prompt

A few short paragraphs, in this order: what the figure shows and its message;
composition; each component in reading order with its exact label and how it
looks; the main arrows; what to leave out. Aim for clarity, not length.
