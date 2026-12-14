"""``figo --version`` names the version the packs record."""

from __future__ import annotations

import pytest

from figo import __version__
from figo.cli.main import main


def test_version_prints_figo_s_version(capsys) -> None:
    with pytest.raises(SystemExit) as exit_:
        main(["--version"])
    assert exit_.value.code == 0
    assert capsys.readouterr().out.strip() == f"figo {__version__}"
