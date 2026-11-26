---
id: repair-text-overflow
kind: repair
key: text_overflow
status: verified
title: Fixing text_overflow
evidence: text-overflow-20261121-125238, text-overflow-20261123-151258, text-overflow-20261123-223952, text-overflow-20261124-121944, text-overflow-20261124-161443, text-overflow-20261126-115630, text-overflow-20261126-115630-2
---

## Applies when

The gate reports `text_overflow` errors, such as:

- Text 'Jackie ... / 10 apples ... / ... Adam ..' extends outside its node frame by 11 units.

## Does not apply

- The label is a group or panel title: that is `group_containment`, not this.

## Recipe

1. Read how far the finding says the text spills and on which side.
2. Small spill (a few units): move the text inward, or take 1-2 units off its font size; keep its font size equal to its sibling labels'.
3. Larger spill: wrap the label into `<tspan x=... dy="1.2em">` lines, then re-centre the block vertically in the frame.
4. Re-render; a smaller font can collide with the next line (`text_collision`), so keep line spacing at least 1.2em.

## Evidence

- `text-overflow-20261121-125238`
- `text-overflow-20261123-151258`
- `text-overflow-20261123-223952`
- `text-overflow-20261124-121944`
- `text-overflow-20261124-161443`
- `text-overflow-20261126-115630`
- `text-overflow-20261126-115630-2`
