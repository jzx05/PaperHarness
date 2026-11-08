"""User prompt sections for the figure task.

``<brief>`` and ``<paper>`` are filled by the prompt bundle; ``{{...}}``
placeholders are filled from run variables when the prompt is rendered.
"""

from __future__ import annotations

DEFAULT_BRIEF = "the paper's method overview (framework) figure"

TASK_GENERATE = """
- mode: generate
- figure: <brief>
- paper: <paper>
- canvas: {{canvas_width}} x {{canvas_height}}
"""

TASK_EDIT = """
- mode: edit
- instruction: {{instruction}}
- paper: <paper>
"""

BEGIN_GENERATE = (
    "Read the guides and the paper, plan the figure, then draw, render, and iterate."
)
BEGIN_EDIT = "Inspect the current figure, then apply the instruction."
