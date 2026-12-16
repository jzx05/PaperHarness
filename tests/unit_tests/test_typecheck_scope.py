"""pyright checks the tests and scripts too, and its exclusions stay named.

A test that passes a loose fake where figo's types are strict hides a
mismatch the product code would be refused for. Every excluded test file is
listed by name, and each must still exist, so a removed or renamed file
cannot leave a stale hole behind.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYRIGHT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"][
    "pyright"
]
#: pyright's own defaults, which an explicit `exclude` replaces.
DEFAULTS = {"**/node_modules", "**/__pycache__", "**/.*"}


def test_pyright_checks_the_code_the_tests_and_the_scripts() -> None:
    assert set(PYRIGHT["include"]) == {"figo", "tests", "examples"}


def test_every_exclusion_is_one_named_file_that_exists() -> None:
    named = [entry for entry in PYRIGHT["exclude"] if entry not in DEFAULTS]
    assert all("*" not in entry and entry.endswith(".py") for entry in named)
    assert all((ROOT / entry).is_file() for entry in named)
    assert len(named) <= 2  # it only shrinks
