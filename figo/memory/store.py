"""Memory records: one Markdown file each, and the folder that holds them.

A record's front matter names it and its state::

    ---
    id: repair-edge-anchors
    kind: repair
    check: edge_anchors
    status: candidate
    title: Edge ends that miss their node's frame
    evidence: <evidence folder>, <evidence folder>
    ---

The body holds four sections, each prose for the agent or the person who
writes it: ``## Applies when``, ``## Does not apply``, ``## Recipe``, and
``## Evidence``. Extraction drafts them; a section still starting with
:data:`TODO` has not been written, and such a memory cannot be published.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from figo.utils import frontmatter
from figo.utils.io import write_text_atomic

Status = Literal["candidate", "verified", "published"]
STATUSES: tuple[Status, ...] = ("candidate", "verified", "published")
#: The body's sections, in order.
SECTIONS = ("Applies when", "Does not apply", "Recipe", "Evidence")
#: How a drafted section starts until someone writes it.
TODO = "TODO"
#: Subfolder of the memory folder that holds the evidence snapshots.
EVIDENCE = "evidence"
#: Keys (``Repair.key``) of evidence pruned for no longer replaying, one per
#: line: extraction skips them, so a pruned fix does not come back.
REJECTED = "rejected.txt"


@dataclass
class Memory:
    """One memory record."""

    id: str
    #: The gate check it is about, e.g. ``edge_anchors``.
    check: str
    title: str
    status: Status = "candidate"
    #: What it records; ``repair`` (how a check's error was fixed) for now.
    kind: str = "repair"
    #: Evidence ids: folders under ``memory/evidence/``.
    evidence: list[str] = field(default_factory=list)
    body: str = ""

    def section(self, name: str) -> str:
        """The text under ``## name``, without the heading; "" if absent."""
        parts = re.split(r"^## +(.+?)\s*$", self.body, flags=re.M)
        for heading, text in zip(parts[1::2], parts[2::2], strict=True):
            if heading == name:
                return text.strip()
        return ""

    def unwritten(self) -> list[str]:
        """The sections an agent reads that are still drafts."""
        return [
            name
            for name in SECTIONS[:3]
            if not self.section(name) or self.section(name).startswith(TODO)
        ]

    def text(self) -> str:
        fields = {
            "id": self.id,
            "kind": self.kind,
            "check": self.check,
            "status": self.status,
            "title": self.title,
            "evidence": ", ".join(self.evidence),
        }
        return frontmatter.join(fields, self.body)

    @classmethod
    def parse(cls, text: str) -> Memory:
        """A record from its file's text.

        Raises:
            ValueError: If the front matter lacks ``id`` or ``check``, or names
                an unknown status.
        """
        fields, body = frontmatter.split(text)
        if not fields.get("id") or not fields.get("check"):
            raise ValueError("a memory needs an id and a check in its front matter")
        status = fields.get("status", "candidate")
        if status not in STATUSES:
            raise ValueError(f"unknown status {status!r}; one of {STATUSES}")
        evidence = [e.strip() for e in fields.get("evidence", "").split(",")]
        return cls(
            id=fields["id"],
            check=fields["check"],
            title=fields.get("title", ""),
            status=status,  # type: ignore[arg-type]
            kind=fields.get("kind", "repair"),
            evidence=[e for e in evidence if e],
            body=body,
        )


class MemoryStore:
    """The memories in one folder: ``<id>.md`` each, evidence in ``evidence/``."""

    def __init__(self, root: Path) -> None:
        self.root = root

    @property
    def evidence_dir(self) -> Path:
        return self.root / EVIDENCE

    def rejected(self) -> set[str]:
        """Keys of the evidence pruned from this store."""
        path = self.root / REJECTED
        if not path.is_file():
            return set()
        return {
            line.strip()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }

    def reject(self, keys: list[str]) -> None:
        """Remember ``keys`` as pruned (see :data:`REJECTED`)."""
        known = self.rejected()
        lines = sorted(known | set(keys))
        write_text_atomic(self.root / REJECTED, "\n".join(lines) + "\n")

    def path(self, memory_id: str) -> Path:
        return self.root / f"{memory_id}.md"

    def all(self) -> list[Memory]:
        """Every memory, sorted by id."""
        if not self.root.is_dir():
            return []
        return [
            Memory.parse(path.read_text(encoding="utf-8"))
            for path in sorted(self.root.glob("*.md"))
        ]

    def get(self, memory_id: str) -> Memory:
        """Raises :class:`KeyError` if there is no such memory."""
        path = self.path(memory_id)
        if not path.is_file():
            raise KeyError(f"no memory {memory_id!r} in {self.root}")
        return Memory.parse(path.read_text(encoding="utf-8"))

    def for_check(self, check: str) -> Memory | None:
        """The memory about ``check``, if one exists."""
        return next((m for m in self.all() if m.check == check), None)

    def save(self, memory: Memory) -> Path:
        return write_text_atomic(self.path(memory.id), memory.text())

    def published(self) -> list[Memory]:
        """The memories agents may read."""
        return [m for m in self.all() if m.status == "published"]


def snapshot(memories: list[Memory]) -> dict[str, object]:
    """What a run could read, for its record: the ids, and a digest of their
    text so two runs with the same ids but edited recipes are told apart."""
    digest = hashlib.sha256()
    for memory in sorted(memories, key=lambda m: m.id):
        digest.update(memory.text().encode("utf-8"))
    return {
        "published": [m.id for m in memories],
        "sha256": digest.hexdigest() if memories else None,
    }
