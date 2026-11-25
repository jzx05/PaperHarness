---
name: reconstruct-figure
description: Reproduce an image as editable SVG, faithful element by element - what to keep exactly, how to read the fidelity findings, and what to draw versus crop; use it in a reconstruction, with trace-blueprint for the layout.
metadata:
  phases: reconstruct
---

# Reconstruct: the same figure, editable

The user has this figure only as pixels and wants it back as SVG they can
edit. Success is a reader not telling the two apart. Every choice the
original made (where things sit, what the text says, its colors, line
weights, and font) is the specification; there is no spec file and no
designer to second-guess it. `trace-blueprint` says how to read the image into
`layout.json` and refine; this skill says what changes when the image is the
target.

## Keep, never improve

- Positions and sizes as drawn, even when uneven: the gate holds every node
  and group to its place within 2% of the canvas per edge.
- Text exactly as written: wording, case, line breaks, abbreviations, typos
  included. The OCR in `target.json` can misread a letter; the image decides,
  and the gate allows one character of difference.
- Colors, line weights, dashes, corner radii, and arrowheads as measured.
  Do not "fix" a palette, align a ragged row, or add missing arrows.

## Draw by default, crop only pictures

The user wants to edit what the original draws, so anything made of flat
shapes is drawn, however many shapes it takes:

- **Boxes, frames, arrows, text**: `layout.json` nodes, groups, edges, labels.
  A box an arrow starts or ends at is always a node, never part of a crop.
- **Rows and grids of boxes**: token rows, similarity matrices, heatmaps,
  score strips, color bars, legend swatches, stacks of layers. `trace_grid`
  draws one in a call: give the grid's region, rows, columns, and the gap
  between cells (0 when they touch); it measures every cell's fill, outline,
  and corners. A row whose boxes arrows connect to is nodes, one per box.
- **Simple symbols**: a vector icon from `find_icons` when one matches the
  drawn symbol closely; otherwise draw it.
- **Crop only pictures**: photos, natural images, rendered 3D objects, and
  dense data plots (scatter plots, curves, spectrograms). Crop tight, with no
  text and no arrow ends inside: `crop_structure` refuses a crop that holds
  either. Text on a picture is written over it as `<text>`.

## Read the findings

- `text_recall` names the original's lines with no `<text>` near their place.
  Write each one, in its box, at the original's size; a line split in two by
  the OCR is fine as one `<text>` with two `<tspan>`s.
- `original_position` names an object and how far each edge is off, as a share
  of the canvas: move or resize it back toward the layout's box.
- `crop_structure` names a crop that holds arrow ends or text: draw what it
  shows instead (nodes, `trace_grid`), and crop only the picture inside it,
  if any.
- `original_regions` names a region of the original, in its pixels, that the
  figure lacks. Zoom in with `read_blueprint` on it: usually a picture to
  `place_crop`, a thin line or arrow you missed, or a frame drawn too small.
- Scene findings (overlap, overflow, an arrow off its frame) are fixed the
  usual way, staying as close to the original as the fix allows.

Finish when the gate passes and the side-by-side shows the same figure.
