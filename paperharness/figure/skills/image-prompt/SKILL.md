---
name: image-prompt
description: Distill the user's input (a paper, an idea, or a long image prompt) into the spec's image prompts, focused on the method's core and on a beautiful, uncluttered figure; use it while writing figure_spec.json.
---

# Image prompt: distill, then describe a beautiful figure

The image model draws the blueprint the figure is reproduced from. Every
request carries a fixed system prompt (`paperharness/figure/image_system.md`)
that asks for a distilled, beautiful, uncluttered method figure. Your image
prompt is the user prompt beside it: it says what this figure is about. Write
it in the same spirit.

## Distill

- Find the core: the few components and flows that carry the method, and what
  is new. Everything else belongs to the caption or the paper.
- Fewer, larger elements beat many small ones. Merge or drop what does not
  help a reader grasp the idea at a glance.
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

Say how the figure should look as well as what it shows: the composition and
reading direction, the palette and what each hue means, where icons or small
illustrations replace words, and what should feel pale or secondary.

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
