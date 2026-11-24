---
name: induce-style
description: Choose a set of library figures in one layout and write the style they share as a contract for the image model. Use when keeping a direction's set with induce_style.
metadata:
  phases: style
---

# Induce a style from a set

One exemplar gives the image model one figure's look, quirks included, and
its candidates swing with whichever figure was picked. A set of figures in
the same layout shows what top-venue figures of that layout do *in common*.
The contract you write is that common ground. The image model reads it, and
sees two of the figures, but never their text.

## Pick the set

1. Name the direction's layout from its image prompt: a structure such as
   `stage_panels` or `pipeline_with_inset`.
2. Call `find_exemplars` with that structure. Make the query the look you
   want as well as the method, e.g. "pale stage cards, photo thumbnails,
   3D feature blocks". Every result carries an analysis of how it is drawn,
   and the search matches against it.
3. Keep six figures of that structure, the best drawn and richest in
   drawing. A different topic is fine. The set must not mix structures.
   One set may serve several directions only if they share a structure.

## Compare

Call `compare_exemplars` with the six. Read their analyses against the
sheet, and open a figure with `view_exemplar` when the sheet is too small
to judge a detail. Go through the first five parts of the contract
(`borrow`, the sixth, comes after), and for each candidate trait write
down which figures show it.

- **palette**: three to eight hues with hex values, and what each one marks.
  A close hue in another figure counts.
- **vocabulary**: what each kind of thing is drawn as. Inputs and outputs
  (photo cards, documents, waveforms), modules (3D blocks, rounded cards),
  data (token strips, feature-map stacks, heatmaps), operations and losses
  (small tags, icons on arrows).
- **richness**: what drawing sits inside or beside a component, and how full
  the shapes are, e.g. "every module card holds a small glyph of what it
  computes". Never write a count of modules, panels, or arrows: those are
  the spec's.
- **finish**: tinted zones, dashed frames, gradients, shadows, corner radii.
- **lines_and_text**: outline and arrow weights and styles, label length,
  and text size relative to the drawing.

A trait goes in only if at least half the set shows it (three of six).
`induce_style` refuses one with fewer, and names it. When the set has no
common hue or finish, the set is too mixed. Swap the outliers out rather
than weakening the traits.

## Borrow and representatives

- **borrow**: the contract's sixth part, written inside `contract` beside
  the other five. Turn the strongest traits into at least three instructions
  that name *this* figure's components from `figure_spec.json`, e.g. "draw
  the encoder as a pale blue 3D block with a feature-map stack beside it".
  Never name a reference's modules, labels, or method.
- **representatives**: a field of the set, beside `contract` (not inside
  it): the two figures that show the shared style best
  *together*: different from each other, and neither an outlier.

## Done

Every direction is kept in one `induce_style` call. Each direction has a set
of one structure, a contract whose every trait cites at least half of the
set and whose `borrow` list is in this figure's terms, and two
representatives beside it.
