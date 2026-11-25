"""The draw agent's memory drafts: its inbox in the pack, ``notes/memory/``.

As in RPent, the agent that did the work writes what it learned while it
remembers it, into its own inbox; the harness merges the inbox into the
memory only after the gate passed the figure (``learn.learn``). File names say
what each draft is about:

- ``repair-<check>.md`` (``repair-text-overflow.md``): how it fixed that check;
- ``family.md``: what drawing this layout taught;
- ``task.md``: this paper's figure: decisions, pitfalls, what to keep.

Each holds the three sections agents read: ``## Applies when``,
``## Does not apply``, ``## Recipe``. A draft missing one, or about a check
the gate does not have, is skipped.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from figo.canvas.checks import CHECKS
from figo.memory.store import Kind, parse_sections, unwritten

#: The inbox, relative to the pack.
INBOX = Path("notes") / "memory"


if TYPE_CHECKING:
    from figo.figure.pack import Pack


@dataclass(frozen=True)
class Draft:
    """One well-formed draft, and the record it is for."""

    kind: Kind
    key: str
    #: The three sections agents read.
    sections: dict[str, str]
    #: The file's text, kept as written for a person to weigh.
    text: str


def drafts(pack: Pack, keys: Mapping[Kind, str | None]) -> list[Draft]:
    """The well-formed drafts in ``pack``'s inbox, sorted by file name;
    ``keys`` gives the pack's ``family`` and ``task`` keys (``None``: unknown,
    so that draft is skipped)."""
    folder = pack.root / INBOX
    found = []
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        kind, key = _record_of(path.stem, keys)
        text = path.read_text(encoding="utf-8")
        sections = parse_sections(text)
        if kind is not None and key is not None and not unwritten(sections):
            found.append(Draft(kind, key, sections, text))
    return found


def _record_of(
    stem: str, keys: Mapping[Kind, str | None]
) -> tuple[Kind | None, str | None]:
    """Which record a draft file is for: ``family``/``task`` by the pack's
    keys, ``repair-<check>`` by a check the gate has."""
    if stem in ("family", "task"):
        return stem, keys.get(stem)  # type: ignore[return-value]
    check = stem.removeprefix("repair-").replace("-", "_")
    return (
        ("repair", check)
        if stem.startswith("repair-") and check in CHECKS
        else (None, None)
    )
