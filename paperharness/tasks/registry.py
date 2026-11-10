"""Task registry: resolve ``tasks.<name>`` lazily.

Task packages live in the top-level ``tasks/`` directory next to the
``paperharness`` package. Each exposes ``get_task_spec()`` and
``get_toolkit(...)``; importing a task must stay cheap so discovery and CLI
help work without optional renderer or SDK packages. Discovery lists the
subpackages of ``tasks``; there is no entry-point mechanism for tasks.
"""

from __future__ import annotations

import importlib
import pkgutil
import sys
from types import ModuleType
from typing import Any

from paperharness.tasks.spec import TaskSpec
from paperharness.tools.toolkit import Toolkit
from paperharness.utils.config import get_repo_root

# Prepend the repository root to sys.path (unless it is already there) so
# ``import tasks`` finds this repository's task plugins even when the project
# is not installed.
_REPO_ROOT = str(get_repo_root())
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)


def _resolve(name: str) -> ModuleType:
    # Only identifier-like names, so a name always maps to one subpackage of
    # ``tasks`` and never to a dotted submodule path.
    if not name or not name.replace("_", "").isalnum():
        raise ValueError(f"invalid task name: {name!r}")
    try:
        return importlib.import_module(f"tasks.{name}")
    except ModuleNotFoundError as exc:
        # Only a missing task package means "unknown task"; a missing module
        # inside an existing task is a real error and keeps its traceback.
        if exc.name in (f"tasks.{name}", "tasks"):
            known = ", ".join(enumerate_tasks()) or "none"
            raise ValueError(f"unknown task {name!r}; available: {known}") from exc
        raise


def enumerate_tasks() -> tuple[str, ...]:
    """Names of importable task packages (subpackages not starting with ``_``)."""
    import tasks

    return tuple(
        sorted(
            module.name
            for module in pkgutil.iter_modules(tasks.__path__)
            if module.ispkg and not module.name.startswith("_")
        )
    )


def get_task_spec(name: str) -> TaskSpec:
    """Return the spec of a task."""
    return _resolve(name).get_task_spec()


def get_toolkit(name: str, **kwargs: Any) -> Toolkit:
    """Build the toolkit of a task (see each task's ``get_toolkit``)."""
    return _resolve(name).get_toolkit(**kwargs)
