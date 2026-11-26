---
id: repair-text-collision
kind: repair
key: text_collision
status: candidate
title: Fixing text_collision
evidence: text-collision-20261121-092458, text-collision-20261121-092724, text-collision-20261123-150341, text-collision-20261124-161519, text-collision-20261126-115630, text-collision-20261126-120432, text-collision-20261126-115630-2, text-collision-20261126-120432-2
---

## Applies when

The gate reports `text_collision` errors, such as:

- Texts 'fixed' and 'target' overlap.
- Texts 'Prediction:' and 'argmax' overlap.

## Does not apply

- The two texts belong to different objects that overlap: fix the objects (`node_overlap`) first.

## Recipe

1. Find the two texts the finding names; usually lines of one label written as separate `<text>` elements.
2. Increase the gap between them to at least 1.2 times the larger font size: move the lower one down, the upper one up, keeping the block centred on its owner.
3. If there is no room, reduce both font sizes by 1, or join them into one `<text>` with `<tspan dy="1.2em">` lines.
4. Re-render and check the block still fits its frame (`text_overflow`).

## Evidence

- `text-collision-20261121-092458`
- `text-collision-20261121-092724`
- `text-collision-20261123-150341`
- `text-collision-20261124-161519`
- `text-collision-20261126-115630`
- `text-collision-20261126-120432`
- `text-collision-20261126-115630-2`
- `text-collision-20261126-120432-2`
