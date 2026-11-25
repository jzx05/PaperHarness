"""Editing an existing image (M10, ``docs/edit.md``), apart from the figure task.

Revise stage, inner to outer:

- :mod:`~figo.edit.pack`: the edit pack, its versions and rounds.
- :mod:`~figo.edit.settings`: the gpt-image models of ``[[edit.models]]``.
- :mod:`~figo.edit.plan`: the plan of one edit and what keeps it from being drawn.
- :mod:`~figo.edit.pixels`: canvas, pasting back, registration.
- :mod:`~figo.edit.checks`: the gate of one edit.
- :mod:`~figo.edit.revise`: one round's drawing, from plan to checked edit.
- :mod:`~figo.edit.plan_session`: the agent session that writes the plan with the user.
- :mod:`~figo.edit.session`: the rounds with the user.

Reconstruct stage:

- :mod:`~figo.edit.reconstruct`: the image redrawn as SVG, with no spec.
- :mod:`~figo.edit.fidelity`: the reconstruction's gate.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

#: The skills of the edit sessions (``edit-plan``, ``reconstruct-figure``).
SKILLS_DIR = Path(__file__).resolve().parent / "skills"

#: Sends one progress event to pi: ``(kind, data)``.
Emit = Callable[[str, Any], None]
