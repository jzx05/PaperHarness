---
id: repair-edge-crosses-node
kind: repair
check: edge_crosses_node
status: verified
title: Fixing edge_crosses_node
evidence: 20261121-2212-09561-r001-r003-edge_crosses_node
---

## Applies when

The gate reports `edge_crosses_node` errors, such as:

- callout-backward-2 passes through node-score for 230 units; route it around the frame.

## Does not apply

- The crossed object is the edge's own source or target (a group the edge leaves or enters): end the edge on that frame's boundary instead (`edge_anchors`).

## Recipe

1. The finding names the edge, the frame it crosses, and for how long.
2. Look at the blueprint for where the edge really runs; a long crossing usually means a straight line between distant ends.
3. Redraw the path between the two frames' nearest boundaries, around the crossed frame with orthogonal corners, or shorten a callout to end on the frame it points at.
4. Keep `ph-from`/`ph-to` unchanged.

## Evidence

- `20261121-2212-09561-r001-r003-edge_crosses_node`: 20261121-2212-09561 r1 → r3 by `edit`
