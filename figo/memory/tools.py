"""What agents see of memory: an index in the prompt, a hint beside a failing
finding, and ``read_memory``.

A run reads the records confident enough to trust (``Memory.readable``) of
three kinds: every repair record, its layout's family record, and its paper's
task record (``select``). The prompt lists them, one line each, so the agent
can read one before it needs it; a failing check with a repair record also
names it. ``read_memory`` returns the three sections and the level, never
the evidence: the recipe is prose bound to object roles, which the agent
rebinds to its own figure.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from figo.memory.store import Memory, MemoryStore, snapshot
from figo.tools.base import ToolResult, tool, tool_error


def select(store: MemoryStore, layout: str | None, paper: str | None) -> list[Memory]:
    """The readable records a run of ``layout`` on ``paper`` gets."""
    wanted = {"family": layout, "task": paper}
    return [
        m
        for m in store.all()
        if m.readable and (m.kind == "repair" or m.key == wanted.get(m.kind))
    ]


def memory_section(tools: MemoryTools | None) -> str:
    """The prompt's memory section; "" when the run reads none."""
    if tools is None:
        return ""
    return (
        "\n\n## Memory\n\nExperience from earlier runs that the gate passed. Read one "
        "with `read_memory` when it applies, before you need it:\n\n" + tools.index()
    )


class MemoryTools:
    """``read_memory`` over a fixed set of records."""

    def __init__(self, memories: Sequence[Memory]) -> None:
        self._memories = {m.id: m for m in memories}
        self._repairs = {m.key: m for m in memories if m.kind == "repair"}

    def snapshot(self) -> dict[str, object]:
        """The run record's note of which memories the run could read."""
        return snapshot(list(self._memories.values()))

    def index(self) -> str:
        """The prompt's list of what the agent may read, one line each."""
        about = {
            "repair": "fixing",
            "family": "drawing the layout",
            "task": "this paper:",
        }
        return "\n".join(
            f"- `{m.id}` ({m.status}, {len(m.evidence)} evidence): {about[m.kind]} {m.key}"
            for m in self._memories.values()
        )

    def hints(self, findings: Iterable[Mapping[str, Any]]) -> list[str]:
        """One line per failing check with a repair record, in the findings' order."""
        checks = dict.fromkeys(
            f["check"] for f in findings if f.get("severity") == "error"
        )
        return [
            f"A {memory.status} fix exists for {check}: read_memory(id={memory.id!r})."
            for check in checks
            if (memory := self._repairs.get(check))
        ]

    @tool(readonly=True)
    def read_memory(self, id: str) -> ToolResult:
        """Read a memory the prompt lists or a finding names: when it applies, when it does not, and what to do.

        Args:
            id: The memory's id, as listed.
        """
        memory = self._memories.get(id)
        if memory is None:
            return tool_error(
                "unknown_memory", f"no memory {id!r}; known: {sorted(self._memories)}"
            )
        return ToolResult(
            data={
                "id": memory.id,
                "about": f"{memory.kind}: {memory.key}",
                "level": memory.status,
                "applies_when": memory.section("Applies when"),
                "does_not_apply": memory.section("Does not apply"),
                "recipe": memory.section("Recipe"),
            }
        )
