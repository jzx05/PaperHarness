---
id: repair-node-overlap
kind: repair
check: node_overlap
status: published
title: Fixing node_overlap
evidence: 20261121-2302-03004-r002-r003-node_overlap
---

## Applies when

The gate reports `node_overlap` errors, such as:

- node-memory and extra-inc-backbone overlap (6% of the smaller one).

## Does not apply

- The two objects are a module and the inset that zooms into it: they may touch by design; check the blueprint.

## Recipe

1. The finding names two objects and how much of the smaller one they share.
2. An object whose frame paints nothing is measured by what it draws (text, pictures, shapes), so resizing that frame changes nothing; move or shrink the drawing.
3. Move the smaller object away along the reading direction by the overlap plus a gap, or shrink it, and move its text, pictures, and attached edge ends with it.
4. Re-render; the move can make edges cross nodes or stop short (`edge_anchors`).

## Evidence

- `20261121-2302-03004-r002-r003-node_overlap`: 20261121-2302-03004 r2 → r3 by `edit`
