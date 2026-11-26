---
id: repair-edge-crosses-text
kind: repair
key: edge_crosses_text
status: candidate
title: Fixing edge_crosses_text
evidence: edge-crosses-text-20261121-125238, edge-crosses-text-20261123-151054, edge-crosses-text-20261124-121211, edge-crosses-text-20261124-161443, edge-crosses-text-20261124-181806, edge-crosses-text-20261126-121247, edge-crosses-text-20261126-121247-2
---

## Applies when

The gate reports `edge_crosses_text` errors, such as:

- edge-question-llm-forward crosses the text 'Jackie ... / 10 apples ... / .'.

## Does not apply

- The text is the edge's own label: move the label, not the edge.

## Recipe

1. The finding names the edge and the text it crosses.
2. If the text spills out of its node (look for `text_overflow` on the same node), fix that first: the crossing often goes with it.
3. Otherwise move the edge's segment off the text: route it along the node's edge, or bend it around the label with one more corner.
4. If the text sits in an arrow's path by design, shift the text instead, keeping it inside its frame.

## Evidence

- `edge-crosses-text-20261121-125238`
- `edge-crosses-text-20261123-151054`
- `edge-crosses-text-20261124-121211`
- `edge-crosses-text-20261124-161443`
- `edge-crosses-text-20261124-181806`
- `edge-crosses-text-20261126-121247`
- `edge-crosses-text-20261126-121247-2`
