---
id: repair-text-overflow
kind: repair
check: text_overflow
status: verified
title: Fixing text_overflow
evidence: 20261120-2403-05327-r002-r003-text_overflow, 20261121-2212-09561-r003-r004-text_overflow, 20261121-2301-09474-r001-r002-text_overflow, 20261121-2302-03004-r033-r034-text_overflow
---

## Applies when

The gate reports `text_overflow` errors, such as:

- Text 'Warp' extends outside its node frame by 3 units.
- Text 'Feature / Extraction' extends outside its node frame by 3 units.

## Does not apply

- The text already fits but the frame is an invisible box smaller than the drawing: fix the frame to the drawing instead (see Recipe 3), not the text.
- The label is a group or panel title: that is `group_containment`, not this.

## Recipe

1. Read how far the finding says the text spills and on which side.
2. Small spill (a few units): move the text inward, or take 1-2 units off its font size; keep its font size equal to its sibling labels'.
3. A node whose visible frame is larger than its invisible `ph-frame` box: grow that box to the visible frame so the text is inside it.
4. Larger spill: wrap the label into `<tspan x=... dy="1.2em">` lines, then re-centre the block vertically in the frame.
5. Re-render; a smaller font can collide with the next line (`text_collision`), so keep line spacing at least 1.2em.

## Evidence

- `20261120-2403-05327-r002-r003-text_overflow`: 20261120-2403-05327 r2 → r3 by `edit`
- `20261121-2212-09561-r003-r004-text_overflow`: 20261121-2212-09561 r3 → r4 by `edit`
- `20261121-2301-09474-r001-r002-text_overflow`: 20261121-2301-09474 r1 → r2 by `edit`
- `20261121-2302-03004-r033-r034-text_overflow`: 20261121-2302-03004 r33 → r34 by `edit`
