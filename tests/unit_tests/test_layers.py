"""The package layers hold: import-linter's contracts in pyproject.toml.

``lint-imports`` runs in ``poe lint`` too; this test keeps the contracts
honest in the unit suite and shows they can fail: an upward import in a
throwaway package trips the same kind of contract.
"""

from __future__ import annotations

import subprocess
import sys
import textwrap
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LINT = [
    sys.executable,
    "-c",
    "from importlinter.cli import lint_imports_command as c; c()",
]


def _lint(cwd: Path, config: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([*LINT, "--config", str(config), "--no-cache"],
                          capture_output=True, text=True, cwd=cwd,
                          env={"PYTHONPATH": str(cwd), "PATH": ""})  # fmt: skip


def test_import_linter_is_installed() -> None:
    """Not importorskip: import-linter is in the dev extra, which every
    checkout and CI installs, and a skip would pass with no contract checked."""
    try:
        version("import-linter")
    except PackageNotFoundError:
        raise AssertionError("import-linter is missing: uv sync --all-extras") from None


def test_the_layer_contracts_hold() -> None:
    result = _lint(ROOT, ROOT / "pyproject.toml")
    assert result.returncode == 0, result.stdout + result.stderr


def test_an_upward_import_is_caught(tmp_path: Path) -> None:
    package = tmp_path / "toy"
    (package / "low").mkdir(parents=True)
    (package / "high").mkdir()
    for path in ("__init__.py", "high/__init__.py", "low/__init__.py"):
        (package / path).write_text("", encoding="utf-8")
    (package / "low" / "base.py").write_text("import toy.high\n", encoding="utf-8")
    config = tmp_path / "pyproject.toml"
    config.write_text(
        textwrap.dedent("""
        [tool.importlinter]
        root_package = "toy"

        [[tool.importlinter.contracts]]
        name = "toy layers"
        type = "layers"
        layers = ["toy.high", "toy.low"]
    """),
        encoding="utf-8",
    )
    result = _lint(tmp_path, config)
    assert result.returncode != 0
    assert "toy.low.base -> toy.high" in result.stdout


def _figo_config() -> str:
    return (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_every_package_is_placed() -> None:
    """exhaustive: a new package in no layer fails, rather than being free to
    import anything."""
    assert "exhaustive = true" in _figo_config()


def test_only_the_named_exceptions_break_the_order() -> None:
    """Each exception is one import, named; a new upward import is not
    covered by an existing one."""
    config = _figo_config()
    start = config.index("ignore_imports = [")
    block = config[start : config.index("]", start)]
    lines = [line.strip() for line in block.splitlines()]
    imports = [line.strip('",') for line in lines if line.startswith('"')]
    assert imports == [
        "figo.tools.brief_tools -> figo.session.history",
        "figo.ocr -> figo.canvas.geometry",
    ]
