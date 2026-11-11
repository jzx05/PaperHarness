# SVG conventions for PaperHarness figures

The harness reads structure from these annotations. Following them makes the
figure checkable (coverage of the spec, overlaps, overflow, arrow anchoring),
diffable across edits, and editable by hand later. They are plain SVG
attributes, so every SVG editor keeps them.

## Canvas

- Root: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 W H" width="W" height="H">`.
  The starting `figure.svg` already has the size the spec asks for; keep it.
- All content stays inside `0..W` x `0..H`. Coordinates below are canvas units.
- The content (the boxes of all annotated objects together) must span at
  least 90% of the canvas width and 90% of its height. Spread the layout or
  enlarge objects rather than leaving wide margins; a background rectangle
  does not count as content.
- Put reusable definitions (markers, gradients) in `<defs>`. The template
  defines the arrowhead `#ph-arrow`; use `marker-end="url(#ph-arrow)"`.

## Objects

| Role | Markup | Notes |
| --- | --- | --- |
| node | `<g id="node-x" data-ph-role="node" data-ph-label="X">` | One per spec component, with the component's `id` and `label`. First child is the frame shape (`rect`, `ellipse`, `circle`, `polygon`, `path`), then text and icons. Mark a different frame with `data-ph-frame`. |
| edge | `<g id="edge-a-b" data-ph-role="edge" data-ph-from="node-a" data-ph-to="node-b">` | One per spec relation, from its `source` to its `target` (component or group ids). One `path`, `line`, or `polyline` that starts on the source frame boundary and ends on the target frame boundary. |
| group | `<g id="group-x" data-ph-role="group">` | One per spec group: a background frame first, then the member nodes inside it. |
| label | `<g id="label-x" data-ph-role="label">` or `<text id=... data-ph-role="label">` | Captions, stage names, annotations. |
| legend | `data-ph-role="legend"` | Legend block; its text must fit its frame. |
| title | `data-ph-role="title"` | Figure-internal title, if any. |

- `data-ph-label` carries the spec label exactly. The visible text may be
  shorter, split across lines, or absent where an icon or shape says enough.
- Nodes that are not in the spec draw a warning; add them only to illustrate
  a spec component.

## IDs

- Every element with `data-ph-role` needs a unique `id`.
- Nodes and groups use the ids the spec gives them. Name edges and labels
  descriptively: `edge-encoder-fusion`, `label-stage-1`. Never renumber IDs
  when editing; edits and diffs rely on them.

## Text

- Text inherits the canvas root's `font-family` (Liberation Sans first, the face
  of `render_formula` output) at the regular weight. Keep that attribute when
  you rewrite the file, and set no `font-weight` on text.
- Formulas: `render_formula(latex, font_size, x, y)` returns a nested `<svg>`
  sized for text of `font_size`, so its strokes scale with the letters and it
  matches the labels. Paste `svg` inside the component's node group as returned;
  move it by changing `x` and `y` (the result's `width` and `height` tell you
  how much room it takes). Do not edit its paths or ids: the gate finds the
  formula by its ids, so a formula drawn with `<text>` or `<tspan>` does not
  count. Keep the label's words as `<text>` beside it.
- Give every `<text>` an explicit `font-size`. Text must print at 6 pt or more
  at the figure's printed width; the drawing prompt gives the smallest
  `font-size` in canvas units.
- Use `text-anchor="middle"` and `dominant-baseline="middle"` to center labels
  in frames. Multi-line labels: `<tspan x="..." dy="1.2em">` per line.
- Text must stay inside its node frame and off other text. Shorten or wrap
  labels, or enlarge the frame, rather than letting text spill.
- Do not use `<foreignObject>`; it is not portable to LaTeX/PDF workflows.
- Draw shapes and text as SVG elements. Do not embed a picture of the figure,
  such as the quick version: the export must be a vector PDF.

## Example

```svg
<g id="group-encoding" data-ph-role="group">
  <rect x="60" y="120" width="520" height="200" rx="14" fill="#f4f6fa" stroke="#a0aec0" stroke-dasharray="6 4"/>
  <text x="80" y="148" font-size="18">Encoding</text>
  <g id="node-encoder" data-ph-role="node" data-ph-label="Image Encoder">
    <rect x="80" y="180" width="180" height="80" rx="10" fill="#e8f0fb" stroke="#4a5568" stroke-width="1.5"/>
    <text x="170" y="220" text-anchor="middle" dominant-baseline="middle" font-size="20">Image Encoder</text>
  </g>
  <g id="node-fusion" data-ph-role="node" data-ph-label="Fusion">
    <rect x="380" y="180" width="160" height="80" rx="10" fill="#fdf0e2" stroke="#4a5568" stroke-width="1.5"/>
    <text x="460" y="220" text-anchor="middle" dominant-baseline="middle" font-size="20">Fusion</text>
  </g>
</g>
<g id="edge-encoder-fusion" data-ph-role="edge" data-ph-from="node-encoder" data-ph-to="node-fusion">
  <path d="M 260 220 L 380 220" fill="none" stroke="#4a5568" stroke-width="2" marker-end="url(#ph-arrow)"/>
</g>
```
