---
id: repair-node-overlap
kind: repair
check: node_overlap
status: verified
title: Fixing node_overlap
evidence: 20261121-2301-09474-r001-r002-node_overlap, 20261121-2302-03004-r002-r003-node_overlap
---

## Applies when

The gate reports `node_overlap` errors, such as:

- node-state-conservation and node-state-propagation overlap (3% of the smaller one).

## Does not apply

- The two objects are a module and the inset that zooms into it: they may touch by design; check the blueprint.

## Recipe

1. The finding names two objects and how much of the smaller one they share.
2. Compare their frames with what they visibly draw. A frame is the object's measured box: it must cover what the object visibly draws, no more and no less. Resize an invisible frame only to match the drawing, never to dodge a check.
3. If a frame is larger than its drawing, fit it to the drawing.
4. Otherwise move the smaller object away along the reading direction by the overlap plus a gap, or shrink it, and move its text, pictures, and attached edge ends with it.
5. Re-render; the move can make edges cross nodes or stop short (`edge_anchors`).

## Evidence

- `20261121-2301-09474-r001-r002-node_overlap`: 20261121-2301-09474 r1 → r2 by `edit`
- `20261121-2302-03004-r002-r003-node_overlap`: 20261121-2302-03004 r2 → r3 by `edit`
