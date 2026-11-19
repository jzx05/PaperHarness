"""Exemplars for one figure: one per layout direction, read by the spec agent.

The spec agent searches the library (:mod:`paperharness.library`) once per
direction, with that direction's layout, and picks the best drawn figure.
It opens it at full size (``view_exemplar``), reads its structure and look
(the ``read-exemplar`` skill), and keeps it for that direction with its
analysis and a list of what to borrow (``use_exemplars``).

Each candidate request then carries only its own direction's exemplar: the
picture, and the borrow list as concrete instructions. The exemplar's
caption and method text never go in, so the image model takes the look, not
the content. The choice is copied into the pack (``exemplars/``) when it is
made, the analysis included, so the pack shows what the model saw even after
the library changes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from paperharness.library.search import contact_sheet, search, search_pool
from paperharness.library.store import Exemplar, Library
from paperharness.library.taxonomy import Structure, Topic
from paperharness.tools.base import ToolResult, tool, tool_error
from paperharness.utils.images import scale_png
from paperharness.utils.io import (
    read_json,
    write_bytes_atomic,
    write_json_atomic,
    write_text_atomic,
)

if TYPE_CHECKING:
    from paperharness.pack import Pack

#: Longest side of an exemplar shown to the agent: its palette and drawing
#: stay readable, and the image stays within what a model takes in one block.
VIEW_SIDE = 1600
EXEMPLAR_PROMPT = (
    "The attached figure is a style reference for this layout, from another "
    "paper. Borrow from it:"
)
EXEMPLAR_GUARD = (
    "Take only its composition and drawing style; draw this figure's own "
    "content, and never copy the reference's modules, labels, or text."
)


class Choice(BaseModel):
    direction: int = Field(
        ge=1, description="The image prompt this exemplar serves, from 1."
    )
    id: str = Field(description="An exemplar id from find_exemplars.")
    analysis: str = Field(
        min_length=200,
        description="What the figure does, as the read-exemplar skill lays out: "
        "composition, visual vocabulary, palette, depth, text, arrows.",
    )
    borrow: list[str] = Field(
        min_length=3,
        description="Concrete instructions for the image model, one per item, "
        "e.g. 'each stage on a pale card with a soft shadow'.",
    )


@dataclass(frozen=True)
class ExemplarInput:
    """What one direction's request carries from its exemplar; empty without one."""

    id: str | None = None
    #: ``(file name, PNG bytes)``, none or one.
    images: tuple[tuple[str, bytes], ...] = ()
    lines: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExemplarInputs:
    """Every direction's exemplar, from the pack's copy."""

    #: Keyed by direction as the agent numbers them, from 1.
    by_direction: dict[int, ExemplarInput]

    def for_prompt(self, index: int) -> ExemplarInput:
        """The exemplar of the image prompt at ``index`` (from 0), or an empty one."""
        return self.by_direction.get(index + 1, ExemplarInput())


def exemplar_inputs(pack: Pack) -> ExemplarInputs:
    if not pack.exemplars_path.is_file():
        return ExemplarInputs({})
    folder = pack.exemplars_dir
    return ExemplarInputs({
        record["direction"]: ExemplarInput(
            id=record["id"],
            images=((record["image"], (folder / record["image"]).read_bytes()),),
            lines=(EXEMPLAR_PROMPT, _bullets(record["borrow"]), EXEMPLAR_GUARD),
        )
        for record in read_json(pack.exemplars_path)
    })  # fmt: skip


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


class ExemplarTools:
    """``find_exemplars``, ``view_exemplar``, and ``use_exemplars`` for a spec session."""

    def __init__(
        self, pack: Pack, library: Library, *, own_paper: str, directions: int
    ) -> None:
        self._pack = pack
        self._library = library
        #: The paper being drawn: its own figure must never come back.
        self._own = own_paper
        self._directions = directions

    @tool(readonly=True)
    def find_exemplars(
        self, query: str, topic: Topic | None = None, structure: Structure | None = None
    ) -> ToolResult:
        """Search the library of other papers' method figures; returns a numbered contact sheet and the list. Search once per layout direction, with its layout as the structure.

        Args:
            query: What the figure shows (the method, its parts, its data), and the look you want.
            topic: The topic to prefer.
            structure: The layout of the direction you search for.
        """
        found = search(
            self._library,
            query,
            topic=topic,
            structure=structure,
            exclude_papers=[self._own],
        )
        listed: list[dict[str, Any]] = [
            {
                "number": number,
                "id": e.id,
                "caption": e.caption[:200],
                "structure": e.structure,
            }
            for number, e in enumerate(found, 1)
        ]
        images = [contact_sheet(self._library, found)] if found else []
        return ToolResult(data={"exemplars": listed}, images=images)

    @tool(readonly=True)
    def view_exemplar(self, id: str) -> ToolResult:
        """Open one exemplar at full size, to read its structure and look before keeping it.

        Args:
            id: An exemplar id from find_exemplars.
        """
        exemplar = self._allowed().get(id)
        if exemplar is None:
            return tool_error("unknown_exemplar", f"not in the library: {id}")
        image = scale_png(self._library.image_path(id).read_bytes(), max_side=VIEW_SIDE)
        return ToolResult(
            data={
                "id": id,
                "structure": exemplar.structure,
                "caption": exemplar.caption,
                "analysis": exemplar.analysis,
            },
            images=[image],
        )

    @tool
    def use_exemplars(self, choices: list[Choice]) -> ToolResult:
        """Keep one exemplar per layout direction, each with your analysis and what its image prompt borrows. Calling again replaces the choice; an empty list uses none.

        Args:
            choices: At most one per direction; one figure may serve several.
        """
        directions = [c.direction for c in choices]
        if len(set(directions)) < len(directions):
            return tool_error(
                "one_per_direction", "keep at most one exemplar per direction"
            )
        if beyond := [d for d in directions if d > self._directions]:
            return tool_error(
                "no_such_direction",
                f"directions run from 1 to {self._directions}, not {beyond}",
            )
        allowed = self._allowed()
        if unknown := [c.id for c in choices if c.id not in allowed]:
            return tool_error("unknown_exemplar", f"not in the library: {unknown}")
        keep(self._pack, self._library, choices)
        return ToolResult(data={"kept": {c.direction: c.id for c in choices}})

    def _allowed(self) -> dict[str, Exemplar]:
        """What this session may open and keep: the same pool the search draws from."""
        return {e.id: e for e in search_pool(self._library, exclude_papers=[self._own])}


def keep(pack: Pack, library: Library, choices: list[Choice]) -> None:
    """Copy the chosen exemplars and their analyses into the pack, replacing an
    earlier choice."""
    folder = pack.exemplars_dir
    for old in folder.glob("exemplar-*.png"):
        old.unlink()
    records, analysis = [], []
    for choice in sorted(choices, key=lambda c: c.direction):
        exemplar = library.get(choice.id)
        image = f"exemplar-{choice.direction}.png"
        write_bytes_atomic(folder / image, library.image_path(exemplar.id).read_bytes())
        records.append({
            "direction": choice.direction, "id": exemplar.id, "paper": exemplar.paper,
            "caption": exemplar.caption, "image": image, "borrow": choice.borrow,
        })  # fmt: skip
        analysis.append(
            f"## Direction {choice.direction}: `{exemplar.id}`\n\n"
            f"![{exemplar.id}]({image})\n\n{choice.analysis.strip()}\n\n"
            "Borrowed:\n\n" + _bullets(choice.borrow)
        )
    write_json_atomic(pack.exemplars_path, records)
    write_text_atomic(
        pack.exemplars_analysis_path, "# Exemplars\n\n" + "\n\n".join(analysis) + "\n"
    )
