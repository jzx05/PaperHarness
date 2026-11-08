# Figure style guide

Defaults for method and framework figures. Follow the paper's existing figure
style when the user provides one.

## Layout

- One dominant reading direction: left to right for pipelines, top to bottom
  for hierarchies. Feedback loops may run against it, routed around nodes.
- Align nodes on a grid; equal spacing between siblings; equal sizes for nodes
  of the same kind.
- Group components of one stage or module in a light background frame with a
  stage label.
- Leave at least 24 canvas units between frames and 16 units of margin inside
  the canvas edge.

## Color

- At most 4 or 5 fill hues, each with a meaning (data, model, loss, output).
  Light fills (`#e8f0fb`, `#fdf0e2`, `#e7f5ea`, `#f3e8fb`) with dark strokes
  (`#4a5568`) print well and stay readable in grayscale.
- Use color consistently: the same kind of component always gets the same fill.
- Never rely on color alone; pair it with labels or shapes.

## Text

- One sans-serif family. Sizes: node labels 16 to 22, annotations 13 to 16,
  stage titles 20 to 26 (canvas units at a 1200-unit width).
- Use the paper's terminology and symbols exactly. Prefer short noun phrases.
- Math: write symbols as text (`x̂`, `z_t`, `𝓛`) or with `<tspan>` sub/superscripts.

## Arrows

- Solid arrows for data flow, dashed for optional paths, gradients, or feedback.
- Arrows attach to frame boundaries, never to text, and do not cross nodes.
  Route around with `polyline` or `path` segments when needed.
- Label arrows only when the relation is not obvious from the endpoints.
