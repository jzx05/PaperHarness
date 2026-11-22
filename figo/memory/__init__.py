"""Memory: what runs the gate passed taught, checked before a run relies on it.

Harness VLA keeps the model frozen and lets the harness learn; this follows
its RPent implementation (``docs/memory.md``):

- Three kinds of record, one Markdown file each under ``memory/`` in the
  checkout (:mod:`.store`): ``repair`` (how a check's error was fixed, read
  by every run), ``family`` (how a layout structure was drawn, read by runs
  of that layout), ``task`` (how one paper's figure was drawn, read by runs
  of that paper). Runs find theirs by key (:mod:`.keys`), not by search.
- Evidence (:mod:`.evidence`): a repair's before and after snapshots, mined
  from a pack's revisions; a passed run's tool calls, figure, and layout.
- A record's level is counted from its evidence (``store.level``): a repair
  only once each fix replays with today's checks (:mod:`.verify`). Runs read
  ``probable`` and ``verified`` records whose sections are written.
- The draw agent drafts what it learned in its pack's inbox (:mod:`.inbox`);
  when the gate passes the figure, the harness merges it all (:mod:`.learn`):
  evidence, and drafts into unwritten records. A written record keeps its
  text; a differing draft is archived for a person.
- In a run, the prompt lists what the agent may read, a failing check with a
  repair record names it, and ``read_memory`` returns it (:mod:`.tools`). The
  run record keeps which records it read; an evaluation reads a frozen copy
  (``--memory DIR``) and learns nothing.
"""
