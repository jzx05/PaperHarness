---
id: repair-text-collision
kind: repair
check: text_collision
status: published
title: Fixing text_collision
evidence: 20261121-2302-03004-r030-r031-text_collision, 20261121-2302-03004-r034-r035-text_collision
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

- `20261121-2302-03004-r030-r031-text_collision`: 20261121-2302-03004 r30 → r31 by `edit`
- `20261121-2302-03004-r034-r035-text_collision`: 20261121-2302-03004 r34 → r35 by `edit`
