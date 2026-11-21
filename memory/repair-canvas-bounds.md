---
id: repair-canvas-bounds
kind: repair
check: canvas_bounds
status: verified
title: Fixing canvas_bounds
evidence: 20261121-2212-09561-r001-r003-canvas_bounds
---

## Applies when

The gate reports `canvas_bounds` errors, such as:

- Text extends beyond the canvas: ['highest score']

## Does not apply

- The canvas itself is too small for the blueprint's layout: change the root `viewBox`/size only if the spec's aspect allows.

## Recipe

1. The finding names the text that runs past the canvas.
2. Wrap it into lines (`<tspan x=... dy="1.2em">`) or move it inward so its whole box is inside the viewBox with a margin of a line height.
3. If it is anchored at its start (`text-anchor` start) near the right edge, switch to `end` or `middle` anchored at the same visual spot.
4. Re-render; check it still sits beside the object it labels.

## Evidence

- `20261121-2212-09561-r001-r003-canvas_bounds`: 20261121-2212-09561 r1 → r3 by `edit`
