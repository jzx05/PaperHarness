"""Memory corpus access and indexing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

MemoryAccess = Literal["none", "read_only", "inbox_write"]


@dataclass(frozen=True)
class MemoryManager:
    """Describe which memory directories a session may read and write.

    Layout::

        <root>/
          MEMORY.md          # index, one line per note
          notes/*.md         # published notes with YAML front matter
          inbox/<run_tag>/   # drafts written during a run, promoted after review
    """

    root: Path | None
    access: MemoryAccess = "none"
    run_tag: str | None = None

    @property
    def enabled(self) -> bool:
        return self.root is not None and self.access != "none"

    @property
    def inbox(self) -> Path | None:
        if not self.enabled or self.access != "inbox_write" or self.run_tag is None:
            return None
        assert self.root is not None
        return self.root / "inbox" / self.run_tag

    def read_roots(self) -> tuple[Path, ...]:
        """Directories the session may read."""
        return (self.root,) if self.enabled and self.root is not None else ()

    def write_roots(self) -> tuple[Path, ...]:
        """Directories the session may write (only its own inbox)."""
        inbox = self.inbox
        if inbox is None:
            return ()
        inbox.mkdir(parents=True, exist_ok=True)
        return (inbox,)

    def protected(self) -> tuple[Path, ...]:
        """Published notes stay read-only even though the inbox is under the root."""
        if not self.enabled or self.root is None:
            return ()
        return (self.root / "notes", self.root / "MEMORY.md")

    def index_text(self) -> str:
        """Return ``MEMORY.md`` content, or an empty string."""
        if not self.enabled or self.root is None:
            return ""
        index = self.root / "MEMORY.md"
        return index.read_text(encoding="utf-8") if index.is_file() else ""
