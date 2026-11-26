---
name: write-memory
description: Write what this run taught into notes/memory/ so later runs can use it - fixes worth repeating, what this layout taught, this paper's figure. Use once the gate's errors are cleared, before calling finish.
metadata:
  phases: draw
---

# Write memory

`notes/memory/` is your inbox. If the gate passes the figure, the harness
merges it into memory, and later runs read it; if not, it is ignored.

## Files

- `repair-<check>.md` (`repair-text-overflow.md`): one per check whose
  errors you fixed in a way worth repeating. Skip fixes the guides already
  state.
- `family.md`: what this blueprint's layout taught: how its parts were laid
  out and built, and the pitfalls.
- `task.md`: this paper's figure: the decisions you made, the pitfalls, and
  what a run on the same paper should keep.

Write only the files you have something for.

## Each file

Exactly three sections:

```markdown
## Applies when

## Does not apply

## Recipe
```

- Name objects by role ("the edge's label", "the panel title"), never by id
  or coordinates: the next figure has other ones.
- Write what worked, as you checked it; leave out what you only tried.

## Done

Every failed check whose fix the guides do not already state has a
`repair-<check>.md`; `family.md` and `task.md` exist only when there is a
repeatable lesson.
- Keep a recipe to a few steps.
