"""A poster run directory: its layout, and every read and write of its state.

::

    template.html      frozen; each card's body is a {{CARD:<id>}} slot
    assets/fonts/      the fonts the template names
    poster_spec.json   frozen: what each card must say (figo.poster.spec)
    paper.md           frozen: the paper's text, what every card's statement comes from
    figures/           the paper's figures the cards may show
    cards/<id>.html    the agent's fragments, the only files it writes
    levers.json        {card: {lever: value}, "poster": {...}}, set through set_lever
    poster.html        the page as last composed (for the browser, not the agent)
    history.json       each round's per-card distance to FULL and state digest
    revisions/NNN/     each round's fragments, levers, picture, measurements
    faithfulness.json  the faithfulness reviews (figo.poster.faithful)
    sessions/<stamp>/  one fill session: prompts, transcript, result
    poster.pdf         the page as printed
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from figo.poster import limits
from figo.poster.compile import POSTER, Levers, card_ids
from figo.poster.spec import PosterSpec, load_spec
from figo.utils.io import fresh_dir, write_bytes_atomic, write_json_atomic


@dataclass(frozen=True)
class PosterPack:
    root: Path

    @classmethod
    def open(cls, root: Path) -> PosterPack:
        """Raises:
        ValueError: If ``root`` lacks the template or the cards folder."""
        root = root.resolve()
        if not (root / "template.html").is_file() or not (root / "cards").is_dir():
            raise ValueError(f"not a poster run (no template.html and cards/): {root}")
        return cls(root)

    # -- layout ---------------------------------------------------------

    @property
    def cards_dir(self) -> Path:
        return self.root / "cards"

    @property
    def pdf(self) -> Path:
        """The page as printed."""
        return self.root / "poster.pdf"

    def save_pdf(self, data: bytes) -> Path:
        """Write the printed page; returns its path."""
        return write_bytes_atomic(self.pdf, data)

    def new_session_dir(self) -> Path:
        """A fresh ``sessions/<stamp>/`` for one fill session."""
        folder = fresh_dir(self.root / "sessions", time.strftime("%Y%m%d-%H%M%S"))
        folder.mkdir(parents=True)
        return folder

    @property
    def faithfulness_path(self) -> Path:
        return self.root / "faithfulness.json"

    def faithfulness(self) -> list[dict[str, Any]]:
        """The faithfulness reviews so far; empty before the first."""
        path = self.faithfulness_path
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []

    def save_faithfulness(self, rounds: list[dict[str, Any]]) -> Path:
        """Keep the faithfulness reviews; returns the file."""
        return write_json_atomic(self.faithfulness_path, rounds)

    @property
    def figures(self) -> Path:
        return self.root / "figures"

    @property
    def page(self) -> Path:
        return self.root / "poster.html"

    def revision(self, index: int) -> Path:
        return self.root / "revisions" / f"{index:03d}"

    # -- frozen inputs --------------------------------------------------

    @property
    def template(self) -> str:
        return (self.root / "template.html").read_text(encoding="utf-8")

    @property
    def cards(self) -> list[str]:
        return card_ids(self.template)

    def spec(self) -> PosterSpec | None:
        path = self.root / "poster_spec.json"
        return load_spec(path) if path.is_file() else None

    # -- the agent's state ----------------------------------------------

    def fragments(self) -> dict[str, str]:
        """Each card's fragment as the files hold it now ("" if not written)."""
        out = {}
        for card in self.cards:
            path = self.cards_dir / f"{card}.html"
            out[card] = path.read_text(encoding="utf-8") if path.is_file() else ""
        return out

    def levers(self) -> Levers:
        path = self.root / "levers.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}

    def set_lever(self, target: str, name: str, value: float) -> None:
        """Set a card's lever, or with ``target`` "poster" a poster-wide one.

        Raises:
            ValueError: If the target, the lever, or the value is out of bounds.
        """
        if target == POSTER:
            bounds = limits.POSTER_LEVERS
        elif target in self.cards:
            bounds = limits.CARD_LEVERS
        else:
            raise ValueError(f"no card '{target}'; cards: {', '.join(self.cards)}, "
                             f"or '{POSTER}'")  # fmt: skip
        if name not in bounds:
            raise ValueError(f"'{target}' has no lever '{name}'; its levers: "
                             f"{', '.join(bounds)}")  # fmt: skip
        low, high = bounds[name]
        if not low <= value <= high:
            raise ValueError(f"{name} must be within {low}–{high}, not {value}")
        self.set_levers({target: {name: value}})

    def set_levers(self, values: Levers) -> None:
        """Merge ``values`` in, unchecked: for the harness's own adjustments."""
        levers = self.levers()
        for card, settings in values.items():
            levers.setdefault(card, {}).update(settings)
        _write_json(self.root / "levers.json", levers)

    def state(self, fragments: dict[str, str] | None = None) -> dict[str, str]:
        """A digest per card of its fragment and levers: did anyone touch it?

        Args:
            fragments: The fragments a round measured; the files now if omitted.
        """
        levers = self.levers()
        out = {}
        for card, text in (fragments or self.fragments()).items():
            # A poster-wide lever touches every card.
            settings = [levers.get(card, {}), levers.get(POSTER, {})]
            key = text + json.dumps(settings, sort_keys=True)
            out[card] = hashlib.sha1(key.encode()).hexdigest()[:10]
        return out

    # -- rounds ---------------------------------------------------------

    def history(self) -> list[dict[str, Any]]:
        path = self.root / "history.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []

    def changed(self) -> bool:
        """Whether a fragment or lever changed since the last round."""
        history = self.history()
        return not history or history[-1]["state"] != self.state()

    def record(self, entry: dict[str, Any]) -> list[dict[str, Any]]:
        """Append one round to the history; the whole history after it."""
        history = [*self.history(), entry]
        _write_json(self.root / "history.json", history)
        return history

    def save_revision(
        self, index: int, fragments: dict[str, str], png: bytes, measured: Any
    ) -> Path:
        """Keep what round ``index`` measured: fragments, levers, picture, numbers."""
        folder = self.revision(index)
        shutil.rmtree(folder, ignore_errors=True)
        (folder / "cards").mkdir(parents=True)
        for card, text in fragments.items():
            (folder / "cards" / f"{card}.html").write_text(text, encoding="utf-8")
        _write_json(folder / "levers.json", self.levers())
        (folder / "poster.png").write_bytes(png)
        _write_json(folder / "measure.json", measured)
        return folder

    def restore(self, index: int) -> None:
        """Make revision ``index``'s fragments and levers current again.

        Raises:
            ValueError: If there is no such revision.
        """
        folder = self.revision(index)
        if not folder.is_dir():
            raise ValueError(f"no revision {index}")
        shutil.rmtree(self.cards_dir, ignore_errors=True)
        shutil.copytree(folder / "cards", self.cards_dir)
        shutil.copy(folder / "levers.json", self.root / "levers.json")


def _write_json(path: Path, data: Any) -> None:
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")
