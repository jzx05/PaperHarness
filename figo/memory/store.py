"""Memory records: one Markdown file each, and the folder that holds them.

Three kinds, after RPent's tiers (``docs/memory.md``), each keyed so a run
finds its own without search:

- ``repair``: how a gate check's error was fixed; keyed by the check, read by
  every draw session (the global tier).
- ``family``: how figures of one layout structure were drawn; keyed by the
  structure (``stacked_rows``...), read by runs of that layout.
- ``task``: how one paper's figure was drawn; keyed by the paper, read by
  runs of the same paper.

A record's file::

    ---
    id: repair-text-overflow
    kind: repair
    key: text_overflow
    status: probable
    title: Fixing text_overflow
    evidence: <evidence folder>, <evidence folder>
    ---

    ## Applies when
    ## Does not apply
    ## Recipe
    ## Evidence        (written from the evidence list)

A section still starting with :data:`TODO` is unwritten, and agents never
see such a record. The status is a confidence level counted from the
evidence (:func:`level`), never set by hand.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from figo.utils import frontmatter
from figo.utils.clock import now
from figo.utils.io import write_text_atomic

Kind = Literal["repair", "family", "task"]
KINDS: tuple[Kind, ...] = ("repair", "family", "task")
Status = Literal["candidate", "probable", "verified"]
STATUSES: tuple[Status, ...] = ("candidate", "probable", "verified")
#: The levels agents read; a candidate rests on too little.
READABLE: tuple[Status, ...] = ("probable", "verified")
#: Evidence needed for each level: ``probable`` from this many, ``verified``
#: from this many drawn from at least :data:`VERIFIED_PACKS` packs (RPent:
#: >=2 cells probable, >=3 cells and >=2 task identities verified).
PROBABLE_EVIDENCE, VERIFIED_EVIDENCE, VERIFIED_PACKS = 2, 3, 2
#: The sections agents read, in order.
SECTIONS = ("Applies when", "Does not apply", "Recipe")
#: How a drafted section starts until someone writes it.
TODO = "TODO"
#: A record's title, by kind.
TITLES: dict[Kind, str] = {
    "repair": "Fixing {key}",
    "family": "Drawing {key}",
    "task": "The figure of {key}",
}
#: Subfolders of the memory folder: evidence, and drafts that differed from
#: a record's written text (kept for a person to weigh).
EVIDENCE, ARCHIVE = "evidence", "archive"
#: Keys of evidence pruned for no longer replaying, one per line: extraction
#: skips them, so a pruned fix does not come back.
REJECTED = "rejected.txt"


def memory_id(kind: Kind, key: str) -> str:
    """``repair-edge-anchors``, ``family-stacked-rows``, ``task-2302-03004-1a2b3c4d``."""
    return f"{kind}-" + re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")


def level(packs: list[str], holds: bool) -> Status:
    """The confidence of a record whose evidence comes from ``packs`` (one
    entry per evidence) and all of it ``holds``."""
    if not holds or len(packs) < PROBABLE_EVIDENCE:
        return "candidate"
    if len(packs) >= VERIFIED_EVIDENCE and len(set(packs)) >= VERIFIED_PACKS:
        return "verified"
    return "probable"


def parse_sections(text: str) -> dict[str, str]:
    """The :data:`SECTIONS` in Markdown ``text``, each without its heading;
    missing ones are empty."""
    parts = re.split(r"^## +(.+?)\s*$", text, flags=re.M)
    found = dict(zip(parts[1::2], (p.strip() for p in parts[2::2]), strict=True))
    return {name: found.get(name, "") for name in SECTIONS}


def unwritten(sections: dict[str, str]) -> list[str]:
    """The sections that are empty or still drafts."""
    return [n for n in SECTIONS if not sections.get(n) or sections[n].startswith(TODO)]


@dataclass
class Memory:
    """One memory record."""

    id: str
    kind: Kind
    #: What it is about: the check, the layout structure, or the paper.
    key: str
    title: str
    status: Status = "candidate"
    #: Evidence folders under ``memory/evidence/``.
    evidence: list[str] = field(default_factory=list)
    sections: dict[str, str] = field(
        default_factory=lambda: dict.fromkeys(SECTIONS, TODO)
    )

    @classmethod
    def new(cls, kind: Kind, key: str, **written: str) -> Memory:
        """A record about ``key``; sections not given (``applies_when="..."``)
        are drafts."""
        sections = {n: written.get(n.lower().replace(" ", "_"), TODO) for n in SECTIONS}
        return cls(memory_id(kind, key), kind, key, TITLES[kind].format(key=key),
                   sections=sections)  # fmt: skip

    def section(self, name: str) -> str:
        return self.sections.get(name, "")

    def unwritten(self) -> list[str]:
        return unwritten(self.sections)

    @property
    def readable(self) -> bool:
        """Whether agents may read it: confident enough, and written."""
        return self.status in READABLE and not self.unwritten()

    def text(self) -> str:
        fields = {
            "id": self.id, "kind": self.kind, "key": self.key, "status": self.status,
            "title": self.title, "evidence": ", ".join(self.evidence),
        }  # fmt: skip
        body = "".join(f"## {n}\n\n{self.sections[n]}\n\n" for n in SECTIONS)
        listed = "".join(f"- `{e}`\n" for e in self.evidence)
        return frontmatter.join(fields, f"{body}## Evidence\n\n{listed}")

    @classmethod
    def parse(cls, text: str) -> Memory:
        """A record from its file's text.

        Raises:
            ValueError: If the front matter lacks ``id`` or ``key``, or names
                an unknown kind or status.
        """
        fields, body = frontmatter.split(text)
        if not fields.get("id") or not fields.get("key"):
            raise ValueError("a memory needs an id and a key in its front matter")
        kind, status = fields.get("kind", "repair"), fields.get("status", "candidate")
        if kind not in KINDS or status not in STATUSES:
            raise ValueError(f"unknown kind {kind!r} or status {status!r}")
        return cls(
            id=fields["id"],
            kind=kind,  # type: ignore[arg-type]
            key=fields["key"],
            title=fields.get("title", ""),
            status=status,  # type: ignore[arg-type]
            evidence=[
                e.strip() for e in fields.get("evidence", "").split(",") if e.strip()
            ],
            sections=parse_sections(body),
        )


class MemoryStore:
    """The memories in one folder: ``<id>.md`` each, evidence in ``evidence/``,
    archived drafts in ``archive/``."""

    def __init__(self, root: Path) -> None:
        self.root = root

    @property
    def evidence_dir(self) -> Path:
        return self.root / EVIDENCE

    def path(self, memory_id: str) -> Path:
        return self.root / f"{memory_id}.md"

    def all(self) -> list[Memory]:
        """Every memory, sorted by id."""
        if not self.root.is_dir():
            return []
        return [
            Memory.parse(p.read_text(encoding="utf-8"))
            for p in sorted(self.root.glob("*.md"))
        ]

    def get(self, memory_id: str) -> Memory:
        """Raises :class:`KeyError` if there is no such memory."""
        path = self.path(memory_id)
        if not path.is_file():
            raise KeyError(f"no memory {memory_id!r} in {self.root}")
        return Memory.parse(path.read_text(encoding="utf-8"))

    def find(self, kind: Kind, key: str) -> Memory | None:
        """The memory of ``kind`` about ``key``, if one exists."""
        try:
            return self.get(memory_id(kind, key))
        except KeyError:
            return None

    def save(self, memory: Memory) -> Path:
        return write_text_atomic(self.path(memory.id), memory.text())

    def delete(self, memory: Memory) -> None:
        self.path(memory.id).unlink(missing_ok=True)

    def archive(self, memory_id: str, draft: str) -> Path:
        """Keep a draft that differed from ``memory_id``'s written text."""
        stamp = re.sub(r"\D", "", now()[:19])
        return write_text_atomic(self.root / ARCHIVE / f"{memory_id}-{stamp}.md", draft)

    def pending(self, memory_id: str) -> list[Path]:
        """The archived drafts for ``memory_id`` that wait for a person."""
        return sorted((self.root / ARCHIVE).glob(f"{memory_id}-*.md"))

    def rejected(self) -> set[str]:
        """Keys of the evidence pruned from this store."""
        path = self.root / REJECTED
        lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        return {line.strip() for line in lines if line.strip()}

    def reject(self, keys: list[str]) -> None:
        """Remember ``keys`` as pruned (see :data:`REJECTED`)."""
        lines = sorted(self.rejected() | set(keys))
        write_text_atomic(self.root / REJECTED, "\n".join(lines) + "\n")


def snapshot(memories: list[Memory]) -> dict[str, object]:
    """What a run could read, for its record: the ids, and a digest of their
    text so two runs with the same ids but edited recipes are told apart."""
    digest = hashlib.sha256()
    for memory in sorted(memories, key=lambda m: m.id):
        digest.update(memory.text().encode("utf-8"))
    return {
        "read": [m.id for m in memories],
        "sha256": digest.hexdigest() if memories else None,
    }
