"""The extras a run needs are checked before anything is spent."""

from __future__ import annotations

import pytest

from figo.cli import doctor
from figo.utils import extras


def _without(monkeypatch: pytest.MonkeyPatch, *modules: str) -> None:
    real = extras.find_spec
    monkeypatch.setattr(
        extras, "find_spec", lambda name: None if name in modules else real(name)
    )


def test_a_run_fails_first_naming_the_modules_and_the_install(monkeypatch) -> None:
    _without(monkeypatch, "PIL")
    with pytest.raises(RuntimeError) as failed:
        extras.require(extras.FIGURE_RUN, "a figure run")
    message = str(failed.value)
    assert message.startswith("a figure run needs PIL")
    # Pillow comes with both blueprint and library; the hint installs both.
    assert "pip install 'figo[blueprint,library]'" in message


def test_an_installed_run_passes_and_doctor_says_so(monkeypatch) -> None:
    extras.require(extras.FIGURE_RUN, "a figure run")
    assert doctor._extras().level == "ok"


def test_doctor_lists_each_missing_extra(monkeypatch) -> None:
    _without(monkeypatch, "segno", "pyarrow")
    check = doctor._extras()
    assert check.level == "fail"
    assert "library (pyarrow)" in check.detail and "poster (segno)" in check.detail


def test_the_cli_stops_before_the_config_is_read(monkeypatch, tmp_path, capsys) -> None:
    from figo.cli.main import main

    _without(monkeypatch, "cv2")
    with pytest.raises(SystemExit) as stopped:
        main(["new", str(tmp_path / "idea.md")])
    assert stopped.value.code == 2
    assert "pip install 'figo[blueprint]'" in capsys.readouterr().err
