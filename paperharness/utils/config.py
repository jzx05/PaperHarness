"""Path resolution and environment-variable configuration."""

from __future__ import annotations

import os
import time
from pathlib import Path


def get_repo_root() -> Path:
    """Return the repository root.

    Resolution order: ``PAPERHARNESS_REPO_ROOT``, then the parent of the
    ``paperharness`` package directory.
    """
    env = os.environ.get("PAPERHARNESS_REPO_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    return Path(__file__).resolve().parents[2]


def get_runs_dir() -> Path:
    """Return the directory that holds per-run outputs."""
    env = os.environ.get("PAPERHARNESS_RUNS_DIR")
    if env:
        return Path(env).expanduser().resolve()
    return get_repo_root() / "runs"


def default_run_tag(task: str, mode: str) -> str:
    """Build a sortable run tag such as ``figure-generate-20261108-213000``."""
    return f"{task}-{mode}-{time.strftime('%Y%m%d-%H%M%S')}"
