"""``figo doctor``: config checks, offline (``isolated_home`` holds a test config)."""

from __future__ import annotations

from pathlib import Path

import pytest

from figo.cli import doctor
from tests.unit_tests.conftest import TEST_CONFIG

JUDGE = """
[[judges]]
api = "openai"
base_url = "https://judge.example/v1"
model = "judge-model"
api_key = "{key}"
"""


def test_a_missing_config_fails_with_the_fix(isolated_home: Path) -> None:
    (isolated_home / "config.toml").unlink()
    check = doctor._config()
    assert check.level == "fail"
    assert "config.example.toml" in check.detail


@pytest.mark.parametrize(("key", "level"), [("sk-test", "fail"), ("sk-judge", "ok")])
def test_the_judge_needs_a_key_of_its_own(
    isolated_home: Path, key: str, level: str
) -> None:
    (isolated_home / "config.toml").write_text(
        TEST_CONFIG + JUDGE.format(key=key), encoding="utf-8"
    )
    check = doctor._judge()
    assert check.level == level
    assert key not in check.detail  # a key is never printed


def test_without_a_judge_only_the_libraries_are_affected(isolated_home: Path) -> None:
    assert doctor._judge().level == "warn"


def test_the_old_judge_key_fails_with_how_to_fix_it(isolated_home: Path) -> None:
    config = isolated_home / "config.toml"
    config.write_text(
        config.read_text(encoding="utf-8")
        + '\n[[eval.judges]]\napi = "openai"\nbase_url = "https://j/v1"\nmodel = "j"\n',
        encoding="utf-8",
    )
    check = doctor._judge()
    assert check.level == "fail" and "[[judges]]" in check.detail


@pytest.mark.parametrize(("version", "level"), [("1.6.0", "ok"), ("1.5.2", "fail")])
def test_pi_must_be_the_pinned_version(
    monkeypatch: pytest.MonkeyPatch, version: str, level: str
) -> None:
    import subprocess

    monkeypatch.setattr(doctor.shutil, "which", lambda name: "/bin/pi")
    monkeypatch.setattr(
        doctor.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=f"{version}\n"),
    )
    check = doctor._pi()
    assert check.level == level
    assert "1.6.0" in check.detail
