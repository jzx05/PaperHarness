---
name: layout-stage-panels
description: Stage-panels layout, side-by-side framed panels, one per stage or part of the method. Use when writing an image prompt in this layout, or tracing a blueprint drawn in it.
metadata:
  phases: spec, draw, reconstruct
---

# Layout: stage panels

Two to four framed panels side by side, read left to right, one per stage
(training, inference) or part of the method; three is the most common. It
fits methods in distinct phases. Related figures: `find_exemplars` with
`structure="stage_panels"`.

## In the image prompt

- **Titles**: each panel has a short title in a title strip or at its top
  left, in words (letters only if the user asked for them).
- **Proportions**: panels share a height and a top edge; widths follow their
  content, and the panel holding the key module is the widest.
- **Color**: one hue per panel, its very light tint as the panel's fill (or
  white with a dashed border in that hue), reused for the panel's parts.
- **Flow**: the arrows between panels are few and short, each stage's output
  into the next panel's input; inside a panel, the stage's own flow.
- **Ends**: a panel may open with the data it takes and close with what it
  gives, as small pictures.

## Tracing it

- A relation between two neighboring panels with no drawn arrow is
  `implied` `by: "adjacent"`; one between a panel and a part inside it is
  `by: "group"`.
