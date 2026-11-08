"""User prompt sections for the poster task.

``<brief>`` and ``<paper>`` are filled by the prompt bundle; ``{{...}}``
placeholders are filled from run variables when the prompt is rendered.
"""

from __future__ import annotations

DEFAULT_BRIEF = (
    "a conference poster summarizing the paper's problem, method, and main results"
)

TASK_GENERATE = """
- mode: generate
- poster: <brief>
- paper: <paper>
- page: {{page_width}} x {{page_height}} CSS px
"""

TASK_EDIT = """
- mode: edit
- instruction: {{instruction}}
- paper: <paper>
"""

BEGIN_GENERATE = (
    "Read the guides and the paper, plan the poster, then build, render, and iterate."
)
BEGIN_EDIT = "Inspect the current poster, then apply the instruction."
