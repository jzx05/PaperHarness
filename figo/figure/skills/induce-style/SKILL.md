---
name: induce-style
description: Choose a set of library figures in one layout and write the style they share as a contract for the image model. Use when choosing a direction's exemplar set and writing its style contract with induce_style.
metadata:
  phases: style
---

# Induce a style from a set

One exemplar gives the image model one figure's look, quirks included, and
its candidates swing with whichever figure was picked. A set of figures in
the same layout shows what top-venue figures of that layout do *in common*.
The contract you write is that common ground. The image model reads the
contract and, when the user picks one, that single figure; it never sees the
figures' text.

## Pick the set

1. Name the direction's layout from its image prompt: a structure such as
   `stage_panels` or `pipeline_with_inset`.
2. Call `find_exemplars` with that structure. Make the query the look you
   want as well as the method, e.g. "pale stage cards, photo thumbnails,
   3D feature blocks". Every result carries an analysis of how it is drawn,
   and the search matches against it.
3. Keep five figures of that structure, the best drawn and richest in
   drawing. If the library has fewer than five, keep at least four and say
   why. A different topic is fine. The set must not mix structures. One set
   may serve several directions only if they share a structure.

## Compare

Call `compare_exemplars` with the five (or the smaller set when the library
was thin). Read their analyses against the sheet, and open a figure with
`view_exemplar` when the sheet is too small to judge a detail. If your
prompt gives the user's standing preferences,
the contract agrees with them: write what this set adds, never a trait
that contradicts them. Go through the five parts of the contract, and for
each candidate trait write down which figures show it.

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
- **finish**: dashed frames and corner radii; tinted zones, gradients, and
  shadows only when the user's preferences allow them.
- **lines_and_text**: outline and arrow weights and styles, label length,
  and text size relative to the drawing.

A trait goes in only if at least half the set shows it, rounded up.
`induce_style` refuses one with fewer, and names it. When the set has no
common hue or finish, the set is too mixed. Swap the outliers out rather
than weakening the traits.

## Fixed by the user

The user's standing preferences may fix the backdrop and arrows: white
canvas, group interiors white or a very light neutral, and straight runs or
right-angle elbows with no curves. Those are not traits to induce. Never
write tinted zones, shadows, gradients, or curved arrows into `finish` or
`lines_and_text` when the preferences exclude them.

## The contract's reach

The contract never names a reference's modules, labels, or method, nor this
figure's components: the image prompt says what is drawn, the contract only
how. You do not pick a picture for the image model: the user picks one
figure of the set afterwards, or none.

## Done

Every direction is kept in one `induce_style` call. Each direction has a set
of one structure and a contract whose every trait cites at least half of the
set.
