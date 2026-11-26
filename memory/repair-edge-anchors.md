---
id: repair-edge-anchors
kind: repair
key: edge_anchors
status: candidate
title: Fixing edge_anchors
evidence: edge-anchors-20261123-120409, edge-anchors-20261124-112237, edge-anchors-20261124-121211, edge-anchors-20261126-122037, edge-anchors-20261126-122037-2
---

## Applies when

An edge_anchors error says an edge starts or ends N units away from a node whose frame paints nothing (shape none, a picture plus a label).

## Does not apply

Nodes with a visible frame shape. There, move the endpoint onto the drawn outline.

## Recipe

1. The check measures an invisible frame by what it paints: the bounding box of its pictures and its text. Resizing the invisible rect does nothing.
2. Anchor the endpoint on that painted box. A text line wider than the picture moves the side out to the text's edge.
3. If a node paints only text (a chart missing, say), first `place_crop` its picture into the node. Then the box covers the picture and the arrows can land on it.

## Evidence

- `edge-anchors-20261123-120409`
- `edge-anchors-20261124-112237`
- `edge-anchors-20261124-121211`
- `edge-anchors-20261126-122037`
- `edge-anchors-20261126-122037-2`
