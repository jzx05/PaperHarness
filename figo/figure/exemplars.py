"""Exemplars for one figure: per layout direction, a set of library figures
and the style they share.

A style session runs after the spec is frozen (:class:`ExemplarTools`). For
each direction the agent searches the library (:mod:`figo.library`) with
that direction's layout, keeps a set of figures of one structure, compares
them (``compare_exemplars``), and writes the style they share as a
:class:`StyleContract` (``induce_style``, the ``induce-style`` skill). Every
trait of the contract names the figures that show it, and a trait fewer than
half the set show is refused: one figure's quirks are what the image model
would otherwise copy. The contract governs the look and how richly each
component is drawn, never how many components there are or where they go;
that is the spec's.

The user then picks one figure of each set as the reference image, or none
(:func:`choose_references`). Each candidate request carries its own
direction's contract as text and that one picture. The figures' captions and method
text never go in, so the image model takes the look, not the content. The
sets are copied into the pack (``exemplars/``) when they are kept, with the
library's analyses, so the pack shows what the model saw even after the
library changes.

This replaced one exemplar per direction, chosen in the spec session, on
2026-11-23: on three passed packs the user picked a set-induced blueprint in
5 of 6 blind choices, the one sending two representatives the agent picked
(``evaluations/exemplar-ab/results.md``). On 2026-11-24 the two became one
figure of the user's choice, or none.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from figo.figure.intent import Brief, DefaultAsker, Question
from figo.library.search import contact_sheet, search, search_pool
from figo.library.store import Exemplar, Library
from figo.library.taxonomy import Structure, Topic
from figo.tools.base import ToolResult, tool, tool_error
from figo.utils.images import scale_png
from figo.utils.io import (
    read_json,
    write_bytes_atomic,
    write_json_atomic,
    write_text_atomic,
)

if TYPE_CHECKING:
    from figo.figure.intent import Asker
    from figo.pack import Pack

#: Longest side of an exemplar shown to the agent: its palette and drawing
#: stay readable, and the image stays within what a model takes in one block.
VIEW_SIDE = 1600
#: Figures in one direction's set: fewer show no shared style, more make a
#: contact sheet too small to read. The ``induce-style`` skill asks for six.
SET_SIZE = (4, 8)
SET_PROMPT = (
    "The style below is shared by {count} method figures of this layout from "
    "top-venue papers; {attached}Draw this figure in it."
)
ATTACHED = "one of them is attached. "
#: What the user answers to take no reference picture.
NO_REFERENCE = "None: no reference image"

SET_GUARD = (
    "Take only the style: draw exactly the modules, arrows, and labels this "
    "figure's brief names, no more, and never copy a reference's modules, "
    "labels, or text."
)
#: Added when the user's own style comes with the request (``--ref`` or
#: favorites, ``preferences.md``, ``--style``): where it speaks, it wins over
#: what a set of other papers shares (``docs/design.md`` §9).
PRECEDENCE = (
    "Where looks differ, follow this order: the user's reference images, then "
    "the user's preferences and style note, then the shared style above. No "
    "style changes which modules, arrows, and labels the figure has, or the "
    "rules you were given."
)
#: Longest side of the reference sent to the image model: a figure's text
#: and thin lines survive it, and a 9000 px original is not sent whole.
REFERENCE_SIDE = 1600


class Trait(BaseModel):
    what: str = Field(
        min_length=10, description="The trait, concretely enough to redraw."
    )
    evidence: list[str] = Field(
        min_length=1,
        description="Ids of the set's figures that show it: at least half the set.",
    )


class Swatch(BaseModel):
    hex: str = Field(pattern=r"^#[0-9a-fA-F]{6}$", description="e.g. #dbe8f7")
    role: str = Field(
        min_length=3, description="What the color marks, e.g. 'stage fills'."
    )
    evidence: list[str] = Field(
        min_length=1,
        description="Ids of the set's figures that use it (a close hue counts): at "
        "least half the set.",
    )


class StyleContract(BaseModel):
    """The style a set of figures shares, as the ``induce-style`` skill reads it."""

    palette: list[Swatch] = Field(min_length=3, max_length=8)
    vocabulary: list[Trait] = Field(
        min_length=3,
        description="What each kind of thing is drawn as: inputs and outputs, "
        "modules, data, operations and losses.",
    )
    richness: list[Trait] = Field(
        min_length=1,
        description="What drawing sits inside or beside a component and how full the "
        "shapes are; never a count of modules or panels.",
    )
    finish: list[Trait] = Field(
        min_length=1, description="Depth: zones, frames, gradients, shadows, corners."
    )
    lines_and_text: list[Trait] = Field(
        min_length=1,
        description="Outline and arrow weights and styles; label length and size "
        "relative to the drawing.",
    )


class Induction(BaseModel):
    direction: int = Field(
        ge=1, description="The number of the image prompt this set serves, from 1."
    )
    ids: list[str] = Field(
        min_length=SET_SIZE[0],
        max_length=SET_SIZE[1],
        description="The set: exemplar ids of one structure, from find_exemplars.",
    )
    contract: StyleContract


@dataclass(frozen=True)
class ExemplarInput:
    """What one direction's request carries from its set; empty without one."""

    #: The set's exemplar ids, joined by commas.
    id: str | None = None
    #: The reference the user picked, as ``(file name, PNG bytes)``; none
    #: when they took no reference.
    images: tuple[tuple[str, bytes], ...] = ()
    lines: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExemplarInputs:
    """Every direction's set, from the pack's copy."""

    #: Keyed by direction as the agent numbers them, from 1.
    by_direction: dict[int, ExemplarInput]

    def for_prompt(self, index: int) -> ExemplarInput:
        """The set of the image prompt at ``index`` (from 0), or an empty one."""
        return self.by_direction.get(index + 1, ExemplarInput())


def exemplar_inputs(pack: Pack) -> ExemplarInputs:
    """Each direction's input, from ``exemplars.json``. A record of the single
    exemplar a pack made before 2026-11-23 is not read: such a pack's
    candidates are drawn already. A direction whose ``reference`` is missing
    (not asked yet, or a pack that kept two representatives) or ``null`` (the
    user took none) sends no picture."""
    if not pack.exemplars_path.is_file():
        return ExemplarInputs({})
    folder = pack.exemplars_dir
    return ExemplarInputs({
        record["direction"]: ExemplarInput(
            id=",".join(record["ids"]),
            images=tuple(
                (name, scale_png((folder / name).read_bytes(), max_side=REFERENCE_SIDE))
                for name in [record.get("reference")]
                if name
            ),
            lines=_contract_lines(
                StyleContract(**record["contract"]),
                len(record["ids"]),
                attached=bool(record.get("reference")),
            ),
        )
        for record in read_json(pack.exemplars_path)
        if "contract" in record
    })  # fmt: skip


def _contract_lines(
    contract: StyleContract, count: int, *, attached: bool = False
) -> tuple[str, ...]:
    """The contract as the image request reads it; the evidence stays in the pack."""
    sections = [
        ("Palette", [f"{s.hex}: {s.role}" for s in contract.palette]),
        ("Drawing vocabulary", [t.what for t in contract.vocabulary]),
        ("Richness", [t.what for t in contract.richness]),
        ("Finish", [t.what for t in contract.finish]),
        ("Lines and text", [t.what for t in contract.lines_and_text]),
    ]
    return (
        SET_PROMPT.format(count=count, attached=ATTACHED if attached else ""),
        *(f"{title}:\n{_bullets(items)}" for title, items in sections),
        SET_GUARD,
    )


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


class ExemplarTools:
    """The style session's tools: ``find_exemplars``, ``view_exemplar``,
    ``compare_exemplars``, and ``induce_style``."""

    def __init__(
        self,
        pack: Pack,
        library: Library,
        *,
        own_paper: str,
        directions: int,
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

    @tool(readonly=True)
    def compare_exemplars(self, ids: list[str]) -> ToolResult:
        """Show several exemplars side by side with their analyses, to see what they share.

        Args:
            ids: Exemplar ids from find_exemplars.
        """
        allowed = self._allowed()
        if unknown := [i for i in ids if i not in allowed]:
            return tool_error("unknown_exemplar", f"not in the library: {unknown}")
        chosen = [allowed[i] for i in ids]
        return ToolResult(
            data={
                "exemplars": [
                    {
                        "number": number,
                        "id": e.id,
                        "structure": e.structure,
                        "analysis": e.analysis,
                    }
                    for number, e in enumerate(chosen, 1)
                ]
            },  # fmt: skip
            images=[contact_sheet(self._library, chosen, columns=3)] if chosen else [],
        )

    @tool
    def induce_style(self, sets: list[Induction]) -> ToolResult:
        """Keep each direction's set of exemplars and the style they share. Every trait names the figures that show it; one fewer than half the set shows is refused. Calling again replaces the whole choice. Each set holds `direction`, `ids`, `contract` (palette, vocabulary, richness, finish, lines_and_text). The user picks the reference picture afterwards.

        Args:
            sets: One per direction.
        """
        if problem := self._direction_problem([s.direction for s in sets]):
            return tool_error("no_such_direction", problem)
        allowed = self._allowed()
        problems = []
        for item in sets:
            problems += [
                f"direction {item.direction}: {p}" for p in _set_problems(item, allowed)
            ]
        if problems:
            return tool_error("not_shared", "\n".join(problems))
        keep(self._pack, self._library, sets)
        return ToolResult(data={"kept": {s.direction: s.ids for s in sets}})

    def problems(self) -> list[str]:
        """What keeps the style session from finishing: a direction without its set."""
        missing = styles_missing(self._pack, self._directions)
        return (
            [
                f"direction(s) {', '.join(map(str, missing))} have no style: keep a set "
                "for each with induce_style"
            ]
            if missing
            else []
        )

    def _direction_problem(self, directions: list[int]) -> str | None:
        if len(set(directions)) < len(directions):
            return "one per direction"
        if beyond := [d for d in directions if d > self._directions]:
            return f"directions run from 1 to {self._directions}, not {beyond}"
        return None

    def _allowed(self) -> dict[str, Exemplar]:
        """What this session may open and keep: the same pool the search draws from."""
        return {e.id: e for e in search_pool(self._library, exclude_papers=[self._own])}


def styles_missing(pack: Pack, directions: int) -> list[int]:
    """The directions, from 1, that have no set yet."""
    path = pack.exemplars_path
    records = read_json(path) if path.is_file() else []
    kept = {r["direction"] for r in records if "contract" in r}
    return sorted(set(range(1, directions + 1)) - kept)


def _set_problems(item: Induction, allowed: Mapping[str, Exemplar]) -> list[str]:
    """Why a set is refused: unknown or repeated figures, mixed structures, or
    a trait fewer than half of it show."""
    if unknown := [i for i in item.ids if i not in allowed]:
        return [f"not in the library: {unknown}"]
    if len(set(item.ids)) < len(item.ids):
        return ["a figure appears twice in the set"]
    problems = []
    structures = sorted({allowed[i].structure for i in item.ids})
    if len(structures) > 1:
        problems.append(f"the set mixes structures {structures}; keep one")
    members = set(item.ids)
    # A trait is shared when at least half the set shows it: 3 of 6, 2 of 4.
    needed = math.ceil(len(item.ids) / 2)
    contract = item.contract
    traits = [(f"palette {s.hex}", s.evidence) for s in contract.palette] + [
        (f"{name} {t.what[:40]!r}", t.evidence)
        for name, group in (
            ("vocabulary", contract.vocabulary),
            ("richness", contract.richness),
            ("finish", contract.finish),
            ("lines_and_text", contract.lines_and_text),
        )
        for t in group
    ]
    for name, evidence in traits:
        if outside := sorted(set(evidence) - members):
            problems.append(f"{name}: evidence {outside} is not in the set")
        shown = len(set(evidence) & members)
        if shown < needed:
            problems.append(
                f"{name}: shown by {shown} of {len(item.ids)} figures; a shared trait "
                f"needs {needed}. Drop it or name the figures that show it."
            )
    return problems


def keep(pack: Pack, library: Library, sets: list[Induction]) -> None:
    """Copy each direction's set, its library analyses, and its contract into
    the pack, replacing an earlier choice."""
    folder = _clear(pack)
    records, analysis = [], []
    for item in sorted(sets, key=lambda s: s.direction):
        names = {}
        for number, exemplar_id in enumerate(item.ids, 1):
            names[exemplar_id] = f"set-{item.direction}-{number}.png"
            write_bytes_atomic(
                folder / names[exemplar_id],
                library.image_path(exemplar_id).read_bytes(),
            )
        members = [library.get(i) for i in item.ids]
        records.append({
            "direction": item.direction, "ids": item.ids,
            "structure": members[0].structure,
            "papers": [e.paper for e in members],
            "images": [names[i] for i in item.ids],
            "contract": item.contract.model_dump(),
        })  # fmt: skip
        analysis.append(
            f"## Direction {item.direction}: {len(item.ids)} figures, "
            f"`{members[0].structure}`\n\n"
            + "\n".join(f"![{i}]({names[i]})" for i in item.ids)
            + "\n\n"
            + "\n".join(_contract_lines(item.contract, len(item.ids))[1:-1])
            + "\n\n"
            + "\n\n".join(f"### `{e.id}`\n\n{e.analysis.strip()}" for e in members)
        )
    write_json_atomic(pack.exemplars_path, records)
    write_text_atomic(
        pack.exemplars_analysis_path,
        "# Style contracts\n\n" + "\n\n".join(analysis) + "\n",
    )


def _clear(pack: Pack) -> Path:
    """The pack's exemplar folder without the images of an earlier choice."""
    folder = pack.exemplars_dir
    for old in folder.glob("set-*.png"):
        old.unlink()
    return folder


def choose_references(
    pack: Pack,
    asker: Asker | None,
    events: Callable[[str, Any], None] | None = None,
) -> None:
    """Let the user pick, per direction, the one figure of its set that goes to
    the image model as the reference picture, or none.

    The answer is stored as ``reference`` in ``exemplars.json`` (a file name,
    or ``null`` for none), so a resumed run does not ask again; keeping a new
    set (:func:`keep`) drops it. The recommended figure is the one most traits
    of the contract cite. Without an asker the recommended one is taken.
    """
    if not pack.exemplars_path.is_file():
        return
    records = read_json(pack.exemplars_path)
    changed = False
    for record in records:
        if "contract" not in record or "reference" in record:
            continue
        support = _support(record)
        best = max(range(len(record["ids"])), key=lambda n: (support[n], -n))
        # Each option names its picture's absolute path, so the user can open
        # the figure from the terminal before picking it.
        images = [str(pack.exemplars_dir.resolve() / n) for n in record["images"]]
        question = Question(
            id=f"q-reference-{record['direction']}",
            question=f"Direction {record['direction']} ({record['structure']}): which "
            "figure should the image model see as the style reference?",
            why="The shared style is written in the prompt either way; the picture "
            "shows it, and the model copies a lone picture's quirks too.",
            options=[
                f"{number}: {exemplar_id} (cited by {support[number - 1]} traits) "
                f"{image}"
                for number, (exemplar_id, image) in enumerate(
                    zip(record["ids"], images, strict=True), 1
                )
            ]
            + [NO_REFERENCE],
            recommended=best,
            images=images,
        )
        answer = (asker or DefaultAsker()).ask(question, accepted=Brief())
        picked = answer.option if answer.option is not None else best
        record["reference"] = (
            record["images"][picked] if picked < len(record["images"]) else None
        )
        changed = True
        if events is not None:
            events(
                "reference",
                {"direction": record["direction"], "image": record["reference"]},
            )
    if changed:
        write_json_atomic(pack.exemplars_path, records)


def _support(record: dict[str, Any]) -> list[int]:
    """How many traits of the direction's contract cite each figure of its set."""
    contract = StyleContract(**record["contract"])
    cited = [
        t.evidence
        for t in (
            *contract.vocabulary,
            *contract.richness,
            *contract.finish,
            *contract.lines_and_text,
        )
    ]
    cited += [s.evidence for s in contract.palette]
    return [
        sum(exemplar_id in evidence for evidence in cited)
        for exemplar_id in record["ids"]
    ]
