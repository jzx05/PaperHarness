---
name: read-exemplar
description: Read another paper's method figure for its structure and look, and turn what it does well into instructions for an image prompt. Use when choosing and keeping an exemplar for a layout direction.
metadata:
  phases: spec
---

# Read an exemplar

An exemplar is a beautifully drawn figure from another paper, kept to lift
one direction's blueprint: its composition, its drawing, its finish. The
image model sees the picture and a list of what to borrow from it; it never
sees the exemplar's text. Your reading decides what it borrows, so read the
craft and leave the content behind.

## Pick

For each direction, search with its layout as the structure, then open the
two or three most promising figures with `view_exemplar`. A query may name
the look you want as well as the method ("pale cards with soft shadows,
waveforms as gradient curves"): every library figure carries an analysis of
how it is drawn, and the search matches it. Keep the one that is the most
beautiful and the richest in drawing while sharing the direction's layout;
a different topic is fine. One figure may serve several directions.

`view_exemplar` returns the figure's analysis, read once when it entered
the library as the next section describes. Start from it: check it against
the picture, and correct or extend what it misses rather than writing it
again.

## Read

Look at the full-size figure and write what it does, concretely enough
that someone could redraw its style without seeing it:

1. **Composition**: the regions, their sizes and order, the reading
   direction, what dominates and what is secondary, the margins.
2. **Visual vocabulary**: what each kind of thing is drawn as. Inputs and
   outputs (a photo card, a document, a waveform), modules (trapezoids, 3D
   blocks, rounded cards), data (token grids, feature stacks, heatmaps,
   point clouds), operations and losses (small tags, icons on arrows).
3. **Palette**: the few hues with rough hex values, what each one marks, how
   pale the fills are, where the one strong accent goes.
4. **Depth and finish**: tinted zones or dashed frames around stages,
   gradients, soft shadows, card stacks, outline weights, corner radii.
5. **Text**: how little there is, label length, where titles sit, the type's
   weight and size relative to the drawing.
6. **Arrows**: weight, straight or curved, solid or dashed, and what each
   style means.

Items 2, 3, and 4 make a figure rich and polished; be most specific there.

## Borrow

Turn the reading into instructions for this figure, one per line, each
naming what to do with this figure's own parts: "draw each stage as a pale
rounded card with a soft drop shadow", "show the input images as a fanned
stack of three photo thumbnails", "use a blue-to-violet palette at 15%
fill, with orange only on the loss tags". Write the ones that carry its
look, at least three. Name this figure's components, never the exemplar's
modules, labels, or method.

## Done

Each direction that has an exemplar holds one kept with `use_exemplars`:
its analysis covers all six points, and its borrow list turns the
strongest of them into instructions for this figure's parts.
