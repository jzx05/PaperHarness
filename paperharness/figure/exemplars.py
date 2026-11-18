"""Exemplars for one figure: chosen in the spec session, sent with the image requests.

The spec agent searches the library (:mod:`paperharness.library`) with the
figure's summary, looks at the shortlist, and keeps up to
:data:`MAX_EXEMPLARS` with a note on what each lends.
Every candidate request then carries their pictures with their captions and
method excerpts: the image model sees how related papers drew similar
methods, and is told to borrow composition and visual vocabulary only,
never content or labels. The user sees the choice in the summary they
confirm.

The choice is copied into the pack (``exemplars/``) when it is made: the
pictures and text the requests carry are read from there, so the pack shows
exactly what the model saw even after the library changes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from paperharness.library.search import contact_sheet, search
from paperharness.library.store import Library
from paperharness.library.taxonomy import Structure, Topic
from paperharness.tools.base import ToolResult, tool, tool_error
from paperharness.utils.io import read_json, write_bytes_atomic, write_json_atomic

if TYPE_CHECKING:
    from paperharness.pack import Pack

#: Exemplars sent with one request: beside up to three style references, more
#: would crowd the model's attention.
MAX_EXEMPLARS = 3
#: Characters of an exemplar's method text that go into the request.
EXCERPT_CHARS = 600
EXEMPLAR_PROMPT = (
    "The attached figures after any style references come from related papers, "
    "each described below. Learn from how they compose a method figure (layout, "
    "panels, what is drawn instead of written, visual vocabulary); never copy their "
    "content, module names, labels, or text."
)


class Choice(BaseModel):
    id: str = Field(description="An exemplar id from find_exemplars.")
    borrow: str = Field(
        min_length=3, description="What this figure lends, in a few words."
    )


@dataclass(frozen=True)
class ExemplarInputs:
    """What the image requests carry from the chosen exemplars."""

    #: ``(file name, PNG bytes)`` per exemplar.
    images: tuple[tuple[str, bytes], ...] = ()
    lines: tuple[str, ...] = ()
    ids: tuple[str, ...] = ()


def exemplar_inputs(pack: Pack) -> ExemplarInputs:
    """The chosen exemplars' pictures and descriptions, from the pack's copy;
    none when nothing was chosen."""
    if not pack.exemplars_path.is_file():
        return ExemplarInputs()
    chosen = read_json(pack.exemplars_path)
    if not chosen:
        return ExemplarInputs()
    images = tuple(
        (c["image"], (pack.exemplars_dir / c["image"]).read_bytes()) for c in chosen
    )
    lines = (EXEMPLAR_PROMPT,) + tuple(
        f"Related figure {c['number']} (lends: {c['borrow']}). Caption: "
        f"{c['caption']}\nMethod excerpt: {c['excerpt']}"
        for c in chosen
    )
    return ExemplarInputs(images, lines, tuple(c["id"] for c in chosen))


class ExemplarTools:
    """``find_exemplars`` and ``use_exemplars``, for the spec session of a pack."""

    def __init__(self, pack: Pack, library: Library, *, own_paper: str) -> None:
        self._pack = pack
        self._library = library
        #: The paper being drawn: its own figure must never come back.
        self._own = own_paper

    @tool(readonly=True)
    def find_exemplars(
        self, query: str, topic: Topic | None = None, structure: Structure | None = None
    ) -> ToolResult:
        """Search the library of other papers' method figures; returns a numbered contact sheet and the list. Search with the figure's summary, once per layout direction with its structure.

        Args:
            query: What the figure shows: the method, its parts, its data.
            topic: The topic to prefer.
            structure: The composition to rank first: the layout of the direction you search for.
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
                "topics": e.topics,
                "structure": e.structure,
            }
            for number, e in enumerate(found, 1)
        ]
        images = [contact_sheet(self._library, found)] if found else []
        return ToolResult(data={"exemplars": listed}, images=images)

    @tool
    def use_exemplars(self, choices: list[Choice]) -> ToolResult:
        """Keep up to three exemplars for the image requests, each with what it lends (e.g. 'three panels, data drawn as glyphs'). Calling again replaces the choice; an empty list uses none.

        Args:
            choices: The exemplars, best first.
        """
        if len(choices) > MAX_EXEMPLARS:
            return tool_error("too_many", f"at most {MAX_EXEMPLARS} exemplars")
        known = {e.id for e in self._library.usable()}
        if unknown := [c.id for c in choices if c.id not in known]:
            return tool_error("unknown_exemplar", f"not in the library: {unknown}")
        keep(self._pack, self._library, choices)
        return ToolResult(data={"kept": [c.id for c in choices]})


def keep(pack: Pack, library: Library, choices: list[Choice]) -> None:
    """Copy the chosen exemplars into the pack, replacing an earlier choice."""
    folder = pack.exemplars_dir
    for old in folder.glob("exemplar-*.png"):
        old.unlink()
    records = []
    for number, choice in enumerate(choices, 1):
        exemplar = library.get(choice.id)
        image = f"exemplar-{number}.png"
        write_bytes_atomic(folder / image, library.image_path(exemplar.id).read_bytes())
        records.append({
            "number": number, "id": exemplar.id, "borrow": choice.borrow,
            "paper": exemplar.paper, "caption": exemplar.caption,
            "excerpt": exemplar.text[:EXCERPT_CHARS], "image": image,
        })  # fmt: skip
    write_json_atomic(pack.exemplars_path, records)
