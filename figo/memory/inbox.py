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

from dataclasses import dataclass
from pathlib import Path

from figo.canvas.checks import CHECKS
from figo.memory.store import SECTIONS, Kind, Memory
from figo.pack import Pack

#: The inbox, relative to the pack.
INBOX = Path("notes") / "memory"


@dataclass(frozen=True)
class Draft:
    kind: Kind
    #: The check for a repair; ``None`` for family and task drafts, whose key
    #: is the pack's layout or paper.
    check: str | None
    #: The three sections, as Markdown.
    body: str


def drafts(pack: Pack) -> list[Draft]:
    """The well-formed drafts in ``pack``'s inbox, sorted by file name."""
    folder = pack.root / INBOX
    found = []
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        name = path.stem
        if name in ("family", "task"):
            kind, check = name, None
        elif (
            name.startswith("repair-")
            and (check := name.removeprefix("repair-").replace("-", "_")) in CHECKS
        ):
            kind = "repair"
        else:
            continue
        body = path.read_text(encoding="utf-8")
        probe = Memory(id="", kind=kind, key="", title="", body=body)  # type: ignore[arg-type]
        if probe.unwritten():
            continue
        sections = "\n\n".join(f"## {s}\n\n{probe.section(s)}" for s in SECTIONS[:3])
        found.append(Draft(kind, check, sections + "\n"))  # type: ignore[arg-type]
    return found
