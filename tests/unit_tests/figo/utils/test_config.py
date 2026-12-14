"""Where the user's data lives: the checkout, ``~/.figo``, or ``FIGO_HOME``."""

from __future__ import annotations

from pathlib import Path

import pytest

from figo.utils import config


def test_figo_home_wins(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("FIGO_HOME", str(tmp_path / "data"))
    assert config.home_dir() == (tmp_path / "data").resolve()


def test_a_checkout_keeps_its_data_beside_the_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FIGO_HOME", raising=False)
    monkeypatch.setattr(config, "IN_CHECKOUT", True)
    assert config.home_dir() == config.CHECKOUT


def test_an_installed_figo_writes_to_the_users_home(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # site-packages is no place for packs: a pip install goes to ~/.figo.
    monkeypatch.delenv("FIGO_HOME", raising=False)
    monkeypatch.setattr(config, "IN_CHECKOUT", False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert config.home_dir() == tmp_path / ".figo"


def test_this_checkout_is_recognized_as_one() -> None:
    assert config.IN_CHECKOUT
    assert (config.CHECKOUT / "pyproject.toml").is_file()
