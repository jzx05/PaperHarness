"""The style toolkit: the environment of the style session.

The session runs after the spec is frozen and before the image models draw.
For each layout direction the agent picks a set of library figures of one
structure and writes the style they share (:class:`~figo.figure.exemplars.StyleTools`);
the candidates of that direction then carry it. The agent reads the pack but
writes nothing itself: ``induce_style`` copies the sets into ``exemplars/``.
The verdict passes once every direction has its set, so the session cannot end
without one (``Toolkit.stop_decision``).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from figo.figure.exemplars import StyleTools
from figo.figure.prompts import phase_skills
from figo.library.look import liked_palettes
from figo.library.store import Library
from figo.pack import Pack
from figo.skills import SkillTools
from figo.tools.base import iter_tools
from figo.tools.common import FileAccess
from figo.tools.toolkit import Toolkit, Verdict


class StyleToolkit(Toolkit):
    """Tools and judgement for choosing each direction's set and its style."""

    def __init__(
        self,
        *,
        pack: Pack,
        library: Library,
        own_paper: str,
        directions: int,
        trace_path: Path | None = None,
        events: Callable[[str, Any], None] | None = None,
    ) -> None:
        # Read only: the agent's one output is induce_style's copy.
        access = FileAccess(base_dir=pack.root, read_roots=(pack.root,), write_roots=())
        super().__init__(access=access, trace_path=trace_path, events=events)
        self.pack = pack
        self.style = StyleTools(
            pack, library, own_paper=own_paper, directions=directions,
            liked=liked_palettes(),
        )  # fmt: skip
        self.add_tools(iter_tools(SkillTools(phase_skills("style"))))
        self.add_tools(iter_tools(self.style))

    def verdict(self) -> Verdict:
        """Passes once every direction has its set."""
        findings = [
            {"check": "style", "severity": "error", "message": problem}
            for problem in self.style.problems()
        ]
        return Verdict(
            passed=not findings,
            counts={"error": len(findings), "warning": 0, "info": 0},
            findings=findings,
        )
