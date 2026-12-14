"""The core imports without the extras (CLAUDE.md: optional imports at their
use sites), so ``import figo`` and every ``--help`` work on a bare install.

A child interpreter blocks every package ruff bans at module level
(``banned-module-level-imports`` in ``pyproject.toml``, the one list of the
extras' import names), imports every figo module, and builds every parser's
help. CI also runs this test in an environment with no extras installed.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

#: Modules that are themselves an extra's use site: figo imports them lazily,
#: and on a bare install they fail on exactly that package.
USE_SITES = {"figo.sources.latex": "pylatexenc", "figo.web.server": "fastapi"}

CHILD = r"""
import argparse, importlib, importlib.abc, json, pkgutil, sys

BLOCKED = set(json.loads(sys.argv[1]))


class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in BLOCKED:
            raise ModuleNotFoundError(f"No module named {name!r}", name=name)
        return None


sys.meta_path.insert(0, Block())
import figo

failed = {}
for info in pkgutil.walk_packages(figo.__path__, "figo."):
    try:
        importlib.import_module(info.name)
    except ModuleNotFoundError as exc:
        failed[info.name] = exc.name.split(".")[0] if exc.name else repr(exc)
    except Exception as exc:
        failed[info.name] = repr(exc)

from figo.cli.main import build_parser


def helps(parser):
    parser.format_help()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for sub in action.choices.values():
                helps(sub)


helps(build_parser())
print(json.dumps(failed))
"""


def _blocked() -> list[str]:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return config["tool"]["ruff"]["lint"]["flake8-tidy-imports"][
        "banned-module-level-imports"
    ]


def test_every_module_and_help_imports_without_the_extras() -> None:
    result = subprocess.run(
        [sys.executable, "-c", CHILD, json.dumps(_blocked())],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    failed = json.loads(result.stdout.strip().splitlines()[-1])
    assert failed == USE_SITES
