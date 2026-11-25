"""A study's edit packs and their reconstructions."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path


def svg_pack_of(edit_pack: Path) -> Path | None:
    """The figure pack of an edit pack's latest reconstruction, if any."""
    versions = sorted((edit_pack / "svg").glob("v*"), key=lambda p: int(p.name[1:]))
    return versions[-1] if versions else None


def is_reconstruction(item_ids: Sequence[str]) -> bool:
    """Whether a batch's items are reconstructions (``<bench>/<id>``), not
    PaperBanana ideas; one batch is all one or all the other.

    Raises:
        ValueError: If it mixes the two.
    """
    kinds = {"/" in i for i in item_ids}
    if len(kinds) > 1:
        raise ValueError("a batch is all reconstructions (<bench>/<id>) or all ideas")
    return kinds == {True}
