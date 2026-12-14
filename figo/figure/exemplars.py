"""Exemplars for one figure: per layout direction, a set of library figures
and the style they share.

A style session runs after the spec is frozen (:class:`figo.figure.style_tools.ExemplarTools`). For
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
text never go in, so the image model takes the look, not the content.

A kept set is recorded by its figures' ids and the SHA-256 of each image,
with the library's analyses; the images stay in the library. Only the
reference the user picks, the one picture the model sees, is copied into
the pack (``exemplars/set-<direction>-<n>.png``), so the pack shows what the
model saw even after the library changes. A library image that changed
between keeping the set and picking from it is an error, not a silent swap.

This replaced one exemplar per direction, chosen in the spec session, on
2026-11-23: on three passed packs the user picked a set-induced blueprint in
5 of 6 blind choices, the one sending two representatives the agent picked.
On 2026-11-24 the two became one
figure of the user's choice, or none.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from figo.ask import Brief, DefaultAsker, Question
from figo.figure.style import has_palette, preferences_text
from figo.library.store import Library
from figo.utils.hub import file_sha256
from figo.utils.images import scale_png
from figo.utils.io import (
    read_json,
    write_bytes_atomic,
    write_json_atomic,
    write_text_atomic,
)

if TYPE_CHECKING:
    from figo.ask import Asker
    from figo.figure.pack import Pack

#: Figures in one direction's set: fewer show no shared style, more make a
#: contact sheet too small to read. The skill asks for five; a thin library
#: may supply four, and eight is the ceiling.
SET_TARGET = 5
SET_SIZE = (4, 8)
SET_PROMPT = (
    "SHARED STYLE\nThe look below is shared by {count} method figures of this "
    "layout from top-venue papers{attached}. Draw this figure in that look."
)
ATTACHED = "; one of them is attached"
#: What the user answers to take no reference picture.
NO_REFERENCE = "None: no reference image"

#: The system prompt already says what to draw; this guards the set's content.
SET_GUARD = (
    "Take only the look from these figures: never their modules, labels, or text."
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
        min_length=3,
        description="What the color marks, e.g. 'stage fills', 'loss accents'; "
        "never the color's own name, which the hex already gives.",
    )
    evidence: list[str] = Field(
        min_length=1,
        description="Ids of the set's figures that use it (a close hue counts): at "
        "least half the set.",
    )


class StyleContract(BaseModel):
    """The style a set of figures shares, as the ``induce-style`` skill reads it.

    What each part is drawn as belongs to the image prompt, which names this
    figure's parts; the contract says only how the drawing looks. A record
    written before 2026-11-29 still holds ``vocabulary``, which is ignored.
    """

    palette: list[Swatch] = Field(min_length=3, max_length=8)
    richness: list[Trait] = Field(
        min_length=1,
        description="What drawing sits inside or beside a component, how full the "
        "shapes are, and how large data pictures are next to modules; never a "
        "count of modules or panels.",
    )
    finish: list[Trait] = Field(
        min_length=1,
        description="Frame styles (solid, dashed) and how regions are set apart.",
    )
    lines_and_text: list[Trait] = Field(
        min_length=1,
        description="Outline and arrow weights, solid and dashed uses; how long "
        "labels are.",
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
    user took none) sends no picture. When the user's preferences fix the
    palette, the contract's palette stays in the pack: the image model takes
    the hues from the preferences and decides which part gets which."""
    if not pack.exemplars_path.is_file():
        return ExemplarInputs({})
    folder = pack.exemplars_dir
    with_palette = not has_palette(preferences_text())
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
                with_palette=with_palette,
            ),
        )
        for record in read_json(pack.exemplars_path)
        if "contract" in record
    })  # fmt: skip


def _contract_lines(
    contract: StyleContract,
    count: int,
    *,
    attached: bool = False,
    with_palette: bool = True,
) -> tuple[str, ...]:
    """The contract as the image request reads it; the evidence stays in the pack."""
    sections = [
        ("Palette", [f"{s.hex}: {s.role}" for s in contract.palette])
        if with_palette
        else None,
        ("Richness", [t.what for t in contract.richness]),
        ("Finish", [t.what for t in contract.finish]),
        ("Lines and text", [t.what for t in contract.lines_and_text]),
    ]
    return (
        SET_PROMPT.format(count=count, attached=ATTACHED if attached else ""),
        *(f"{s[0]}:\n{_bullets(s[1])}" for s in sections if s is not None),
        SET_GUARD,
    )


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def styles_missing(pack: Pack, directions: int) -> list[int]:
    """The directions, from 1, that have no set yet."""
    path = pack.exemplars_path
    records = read_json(path) if path.is_file() else []
    kept = {r["direction"] for r in records if "contract" in r}
    return sorted(set(range(1, directions + 1)) - kept)


def keep(pack: Pack, library: Library, sets: list[Induction]) -> None:
    """Record each direction's set (its ids and their images' hashes), the
    library analyses, and its contract in the pack, replacing an earlier
    choice. The images stay in the library: only the reference the user picks
    is copied in (:func:`choose_references`)."""
    folder = _clear(pack)
    records, analysis = [], []
    for item in sorted(sets, key=lambda s: s.direction):
        members = [library.get(i) for i in item.ids]
        records.append({
            "direction": item.direction, "ids": item.ids,
            "sha256": [file_sha256(library.image_path(i)) for i in item.ids],
            "structure": members[0].structure,
            "papers": [e.paper for e in members],
            "contract": item.contract.model_dump(),
        })  # fmt: skip
        # Links into the library, relative to exemplars/, for a person reading.
        links = {
            i: library.image_path(i)
            .resolve()
            .relative_to(folder.resolve(), walk_up=True)
            .as_posix()
            for i in item.ids
        }
        analysis.append(
            f"## Direction {item.direction}: {len(item.ids)} figures, "
            f"`{members[0].structure}`\n\n"
            + "\n".join(f"![{i}]({links[i]})" for i in item.ids)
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
    """The pack's exemplar folder without the reference of an earlier choice."""
    folder = pack.exemplars_dir
    for old in folder.glob("set-*.png"):
        old.unlink()
    return folder


def choose_references(
    pack: Pack,
    library: Library,
    asker: Asker | None,
    events: Callable[[str, Any], None] | None = None,
) -> None:
    """Let the user pick, per direction, the one figure of its set that goes to
    the image model as the reference picture, or none.

    The figures are shown from the library; the pick is copied into the pack
    as ``exemplars/set-<direction>-<n>.png`` and stored as ``reference`` in
    ``exemplars.json`` (that file name, or ``null`` for none), so a resumed
    run does not ask again; keeping a new set (:func:`keep`) drops it. The
    recommended figure is the one most traits of the contract cite. Without
    an asker the recommended one is taken.

    Raises:
        ValueError: If a figure of the set is gone from the library or its
            image changed since the set was kept.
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
        sources = _set_images(library, record)
        images = [str(path.resolve()) for path in sources]
        question = Question(
            id=f"q-reference-{record['direction']}",
            question=f"Direction {record['direction']} ({record['structure']}): which "
            "figure should the image model see as the style reference?",
            why="The shared style is written in the prompt either way; the picture "
            "shows it, and the model copies a lone picture's quirks too.",
            options=[
                f"{exemplar_id} (cited by {support[number - 1]} traits) {image}"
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
        record["reference"] = None
        if picked < len(sources):
            name = f"set-{record['direction']}-{picked + 1}.png"
            write_bytes_atomic(pack.exemplars_dir / name, sources[picked].read_bytes())
            record["reference"] = name
        changed = True
        if events is not None:
            events(
                "reference",
                {"direction": record["direction"], "image": record["reference"]},
            )
    if changed:
        write_json_atomic(pack.exemplars_path, records)


def _set_images(library: Library, record: dict[str, Any]) -> list[Path]:
    """The set's images in the library, each checked against the hash the set
    was kept with: the user must pick from the figures the contract describes."""
    paths = []
    for exemplar_id, digest in zip(record["ids"], record["sha256"], strict=True):
        try:
            path = library.image_path(exemplar_id)
        except KeyError:
            raise ValueError(
                f"{exemplar_id} of direction {record['direction']}'s set is no longer "
                "in the library; run the style session again"
            ) from None
        if not path.is_file() or file_sha256(path) != digest:
            raise ValueError(
                f"{exemplar_id}'s image changed in the library since direction "
                f"{record['direction']}'s set was kept; run the style session again"
            )
        paths.append(path)
    return paths


def _support(record: dict[str, Any]) -> list[int]:
    """How many traits of the direction's contract cite each figure of its set."""
    contract = StyleContract(**record["contract"])
    cited = [
        t.evidence
        for t in (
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
