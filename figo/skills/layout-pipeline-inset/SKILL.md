---
name: layout-pipeline-inset
description: Pipeline-with-inset layout, a main flow plus a zoomed-in breakout of the key module. Use when writing an image prompt in this layout, or tracing a blueprint drawn in it.
metadata:
  phases: spec, draw, reconstruct
---

# Layout: pipeline with an inset

The main flow runs in one band; the module that carries the method's novelty
is opened up in a larger inset beside or below it, joined by callout lines.
It fits best when the novelty sits in one module and the paper states that
module's internals. Related figures: `find_exemplars` with
`structure="pipeline_with_inset"`.

## In the image prompt

- **Band**: the input picture, the stages in reading order, the output
  picture. The key module is one emphasized block in it, slightly larger or
  tinted. Keep the band calm: few parts, generous spacing.
- **Inset**: a framed region at least the band's height, under or to the
  right of the band, with a short title. Inside it, the module's parts and
  their flow, exactly as far as the paper states them. It is the densest,
  most detailed region of the figure.
- **Callout**: two thin dashed lines, or a soft funnel, from the module's
  corners to the inset's.
- **Losses** that train the module: small tags along the inset's bottom edge.

## Tracing it

- The callout lines are edges with `head: "none"`, dashed, marked `extra`.
- The module and its inset form an `implied` relation `by: "inset"`. A
  relation between the module and one of its parts is shown by the inset
  too: list it the same way rather than drawing an arrow.
