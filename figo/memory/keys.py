"""Which family and which task a pack belongs to: the keys its memories use.

A run reads the family memory of its layout and the task memory of its
paper, found by key rather than searched for (RPent's evaluation names the
task family and task files the same way).
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from figo.library.store import Library
from figo.pack import Pack


def layout_of(pack: Pack, library: Library | None = None) -> str | None:
    """The layout structure of the pack's blueprint (``stacked_rows``...):
    the structure of the exemplar its direction was drawn after; ``None``
    before a blueprint is chosen or when that exemplar is unknown."""
    blueprint = pack.meta.get("blueprint") or {}
    chosen = next(
        (
            c
            for c in blueprint.get("candidates", [])
            if c["name"] == blueprint.get("chosen")
        ),
        None,
    )
    record = pack.root / "exemplars" / "exemplars.json"
    if chosen is None or chosen.get("direction") is None or not record.is_file():
        return None
    # Candidates count directions from 0, the exemplar record from 1.
    direction = chosen["direction"] + 1
    kept = json.loads(record.read_text(encoding="utf-8"))
    exemplar = next((e["id"] for e in kept if e.get("direction") == direction), None)
    if exemplar is None:
        return None
    try:
        return (library or Library.default()).get(exemplar).structure or None
    except KeyError:
        return None


def paper_of(pack: Pack) -> str:
    """The pack's paper: its input's file name and the first 8 hex digits of
    its content hash (``2302.03004-2c1c0cc2``), so two runs of the same input
    share a key and two inputs with one name do not."""
    inputs = pack.meta.get("inputs") or {}
    stem = Path(inputs.get("source") or pack.root.name).stem
    digest = inputs.get("sha256") or hashlib.sha256(stem.encode("utf-8")).hexdigest()
    return f"{re.sub(r'[^A-Za-z0-9.]+', '-', stem)}-{digest[:8]}"
