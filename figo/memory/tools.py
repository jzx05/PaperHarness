"""What agents see of memory: a hint beside a failing finding, and ``read_memory``.

Only published memories reach a run. A hint names the memory and says what it
is for; the agent reads it when it decides the finding is the one to fix. The
recipe is prose bound to object roles, so the agent rebinds it to the objects
its own finding names.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from figo.memory.store import Memory, snapshot
from figo.tools.base import ToolResult, tool, tool_error


class MemoryTools:
    """``read_memory`` over a fixed set of published memories."""

    def __init__(self, memories: Sequence[Memory]) -> None:
        self._memories = {m.id: m for m in memories}
        self._by_check = {m.check: m for m in memories}

    def snapshot(self) -> dict[str, object]:
        """The run record's note of which memories the run could read."""
        return snapshot(list(self._memories.values()))

    def hints(self, findings: Iterable[Mapping[str, Any]]) -> list[str]:
        """One line per failing check with a memory, in the findings' order."""
        checks = dict.fromkeys(
            f["check"] for f in findings if f.get("severity") == "error"
        )
        return [
            f"A verified fix exists for {check}: read_memory(id={memory.id!r}) "
            f"({memory.title})."
            for check in checks
            if (memory := self._by_check.get(check))
        ]

    @tool(readonly=True)
    def read_memory(self, id: str) -> ToolResult:
        """Read a verified fix a finding pointed you to: when it applies, when it does not, and the recipe.

        Args:
            id: The memory's id, as the hint gave it.
        """
        memory = self._memories.get(id)
        if memory is None:
            return tool_error(
                "unknown_memory", f"no memory {id!r}; known: {sorted(self._memories)}"
            )
        return ToolResult(
            data={
                "id": memory.id,
                "check": memory.check,
                "applies_when": memory.section("Applies when"),
                "does_not_apply": memory.section("Does not apply"),
                "recipe": memory.section("Recipe"),
            }
        )
