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


def test_a_missing_config_warns_with_the_fix(isolated_home: Path) -> None:
    # An agent on a subscription still converts images and makes posters.
    (isolated_home / "config.toml").unlink()
    check = doctor._config()
    assert check.level == "warn"
    assert "config.example.toml" in check.detail
    assert doctor._images().level == "warn"


def test_a_broken_config_fails(isolated_home: Path) -> None:
    (isolated_home / "config.toml").write_text("[image\n", encoding="utf-8")
    assert doctor._config().level == "fail"
    assert doctor._images().level == "fail"
    (isolated_home / "config.toml").write_text(
        '[[image.models]]\nmodel = "m"\n', encoding="utf-8"
    )
    images = doctor._images()
    assert images.level == "fail" and "no key" in images.detail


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


@pytest.mark.parametrize(("version", "level"), [("1.10.0", "ok"), ("1.6.0", "fail")])
def test_pi_must_be_the_pinned_version(
    monkeypatch: pytest.MonkeyPatch, version: str, level: str
) -> None:
    import subprocess

    from figo.planner import pi as pi_planner

    monkeypatch.setattr(pi_planner.shutil, "which", lambda name: "/bin/pi")
    monkeypatch.setattr(
        doctor.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=f"{version}\n"),
    )
    check = doctor._pi()
    assert check.level == level
    assert "1.10.0" in check.detail


def test_a_missing_config_names_the_template_figo_ships(isolated_home: Path) -> None:
    from figo.utils.config import CONFIG_TEMPLATE

    (isolated_home / "config.toml").unlink()
    # The template is in the package, so the fix works for a pip install too.
    assert CONFIG_TEMPLATE.is_file()
    assert str(CONFIG_TEMPLATE) in doctor._config().detail


def test_an_install_without_the_extension_has_no_pin_to_compare(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import subprocess

    from figo.planner import pi as pi_planner

    # A pip install has no pi/ folder beside the package.
    monkeypatch.setattr(doctor, "EXTENSION", tmp_path / "pi")
    monkeypatch.setattr(pi_planner.shutil, "which", lambda name: "/bin/pi")
    monkeypatch.setattr(
        doctor.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout="1.5.2\n"),
    )
    pi = doctor._pi()
    assert pi.level == "ok" and "comes from a checkout" in pi.detail
    extension = doctor._extension()
    assert extension.level == "warn" and str(tmp_path / "pi") in extension.detail
