---
id: family-pipeline-with-inset
kind: family
key: pipeline_with_inset
status: verified
title: Drawing pipeline_with_inset
evidence: run-20261121-124233, run-20261121-141656, run-20261123-144652, run-20261124-110624, run-20261124-115626
---

## Applies when

A pipeline-with-inset blueprint: a main band of stages on top, a small "module" box in the band, and a large framed inset below that opens that module up, joined by dashed callout lines. The inset holds 3D-ish drawings (feature-map stacks, a surface, dots along a ray) that stand for spec data components.

## Does not apply

Blueprints whose inset parts are plain labeled boxes. Those trace directly as nodes and need no hand-drawn content.

## Recipe

- Map the band's frame to the spec group, even when its drawn title differs. The small module box becomes an extra, and the inset becomes a group with `zooms` on that extra. The compiler then makes the callouts itself, so do not add callout edges in layout.json. Fix their endpoints in the SVG so they land on the inset's top edge.
- An arrow the blueprint draws into the zoomed module box still has to end on the inset group's frame. Route the spec edge down the gap to the inset's top edge.
- Inset groups can come out of the compiler as wild traced polygons, and invisible nodes (`shape: none`) with no crop come out empty. Expect to rewrite the inset in the SVG: give the group a plain rounded rect, and draw the stacks as parallelogram polygons (back to front) inside their nodes.
- Do not crop drawings that carry the blueprint's old arrow stubs if your routing differs. Redraw them as vectors instead.
- For an invisible-frame node, the checks use the painted bbox as the frame. Read it with `inspect_objects` and start or end arrows exactly on that bbox. Put a decorative line (a dotted ray) inside the target node so the incoming arrow can stop where the blueprint's arrow tip is.
- An edge label the blueprint draws inside a module box fails `edge_label_overlap`. Narrow the module's inner box so the label sits beside it, inside the stage group, below the arrow.
- Zoom images in `read_blueprint` can mislead near the right border. Re-zoom tightly on any object whose edges disagree with the overview.

## Evidence

- `run-20261121-124233`
- `run-20261121-141656`
- `run-20261123-144652`
- `run-20261124-110624`
- `run-20261124-115626`
