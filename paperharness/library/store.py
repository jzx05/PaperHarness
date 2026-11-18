"""Where exemplars live: ``<home>/library/``, one PNG and one record each.

    library/
      index.json                 every record, the search reads only this
      <source>/<id>.png          the figure

A record holds what retrieval and the image model need: the caption, a
method excerpt, the paper, the labels. Ids are ``<source>/<name>``, unique
across sources; adding an id again replaces it.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from paperharness.utils.config import home_dir
from paperharness.utils.io import read_json, write_bytes_atomic, write_json_atomic

INDEX = "index.json"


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
        return cls(home_dir() / "library")

    def __len__(self) -> int:
        return len(self._items)

    def all(self) -> list[Exemplar]:
        return list(self._items.values())

    def get(self, exemplar_id: str) -> Exemplar:
        """Raises: KeyError if there is no such exemplar."""
        return self._items[exemplar_id]

    def image_path(self, exemplar_id: str) -> Path:
        return self.root / f"{exemplar_id}.png"

    def add(self, exemplar: Exemplar, png: bytes) -> None:
        """Store the figure and its record; call :meth:`save` after a batch."""
        write_bytes_atomic(self.image_path(exemplar.id), png)
        self._items[exemplar.id] = exemplar

    def update(self, exemplar: Exemplar) -> None:
        self._items[exemplar.id] = exemplar

    def save(self) -> None:
        write_json_atomic(
            self.root / INDEX, [item.to_dict() for item in self._items.values()]
        )
