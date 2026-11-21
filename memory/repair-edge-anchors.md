---
id: repair-edge-anchors
kind: repair
check: edge_anchors
status: verified
title: Fixing edge_anchors
evidence: 20261120-2403-05327-r002-r003-edge_anchors
---

## Applies when

The gate reports `edge_anchors` errors, such as:

- edge-feature-extraction-init-global-correlation-init-6 ends 12 units away from node-global-correlation-init.
- edge-feature-extraction-refine-transformer-13 ends 12 units away from node-transformer.

## Does not apply

- The edge points at the wrong object: change `ph-to`/`ph-from` or redraw the edge, not its end.
- The end lies on a group frame and the relation names a group: that is valid.

## Recipe

1. The finding names the edge and the frame it ends short of, with the gap.
2. Extend the edge's last (or first) segment along its current direction until it touches that frame's boundary; for an orthogonal route add one segment to the boundary.
3. Keep the arrow marker on the segment that meets the target.
4. Do not move the frame to meet the edge unless the blueprint places it there.

## Evidence

- `20261120-2403-05327-r002-r003-edge_anchors`: 20261120-2403-05327 r2 → r3 by `edit`
