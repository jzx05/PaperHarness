# Figo Paper: from a paper to an editable method figure

> Figo's main task. A paper or an idea becomes an editable SVG method figure.

## Abstract

Figo turns a paper (arXiv ID, PDF, LaTeX project, or an idea written as
Markdown) into a method figure that is a real SVG source, not a picture. An
agent reads the paper, asks the user only what the paper cannot answer, and
writes a frozen figure spec. Image models draw blueprint candidates; the user
picks one. The agent traces the blueprint into a scene graph, compiles an
editable SVG, and refines it. A deterministic gate, not the agent's own claim,
decides success; the same gate checks the final PDF. The deliverables are PDF,
PNG, and draw.io.

## Method

### Input and extraction

Figo classifies the input: an arXiv ID or URL, a PDF, a LaTeX project, or an
idea. A PDF is split into sections and one image per page; a LaTeX project
gives sections, captions, figures, and authors; an arXiv paper is downloaded
and cached. The extracted material is frozen in the pack; evaluation runs hide
the paper's own method figure before the agent sees it.

### Spec session

The spec agent reads the paper text, page images, and any sketch. It asks the
user the decisions the paper cannot supply: what the figure must make obvious,
what to stress or leave out, how it should differ from the paper's own figure,
and the aspect ratio. It writes `figure_spec.json`: components, relations,
groups, labels, formulas, and one image prompt per layout direction. The spec
is frozen once submitted.

### Blueprint

For each layout direction, an image model draws a candidate from the distilled
prompt. OCR screens the candidates for text that matches the spec; the best
screened candidate is recommended. The user picks one, asks for an edit on the
image, or asks for a redraw. The chosen image becomes the blueprint.

### Draw session

The draw agent reads the blueprint and writes `layout.json`: nodes, groups,
edges, labels, illustrations to crop, and parts to draw. `submit_layout`
measures colors, outlines, radii, text sizes, and arrow widths from the
blueprint's pixels, then compiles the first `figure.svg`. The agent refines the
SVG with its file tools or semantic edit tools. Every change is captured: the
browser renders and measures the figure, the checks run, a revision is stored,
and the agent sees the findings and a blueprint/render comparison.

### Gate and delivery

When the agent wants to stop, the hard gate runs: scene checks, spec coverage,
frozen-file integrity, formulas, asset provenance, and the printed PDF. The
findings name the object and the amount, and a failing gate sends the agent
back to work. A visual review adds advice after the gate passes, never
replacing it. Delivery writes `figure.pdf`, `figure.png`, and
`figure.drawio`, plus a report; the user can accept or reject the figure.

## Figure brief

### Message

The agent only claims; the environment judges; the output is an editable SVG.

### Shows

A left-to-right pipeline: paper inputs, extraction, spec session with a user
question loop, blueprint candidates from image models, draw session, hard gate,
delivery. A visible loop goes from the gate back to the draw session. A small
inset shows the capture loop: render, measure, checks, revision, comparison.

### Composition

Wide, 21:9 or 16:9. One main row of stages; the gate as a larger shield or
checklist at the right; the refusal loop below the row; the capture inset near
the draw session. Paper sheets and an SVG file at the two ends.

### Drawing

Draw the inputs as a stack of paper, a PDF, a LaTeX folder, and a note; the
blueprint as a small framed picture with candidates behind it; the draw session
as an SVG canvas with an agent cursor; the gate as a checklist with red and
green marks; delivery as three file cards (PDF, PNG, draw.io).

### Constraints

Show the harness loop, not a generic ML pipeline. Do not invent components or
numbers. The gate is the only success decision; the agent is a worker inside
the loop. Keep labels short: Input, Extract, Spec, Blueprint, Draw, Gate,
Deliver.
