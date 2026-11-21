---
id: repair-text-overflow
kind: repair
check: text_overflow
status: published
title: Fixing text_overflow
evidence: 20261121-2212-09561-r003-r004-text_overflow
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

- `20261121-2212-09561-r003-r004-text_overflow`: 20261121-2212-09561 r3 → r4 by `edit`
