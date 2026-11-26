---
id: repair-edge-label-overlap
kind: repair
key: edge_label_overlap
status: verified
title: Fixing edge_label_overlap
evidence: edge-label-overlap-20261121-092432, edge-label-overlap-20261123-121009, edge-label-overlap-20261124-112237, edge-label-overlap-20261124-161443, edge-label-overlap-20261126-115953, edge-label-overlap-20261126-115953-2, edge-label-overlap-20261126-124012
---

## Applies when

The gate reports `edge_label_overlap` errors, such as:

- The label 'fixed target' of edge-etf-loss covers node-loss.

## Does not apply

- The label belongs between two nodes too close for any text: move the nodes apart first.

## Recipe

1. The finding names the edge's label and the object it covers.
2. Move the label along its edge to the free side, away from the covered frame, by the overlap plus a gap; or split it into two short lines.
3. If the edge's own end overlaps the frame (a curve ending inside it), move the end to the frame boundary.
4. Keep the label's font size equal to other edge labels; re-render for `text_collision`.

## Evidence

- `edge-label-overlap-20261121-092432`
- `edge-label-overlap-20261123-121009`
- `edge-label-overlap-20261124-112237`
- `edge-label-overlap-20261124-161443`
- `edge-label-overlap-20261126-115953`
- `edge-label-overlap-20261126-115953-2`
- `edge-label-overlap-20261126-124012`
