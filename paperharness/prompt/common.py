"""Prompt sections shared by all tasks."""

from __future__ import annotations

OUTPUT_DISCIPLINE = [
    "Before each tool call, state in one sentence what you observed and what you will change.",
    "Do not re-read files you already read in this session unless they changed.",
    "Never edit files under `.paperharness/`; the harness owns them.",
    "Finish with `finish(status, summary)`. Do not keep talking after finishing.",
]

#: What `render` returns; must match ``CanvasToolkit._observation``.
FEEDBACK = [
    "`render` records the current source as a new revision and returns the rendered "
    "image; look at it before deciding the next change.",
    "It also returns the check findings and a scene summary (object counts by role); "
    "`inspect_objects` lists each object's ID, role, and box. "
    "`error` findings must be fixed; `warning` findings deserve a look.",
    "A second image overlays each object's ID and box on the render.",
    "`finish` with status 'success' is refused while check errors remain.",
]
