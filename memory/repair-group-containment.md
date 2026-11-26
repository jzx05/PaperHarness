---
id: repair-group-containment
kind: repair
key: group_containment
status: verified
title: Fixing group_containment
evidence: group-containment-20261121-125400, group-containment-20261126-115630, group-containment-20261126-115630-2
---

## Applies when

The gate reports `group_containment` errors, such as:

- label-forward sticks out of group group-forward by 3 units.

## Does not apply

- The label is a title drawn on the group's border by design (the blueprint shows it straddling the frame): enlarge the group's background frame to the title, as below.

## Recipe

1. The finding names the member and the group, and by how much it sticks out.
2. If the member belongs inside, move it inward by that amount plus a small gap.
3. If the blueprint draws it on or above the border (a panel title), extend the group's first (background) frame to cover it; that frame must stay the group's visible area.
4. Re-render; the larger frame can now overlap neighbours.

## Evidence

- `group-containment-20261121-125400`
- `group-containment-20261126-115630`
- `group-containment-20261126-115630-2`
