"""Where exemplars live: ``<home>/library/``, one PNG and one record each.

    library/
      index.json                 every record, the search reads only this
      <source>/<id>.png          the figure

A record holds what retrieval and the image model need: the caption, a
method excerpt, the paper, the labels. Ids are ``<source>/<name>``, unique
across sources; adding an id again replaces it.

Every figure is reviewed by a person before it is used: only those marked
``keep`` (:meth:`Library.usable`) are searched and sent to the image model.
An imported figure waits unreviewed; a blurry or badly cropped one is marked
``drop`` and stays out. The review page sorts by measured quality
(:mod:`paperharness.library.quality`) so the doubtful ones come first.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal, get_args

from paperharness.utils.config import home_dir
from paperharness.utils.io import read_json, write_bytes_atomic, write_json_atomic

INDEX = "index.json"


def library_dir() -> Path:
    """Where the user's library lives: ``<home>/library``."""
    return home_dir() / "library"


#: A person's verdict on a figure; "" until reviewed.
Review = Literal["", "keep", "drop"]


@dataclass
class Exemplar:
    """One figure of another paper, with what it is about."""

    #: ``<source>/<name>``, e.g. ``paperbanana-ref/ref_1``.
    id: str
    #: The paper's title (or file name), used to keep a paper out of its own run.
    paper: str
    caption: str
    #: The method section the figure illustrates, trimmed.
    text: str = ""
    #: :data:`~paperharness.library.taxonomy.TOPICS` ids, primary first.
    topics: list[str] = field(default_factory=list)
    #: A :data:`~paperharness.library.taxonomy.STRUCTURES` id, or "" until labeled.
    structure: str = ""
    #: Where it came from, as the source gave it (venue, original category, URL).
    origin: dict[str, Any] = field(default_factory=dict)
    review: Review = ""
    #: Measured from the picture (:func:`paperharness.library.quality.measure`).
    quality: dict[str, float] = field(default_factory=dict)

    @property
    def source(self) -> str:
        return self.id.split("/", 1)[0]

    @property
    def topic(self) -> str:
        return self.topics[0] if self.topics else ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class Library:
    """The exemplars under ``root``, indexed in one JSON file."""

    def __init__(self, root: Path) -> None:
        self.root = root
        index = root / INDEX
        records = read_json(index) if index.is_file() else []
        self._items = {item["id"]: Exemplar(**item) for item in records}

    @classmethod
    def default(cls) -> Library:
        return cls(library_dir())

    def __len__(self) -> int:
        return len(self._items)

    def all(self) -> list[Exemplar]:
        return list(self._items.values())

    def usable(self) -> list[Exemplar]:
        """The figures a person kept: the only ones runs search and send."""
        return [e for e in self._items.values() if e.review == "keep"]

    def review(self, verdicts: Mapping[str, str]) -> dict[str, int]:
        """Record a person's verdicts and save; returns how many of each were
        applied. Unknown ids and verdicts are skipped, so a stale or edited
        verdict file cannot add anything."""
        applied = {"keep": 0, "drop": 0, "": 0, "skipped": 0}
        for exemplar_id, verdict in verdicts.items():
            exemplar = self._items.get(exemplar_id)
            if exemplar is None or verdict not in get_args(Review):
                applied["skipped"] += 1
                continue
            exemplar.review = verdict  # type: ignore[assignment]
            applied[verdict] += 1
        self.save()
        return applied

    def review_counts(self) -> dict[str, int]:
        """Figures per verdict, "" for those not reviewed yet."""
        counts = dict.fromkeys(get_args(Review), 0)
        for exemplar in self._items.values():
            counts[exemplar.review] += 1
        return counts

    def get(self, exemplar_id: str) -> Exemplar:
        """Raises: KeyError if there is no such exemplar."""
        return self._items[exemplar_id]

    def image_path(self, exemplar_id: str) -> Path:
        return self.root / f"{exemplar_id}.png"

    def add(self, exemplar: Exemplar, png: bytes) -> None:
        """Store the figure, measure it, and keep its record; call :meth:`save`
        after a batch. Importing a figure again keeps its review and its
        structure label: work a person or the labeler did."""
        from paperharness.library.quality import measure

        path = self.image_path(exemplar.id)
        write_bytes_atomic(path, png)
        exemplar.quality = measure(path)
        if previous := self._items.get(exemplar.id):
            exemplar.review = previous.review
            exemplar.structure = exemplar.structure or previous.structure
        self._items[exemplar.id] = exemplar

    def update(self, exemplar: Exemplar) -> None:
        self._items[exemplar.id] = exemplar

    def save(self) -> None:
        write_json_atomic(
            self.root / INDEX, [item.to_dict() for item in self._items.values()]
        )
