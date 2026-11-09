"""Revision history stored inside a workspace.

Unlike RPent's per-session ``EnvState``, the history lives in the workspace
and outlives any single agent session, so a figure can be checked again later
or reused in a poster. Every committed state (session baseline, agent render,
restore) becomes a numbered revision under
``<workspace>/.paperharness/revisions/`` holding the source snapshot plus the
render, scene, and check report.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from paperharness.utils.io import (
    write_bytes_atomic,
    write_json_atomic,
    write_text_atomic,
)

MANIFEST = "revisions.json"


def sha256(data: bytes) -> str:
    """Return the hex SHA-256 of ``data``."""
    return hashlib.sha256(data).hexdigest()


def _write_artifact(path: Path, value: bytes | str | dict | list) -> None:
    if isinstance(value, bytes):
        write_bytes_atomic(path, value)
    elif isinstance(value, str):
        write_text_atomic(path, value)
    else:
        write_json_atomic(path, value)


@dataclass
class Revision:
    """One committed state of the workspace source."""

    index: int
    action: str
    source_name: str
    source_sha256: str
    created_at: str
    files: list[str] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)
    command: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable copy."""
        return asdict(self)


class RevisionHistory:
    """Append-only revisions with a JSON manifest, safe across threads."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._lock = threading.Lock()
        self._revisions: list[Revision] = []
        manifest = root / MANIFEST
        if manifest.is_file():
            data = json.loads(manifest.read_text(encoding="utf-8"))
            self._revisions = [Revision(**item) for item in data.get("revisions", [])]

    def __len__(self) -> int:
        return len(self._revisions)

    def record(
        self,
        *,
        action: str,
        source_name: str,
        source: bytes,
        artifacts: Mapping[str, bytes | str | dict | list],
        summary: Mapping[str, Any] | None = None,
        command: Mapping[str, Any] | None = None,
    ) -> Revision:
        """Store the source snapshot and artifacts as the next revision.

        Args:
            action: What produced the revision, e.g. ``baseline`` or ``render``.
            source_name: Workspace-relative name of the source file.
            source: Source bytes at commit time.
            artifacts: Extra files by name; dicts and lists are stored as JSON.
            summary: Small JSON summary kept in the manifest.
            command: The tool call that produced the revision, if any.

        Returns:
            The recorded revision.
        """
        with self._lock:
            index = len(self._revisions)
            directory = self.directory(index)
            directory.mkdir(parents=True, exist_ok=True)
            files = [source_name]
            write_bytes_atomic(directory / source_name, source)
            for name, value in artifacts.items():
                _write_artifact(directory / name, value)
                files.append(name)
            revision = Revision(
                index=index,
                action=action,
                source_name=source_name,
                source_sha256=sha256(source),
                created_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                files=files,
                summary=dict(summary or {}),
                command=dict(command) if command is not None else None,
            )
            self._revisions.append(revision)
            self._write_manifest()
            return revision

    def amend(
        self,
        index: int,
        *,
        artifacts: Mapping[str, bytes | str | dict | list],
        summary: Mapping[str, Any] | None = None,
    ) -> Revision:
        """Add artifacts and summary fields to an existing revision.

        Used to write results that were held back while a session ran (see
        ``CanvasToolkit.flush_deferred``); the source snapshot never changes.
        """
        with self._lock:
            revision = self._revisions[index]
            directory = self.directory(revision.index)
            for name, value in artifacts.items():
                _write_artifact(directory / name, value)
                if name not in revision.files:
                    revision.files.append(name)
            revision.summary.update(summary or {})
            self._write_manifest()
            return revision

    def _write_manifest(self) -> None:
        write_json_atomic(
            self.root / MANIFEST,
            {"revisions": [item.to_dict() for item in self._revisions]},
        )

    def directory(self, index: int) -> Path:
        """Return the directory of revision ``index`` (not resolved)."""
        return self.root / "revisions" / f"r{index:03d}"

    def get(self, index: int = -1) -> Revision:
        """Return a revision by index; negative indices count from the end."""
        if not self._revisions:
            raise LookupError("no revisions recorded")
        try:
            return self._revisions[index]
        except IndexError:
            raise LookupError(
                f"revision {index} does not exist (have {len(self._revisions)})"
            ) from None

    def latest(self) -> Revision | None:
        """Return the newest revision, or ``None``."""
        return self._revisions[-1] if self._revisions else None

    def all(self) -> list[Revision]:
        """Return all revisions, oldest first."""
        return list(self._revisions)

    def path(self, index: int, name: str) -> Path:
        """Return the path of an artifact stored with a revision."""
        revision = self.get(index)
        if name not in revision.files:
            raise FileNotFoundError(f"revision {revision.index} has no {name!r}")
        return self.directory(revision.index) / name

    def read_bytes(self, index: int, name: str) -> bytes:
        """Read a stored artifact as bytes."""
        return self.path(index, name).read_bytes()

    def read_json(self, index: int, name: str) -> Any:
        """Read a stored JSON artifact."""
        return json.loads(self.path(index, name).read_text(encoding="utf-8"))
