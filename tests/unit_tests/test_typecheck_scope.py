"""pyright checks the tests and scripts too, and leaves nothing out.

A test that passes a loose fake where figo's types are strict hides a
mismatch the product code would be refused for, so no test or script file
is excluded from the check.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
PYRIGHT = CONFIG["tool"]["pyright"]


def test_pyright_checks_the_code_the_tests_and_the_scripts() -> None:
    assert set(PYRIGHT["include"]) == {"figo", "tests", "examples"}


def test_nothing_is_left_out_of_the_check() -> None:
    assert "exclude" not in PYRIGHT and "ignore" not in PYRIGHT
