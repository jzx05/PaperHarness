"""Every registered gate check runs in some task.

``register_check`` puts a check in the registry; it runs only when its name
is in a list a task runs. A check registered and listed nowhere would pass
review and never gate anything, so this test names it.
"""

from __future__ import annotations

import importlib
import pkgutil

import figo
from figo.canvas.checks import CHECKS, SCENE_CHECKS


def _import_all() -> None:
    """Import every figo module, so every check is registered. A module whose
    optional dependency is missing is skipped: its checks cannot run either."""
    for module in pkgutil.walk_packages(figo.__path__, "figo."):
        try:
            importlib.import_module(module.name)
        except ImportError:
            continue


def run_lists() -> set[str]:
    """Every check name some task runs: the scene checks (every SVG task),
    the reconstruction's list, and the figure task's region warning."""
    from figo.edit.reconstruct.session import CHECKS as RECONSTRUCTION

    return {*SCENE_CHECKS, *RECONSTRUCTION, "blueprint_regions"}


def orphans() -> list[str]:
    """Registered checks that no task runs."""
    _import_all()
    return sorted(set(CHECKS) - run_lists())


def test_every_registered_check_runs_somewhere() -> None:
    assert orphans() == []


def test_an_unlisted_check_is_caught(monkeypatch) -> None:
    monkeypatch.setitem(CHECKS, "never_run", ("layout", lambda scene, context: ()))
    assert "never_run" in orphans()


def test_a_listed_name_that_is_not_registered_is_caught() -> None:
    """The other direction: a run list naming a check nobody registered
    would fail only when a task reaches it, at run time."""
    _import_all()
    assert sorted(run_lists() - set(CHECKS)) == []
