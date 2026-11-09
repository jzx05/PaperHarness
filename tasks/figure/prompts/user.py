"""User prompt sections for the figure task.

``<brief>`` and ``<paper>`` are filled by the prompt bundle; ``{{...}}``
placeholders are filled from run variables when the prompt is rendered.
"""

from __future__ import annotations

DEFAULT_BRIEF = "the paper's method overview (framework) figure"

TASK_GENERATE = """
- figure: <brief>
- paper: <paper>
- canvas: {{canvas_width}} x {{canvas_height}}
"""

BEGIN_GENERATE = (
    "Read the guides and the paper, plan the figure, then draw, render, and iterate."
)
