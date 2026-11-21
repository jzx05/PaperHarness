---
id: repair-edge-label-overlap
kind: repair
check: edge_label_overlap
status: candidate
title: Fixing edge_label_overlap
evidence: 20261121-2301-09474-r003-r004-edge_label_overlap, 20261121-2302-03004-r026-r027-edge_label_overlap, 20261121-2302-03004-r033-r034-edge_label_overlap
---

## Applies when

The gate reports `edge_label_overlap` errors, such as:

- The label 'next layer' of edge-state-propagation-diffusivity-inference covers node-state-conservation.

## Does not apply

- The label belongs between two nodes too close for any text: move the nodes apart first.

## Recipe

1. The finding names the edge's label and the object it covers.
2. Move the label along its edge to the free side, away from the covered frame, by the overlap plus a gap; or split it into two short lines.
3. If the edge's own end overlaps the frame (a curve ending inside it), move the end to the frame boundary.
4. Keep the label's font size equal to other edge labels; re-render for `text_collision`.

## Evidence

- `20261121-2301-09474-r003-r004-edge_label_overlap`: 20261121-2301-09474 r3 → r4 by `edit`
- `20261121-2302-03004-r026-r027-edge_label_overlap`: 20261121-2302-03004 r26 → r27 by `edit`
- `20261121-2302-03004-r033-r034-edge_label_overlap`: 20261121-2302-03004 r33 → r34 by `edit`
