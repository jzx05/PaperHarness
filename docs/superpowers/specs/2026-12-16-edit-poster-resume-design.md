# Resume for /figo-edit and /figo-poster, as /figo-paper does

Approved 2026-12-16.

## Intent

An edit or poster run that stops (pi closed, a model error, `/figo-stop`)
continues where it stopped, the way `/figo-paper` does: the same entry,
the same session, a recap, and no question asked twice.

## Goals

- **Same entry.** `/figo-edit` and `/figo-poster` with no argument list the
  unfinished packs of their kind; picking an existing pack asks Resume /
  Start new / Archive (`Archive` hides it from the list).
- **Same session.** Going on with a pack switches back to the pi session it
  ran in (`pi_session` in its metadata) and opens with a recap: for an edit,
  the current version, the mode, and each round's request and outcome; for
  a poster, its stage and what comes next.
- **Edit remembers its mode.** The first answer to "edit / SVG / both" is
  stored in `edit.json`; a resumed run does not ask again.
- **Edit picks up an unfinished round.** A round whose plan was confirmed
  but which ended without a kept or discarded drawing (no record in
  `edit.json`'s rounds, or `failed` with no image) is offered on resume:
  "Draw the confirmed plan again" or "Drop it". Drawing reuses `plan.json`
  in that round's folder, without a new plan session.
- **Paused notice covers both.** When pi closed mid-task, the notice and the
  read-only rule name the right command (`/figo-edit`, `/figo-poster`) and
  recognise an edit pack (`edit.json`).
- **Fix:** the poster's progress sent to pi lacks `sessions`, so the recap
  would throw; send a full progress object.

## Non-goals

- No resume inside a single plan or fill session's conversation; a phase
  restarts from its files, as `/figo-paper` does.
- No change to `/figo-paper`.

## Approach

One way fits: reuse `/figo-paper`'s pieces (picker from `figo choices`,
`backToSession`, `RESUME` marker, `progressNote`, `figo archive`) and give
edit the pack fields paper and poster already have (`pi_session`, a
`progress`). Writing a separate resume system for each task would duplicate
the paper path; a generic "task registry" is more than two commands need.

## Left to the builder

Names of the new `choices` sources; the exact recap wording; how `figo
archive` recognises an edit pack.
