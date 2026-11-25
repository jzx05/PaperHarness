---
id: family-stage-panels
kind: family
key: stage_panels
status: verified
title: Drawing stage_panels
evidence: run-20261123-115033, run-20261123-223814, run-20261124-175728
---

## Applies when

A blueprint with three stage panels and pill titles: dense pictorial content (photo crops, feature stacks, point clouds) and loss tags at the bottom.

## Does not apply

Box-and-arrow figures where every component is a plain labeled box.

## Recipe

1. Make pictorial components `shape: none` nodes. Each box covers its picture and its caption, with a crop inside. Draw the loss tags, the plus node and the title pills as vector shapes yourself.
2. "implied by adjacent" fails for nodes more than a short gap apart. For relations the blueprint never draws (pull/push into a loss), route real thin colored arrows through the panel margins or the gap between panels. Put their labels beside a horizontal segment.
3. Where the text sits outside a node's tag (a loss tag under an icon panel), make the panel the frame (`ph-frame`). Write the tag's text as a `ph-role="label"` owned by the node, so arrows can meet the panel.
4. The compiled loss tags and titles come out as traced blobs or plain colored text. Replace them in one rewrite that keeps all ids and crop images.

## Evidence

- `run-20261123-115033`
- `run-20261123-223814`
- `run-20261124-175728`
