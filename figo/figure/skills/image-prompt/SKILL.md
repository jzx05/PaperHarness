---
name: image-prompt
description: Image prompts for the blueprint: distill the paper, idea, or long prompt to the method's core and describe it as a rich drawing with little text. Use when writing the spec's image_prompts.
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
to guess: about 20 to 30 words per component, so a figure of five parts
needs far less than one of fifteen, and never more than 350 words in all.
The detail goes into how the existing parts are
drawn, never into more parts, labels, or formulas. Write short paragraphs in
this order:

1. **The whole**: aspect ratio, layout, reading direction, what the eye
   meets first.
2. **Each region in turn** (the main flow, an inset, a bottom strip): for
   each component its label as the spec names it, what is drawn (a waveform
   for audio, a token grid for a sequence, a stack of feature maps, a noise
   texture for a noisy latent, a heatmap, a curve, a thumbnail image, a 3D
   block for a network, an icon), how large it is next to its neighbors, and
   where it sits.
3. **The connections**: which part flows into which, what each labelled
   arrow says, and which paths are dashed (gradients, losses, auxiliary).
4. **What is secondary**: the parts that should read as supporting, not as
   the method.

## Layouts and domain style

Each direction is one of the four layouts most method figures use, and each
has a skill that says how to prompt it: `layout-pipeline-inset`,
`layout-stage-panels`, `layout-stacked-rows`, `layout-method-shaped`. Pick
the ones that fit the method, best first, and read each one's skill before
writing its prompt.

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

## Shape of a prompt

A few short paragraphs, in this order: the layout and reading direction;
what the figure shows and its message; each component in reading order with
its exact label and how it looks; what crosses between regions and the main
arrows; what to leave out. Aim for clarity, not length.

## Done

The prompts are done when each one opens with its layout, places every
component of the summary in it with its exact label and what is drawn for
it, says what crosses between its regions, and differs from the others only
in layout.
