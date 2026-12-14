"""``figo web``: what it refuses before it starts, and the URL it prints."""

from __future__ import annotations

from pathlib import Path

import pytest

from figo.cli.main import main
from figo.web.settings import Settings


def test_without_pi_on_the_path_it_exits_2(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(SystemExit) as exit_:
        main(["web", "--no-open"])
    assert exit_.value.code == 2
    assert "pi is not on PATH" in capsys.readouterr().err


def test_outside_a_checkout_it_exits_2(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr("figo.web.settings.CHECKOUT", tmp_path)
    with pytest.raises(SystemExit) as exit_:
        main(["web", "--no-open"])
    assert exit_.value.code == 2
    assert "pi/figo/index.ts" in capsys.readouterr().err


def test_the_url_carries_the_token() -> None:
    from figo.web.server import url

    settings = Settings(checkout=Path("/c"), home=Path("/h"), port=4000, token="t0k")
    assert url(settings) == "http://127.0.0.1:4000/?token=t0k"
    wide = Settings(checkout=Path("/c"), home=Path("/h"), host="0.0.0.0", token="t")
    # A server bound to every address is still opened through this machine.
    assert url(wide) == "http://127.0.0.1:3090/?token=t"
