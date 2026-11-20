"""Verified execution memory: what fixed a gate finding before, checked by the
environment before an agent may rely on it.

Harness VLA keeps the model frozen and lets the harness learn: a memory is
written from what a run did, replayed against the current checks, and only
then shown to agents. Here the first kind is the repair recipe: how a gate
check's error was fixed (``check: edge_anchors`` → "move the path's end onto
the frame boundary of the object the finding names").

- A memory is one Markdown file under ``memory/`` in the checkout, beside
  ``library/`` (``<home>/memory/``; :mod:`.store`), committed with it. Its
  evidence, the before and after snapshots of each repair it was learned
  from, lives in ``memory/evidence/``.
- ``figo memory extract <pack>`` mines a pack's revisions for repairs
  (:mod:`.evidence`): a check's error in one revision, gone in the next with
  its objects still there. Each repair becomes evidence of the candidate
  memory for its check; one memory per check, so repeats consolidate.
- ``figo memory verify`` replays the evidence with today's checks
  (:mod:`.verify`): the error must be found before and gone after. A
  candidate whose evidence all holds becomes ``verified``.
- A person (or pi) writes the recipe; ``figo memory publish`` lets a verified
  memory with a written recipe reach agents (``published``).
- In a run, a failing finding whose check has a published memory names it,
  and the agent reads it with ``read_memory`` (:mod:`.tools`). The run record
  keeps which memories the run could read, so an evaluation names its
  snapshot (``--memory DIR``).
"""
