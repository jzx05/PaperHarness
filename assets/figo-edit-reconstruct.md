# Figo Edit: reconstruct an image as editable SVG

> Redraw an image as an editable vector figure, element by element, with no
> spec; the original is the standard.

## Abstract

An image is turned back into an editable SVG. There is no spec: the original
image is the blueprint, its OCR text is frozen as the target, and an agent
traces the picture into a scene graph. The compiler measures colors, outlines,
corner radii, text sizes, and line widths from the pixels and writes a first
SVG; the agent refines it. A fidelity gate checks that every line of the
original is written near its place, every object sits where it was, no drawn
region is missing, and crops hold pictures rather than the figure's structure.
The output is an editable SVG plus PDF, PNG, and draw.io exports.

## Method

### Image as blueprint

The input is a PNG or JPEG. The edit pack's current version becomes the
blueprint of a figure pack under `svg/vN`. OCR reads the image's text lines
and freezes them as `target.json`; the hash is recorded so a later change is
caught.

### Trace the layout

The reconstruct agent reads the image and writes `layout.json`: nodes, groups,
edges, labels, illustrations to crop, and parts to draw as vectors (grids,
stacks, cylinders). It uses the shared layout skills and the reconstruct
skill. `submit_layout` measures the style from the blueprint's pixels and
compiles the first `figure.svg`.

### Refine and capture

The agent edits `figure.svg` directly or with semantic tools. Every change is
captured: the browser renders and measures the figure, the checks run, a
revision is stored, and the agent sees the findings and the comparison.

### Fidelity gate

The gate holds the figure to the original, not to a spec. Text recall: every
original line is written as SVG text near where the original shows it, within
one OCR edit. Original position: every node and group has each edge within 2%
of the canvas of its place. Original regions: no region the original draws is
missing, past 0.5% of the canvas. Crop structure: a crop holds a picture, not
arrows or lines of text. The figure's own scene checks run too; there is no
visual review, because the original is the standard.

### Delivery

The passed figure is exported as PDF, PNG, and draw.io with a report. The
figure pack keeps the editable SVG, the revisions, and the measurements.

## Figure brief

### Message

The same figure, now editable vector, held to the original.

### Shows

A left-to-right pipeline: Image, OCR targets, Trace layout, Measure from
pixels, Compile SVG, Fidelity gate, Exports. A loop goes from the gate back to
the agent's edits. A before/after pair shows the original image and the
editable SVG side by side. A gate inset lists the four fidelity checks.

### Composition

Wide, 21:9 or 16:9. The pipeline is the main row; the before/after pair sits
below it; the gate is a larger checklist at the right with the four checks
named. The agent loop returns from the gate to the trace/refine box.

### Drawing

Draw the image as a photo-like framed picture; the OCR as text lines with
boxes; the layout as a small scene graph (boxes and arrows); measurement as a
ruler and a color swatch; the compiler as an SVG file with vector nodes; the
gate as a four-item checklist; exports as PDF, PNG, and draw.io file cards.

### Constraints

No spec and no user interview: the image decides every question. The original
is the only standard; do not draw a visual reviewer. Text must be real SVG
text, not a crop. Keep labels short: Image, OCR, Layout, Measure, Compile,
Fidelity gate, SVG, PDF.
