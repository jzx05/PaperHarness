"""Workspace: the durable home of one artifact (figure or poster).

Layout::

    <workspace>/
      figure.svg | poster.html     # the editable source of truth
      assets/                      # imported images and figures
      paper/                       # normalized paper text for the agent
      .paperharness/               # harness-owned; agents must not edit
        workspace.json             # task and source name
        revisions.json             # revision manifest
        revisions/r000/ ...        # source snapshot, render, scene, report

The source file is the source of truth. The harness records its states as
revisions (the baseline each session starts from, every render, restores, and
the final state), so all sessions on a workspace share one history.
"""

from __future__ import annotations

import json
import time
from functools import cached_property
from pathlib import Path

from paperharness import __version__
from paperharness.session.history import RevisionHistory, sha256
from paperharness.utils.io import write_json_atomic, write_text_atomic

STATE_DIR_NAME = ".paperharness"
META_NAME = "workspace.json"


class Workspace:
    """Paths and source access for one artifact."""

    def __init__(self, root: Path, *, task: str, source_name: str) -> None:
        self.root = root.resolve()
        self.task = task
        self.source_name = source_name

    @property
    def source_path(self) -> Path:
        return self.root / self.source_name

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"

    @property
    def paper_dir(self) -> Path:
        return self.root / "paper"

    @property
    def state_dir(self) -> Path:
        return self.root / STATE_DIR_NAME

    @cached_property
    def history(self) -> RevisionHistory:
        return RevisionHistory(self.state_dir)

    def read_source(self) -> str:
        return self.source_path.read_text(encoding="utf-8")

    def source_bytes(self) -> bytes:
        return self.source_path.read_bytes()

    def write_source(self, text: str) -> None:
        write_text_atomic(self.source_path, text)

    def source_sha256(self) -> str:
        return sha256(self.source_bytes())

    @staticmethod
    def is_workspace(root: Path) -> bool:
        return (root / STATE_DIR_NAME / META_NAME).is_file()

    @classmethod
    def create(
        cls, root: Path, *, task: str, source_name: str, template: str
    ) -> Workspace:
        """Create a workspace; an existing source file is kept, otherwise ``template`` is written."""
        if cls.is_workspace(root):
            raise FileExistsError(f"already a workspace: {root}")
        root.mkdir(parents=True, exist_ok=True)
        workspace = cls(root, task=task, source_name=source_name)
        if not workspace.source_path.exists():
            write_text_atomic(workspace.source_path, template)
        workspace.assets_dir.mkdir(exist_ok=True)
        workspace.paper_dir.mkdir(exist_ok=True)
        write_json_atomic(
            workspace.state_dir / META_NAME,
            {
                "task": task,
                "source": source_name,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "paperharness": __version__,
            },
        )
        return workspace

    @classmethod
    def open(cls, root: Path) -> Workspace:
        """Open an existing workspace."""
        meta_path = root / STATE_DIR_NAME / META_NAME
        if not meta_path.is_file():
            raise FileNotFoundError(
                f"not a PaperHarness workspace (missing {meta_path})"
            )
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return cls(root, task=meta["task"], source_name=meta["source"])
