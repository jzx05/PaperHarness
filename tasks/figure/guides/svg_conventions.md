# SVG conventions for PaperHarness figures

The harness reads structure from these annotations. Following them makes the
figure checkable (overlaps, overflow, arrow anchoring), diffable across edits,
and reusable in posters. They are plain SVG attributes, so every SVG editor
keeps them.

## Canvas

- Root: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 W H" width="W" height="H">`.
- All content stays inside `0..W` x `0..H`. Coordinates below are canvas units.
- Put reusable definitions (markers, gradients) in `<defs>`. The template
  defines the arrowhead `#ph-arrow`; use `marker-end="url(#ph-arrow)"`.

## Objects

| Role | Markup | Notes |
| --- | --- | --- |
| node | `<g id="node-x" data-ph-role="node">` | First child is the frame shape (`rect`, `ellipse`, `circle`, `polygon`, `path`), then text and icons. Mark a different frame with `data-ph-frame`. |
| edge | `<g id="edge-a-b" data-ph-role="edge" data-ph-from="node-a" data-ph-to="node-b">` | One `path`, `line`, or `polyline`; it starts on the source frame boundary and ends on the target frame boundary. |
| group | `<g id="group-x" data-ph-role="group">` | A background frame first, then member nodes inside it. |
| label | `<g id="label-x" data-ph-role="label">` or `<text id=... data-ph-role="label">` | Captions, stage names, annotations. |
| legend | `data-ph-role="legend"` | Legend block; its text must fit its frame. |
| title | `data-ph-role="title"` | Figure-internal title, if any. |

Optional attributes:

- `data-ph-label="Encoder"`: canonical label when the visible text is
  abbreviated or split across lines.
- `data-ph-source="s3"`: the paper section (ID from `paper_outline`) the
  object comes from.

## IDs

- Every element with `data-ph-role` needs a unique `id`.
- Use descriptive, stable IDs: `node-image-encoder`, `edge-encoder-fusion`,
  `group-stage-1`. Never renumber IDs when editing; edits and diffs rely on them.

## Text

- Give every `<text>` an explicit `font-size`. Use `text-anchor="middle"` and
  `dominant-baseline="middle"` to center labels in frames.
- Multi-line labels: `<tspan x="..." dy="1.2em">` per line.
- Text must stay inside its node frame. Shorten or wrap labels, or enlarge the
  frame, rather than letting text spill.
- Do not use `<foreignObject>`; it is not portable to LaTeX/PDF workflows.

## Example

```svg
<g id="node-encoder" data-ph-role="node" data-ph-source="s3">
  <rect x="80" y="160" width="180" height="80" rx="10" fill="#e8f0fb" stroke="#4a5568" stroke-width="1.5"/>
  <text x="170" y="200" text-anchor="middle" dominant-baseline="middle" font-size="20">Image Encoder</text>
</g>
<g id="node-fusion" data-ph-role="node" data-ph-source="s4">
  <rect x="380" y="160" width="160" height="80" rx="10" fill="#fdf0e2" stroke="#4a5568" stroke-width="1.5"/>
  <text x="460" y="200" text-anchor="middle" dominant-baseline="middle" font-size="20">Fusion</text>
</g>
<g id="edge-encoder-fusion" data-ph-role="edge" data-ph-from="node-encoder" data-ph-to="node-fusion">
  <path d="M 260 200 L 380 200" fill="none" stroke="#4a5568" stroke-width="2" marker-end="url(#ph-arrow)"/>
</g>
```
