"""Exemplars for one figure: chosen in the spec session, sent with the image requests.

The spec agent searches the library (:mod:`paperharness.library`) with the
figure's summary, looks at the shortlist, and keeps up to
:data:`MAX_EXEMPLARS` with a note on what each lends (``notes/exemplars.json``).
Every candidate request then carries their pictures with their captions and
method excerpts: the image model sees how related papers drew similar
methods, and is told to borrow composition and visual vocabulary only,
never content or labels. The user sees the choice in the summary they
confirm.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from paperharness.library.search import contact_sheet, search
from paperharness.library.store import Library
from paperharness.library.taxonomy import STRUCTURES, TOPICS
from paperharness.tools.base import ToolResult, tool, tool_error
from paperharness.utils.io import read_json, write_json_atomic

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


def exemplar_inputs(pack: Pack, library: Library) -> ExemplarInputs:
    """The chosen exemplars' pictures and descriptions; none when nothing was chosen."""
    if not pack.exemplars_path.is_file():
        return ExemplarInputs()
    images, lines, ids = [], [EXEMPLAR_PROMPT], []
    for number, choice in enumerate(read_json(pack.exemplars_path), 1):
        try:
            exemplar = library.get(choice["id"])
        except KeyError:
            continue  # removed from the library since it was chosen
        images.append(
            (f"exemplar-{number}.png", library.image_path(exemplar.id).read_bytes())
        )
        lines.append(
            f"Related figure {number} (lends: {choice['borrow']}). Caption: "
            f"{exemplar.caption}\nMethod excerpt: {exemplar.text[:EXCERPT_CHARS]}"
        )
        ids.append(exemplar.id)
    if not images:
        return ExemplarInputs()
    return ExemplarInputs(tuple(images), tuple(lines), tuple(ids))


class ExemplarTools:
    """``find_exemplars`` and ``use_exemplars``, for the spec session of a pack."""

    def __init__(self, pack: Pack, library: Library, *, own_paper: str) -> None:
        self._pack = pack
        self._library = library
        #: The paper being drawn: its own figure must never come back.
        self._own = own_paper

    @tool(readonly=True)
    def find_exemplars(
        self, query: str, topic: str | None = None, structure: str | None = None
    ) -> ToolResult:
        """Search the library of other papers' method figures; returns a numbered contact sheet and the list. Search with the figure's summary, once per layout direction with its structure.

        Args:
            query: What the figure shows: the method, its parts, its data.
            topic: A topic id to prefer: {{exemplar_topics}}.
            structure: A structure id to rank first: {{exemplar_structures}}.
        """
        if topic is not None and topic not in TOPICS:
            return tool_error("unknown_topic", f"topic is one of {list(TOPICS)}")
        if structure is not None and structure not in STRUCTURES:
            return tool_error(
                "unknown_structure", f"structure is one of {list(STRUCTURES)}"
            )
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
        unknown = [
            c.id for c in choices if c.id not in {e.id for e in self._library.all()}
        ]
        if unknown:
            return tool_error("unknown_exemplar", f"not in the library: {unknown}")
        write_json_atomic(self._pack.exemplars_path, [c.model_dump() for c in choices])
        return ToolResult(data={"kept": [c.id for c in choices]})


def placeholders() -> dict[str, str]:
    """The id lists the tool descriptions name."""
    return {
        "exemplar_topics": ", ".join(TOPICS),
        "exemplar_structures": ", ".join(STRUCTURES),
    }
