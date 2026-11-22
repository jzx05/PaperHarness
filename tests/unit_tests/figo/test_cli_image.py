"""``figo image``: show the configured image models and switch which draw."""

from __future__ import annotations

import json

import pytest

from figo.cli.catalog import choices
from figo.cli.main import main

CONFIG = """\
# my image models
[image]
directions = 2

[[image.models]]
api = "gemini"
base_url = "https://g.example/v1beta"
model = "gemini-image"
api_key = "sk-secret-one"   # only for images

[[image.models]]
api = "openai"
base_url = "https://o.example/v1"
model = "gpt-image"
api_key = "sk-secret-two"
enabled = false
"""


@pytest.fixture
def config(isolated_home):
    path = isolated_home / "config.toml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


def test_show_lists_every_model_without_its_key(config, capsys) -> None:
    assert main(["--json", "image", "show"]) == 0
    out = capsys.readouterr().out
    assert "sk-secret" not in out
    data = json.loads(out)["data"]
    assert [(m["model"], m["key"], m["draws"]) for m in data["models"]] == [
        ("gemini-image", "set", "yes"),
        ("gpt-image", "set", "no"),
    ]
    assert data["settings"] == "ok"
    picker = choices("image-model")
    assert [c["value"] for c in picker] == ["gemini-image", "gpt-image"]
    assert "sk-secret" not in json.dumps(picker)


def test_use_switches_the_drawing_model_and_keeps_the_file(config, capsys) -> None:
    assert main(["image", "use", "gpt-image"]) == 0
    assert "| 2 | gpt-image |" in capsys.readouterr().out
    text = config.read_text(encoding="utf-8")
    # Comments and keys stay; only `enabled` moves.
    assert "# my image models" in text and "# only for images" in text
    assert text.count("sk-secret") == 2
    assert main(["--json", "image", "show"]) == 0
    data = json.loads(capsys.readouterr().out)["data"]
    assert [m["draws"] for m in data["models"]] == ["no", "yes"]
    # By number too; both drawing make 2 x 2 = 4 candidates.
    assert main(["image", "use", "1", "2"]) == 0
    assert "enabled" not in config.read_text(encoding="utf-8")


def test_use_writes_nothing_when_the_choice_cannot_run(config) -> None:
    config.write_text(CONFIG.replace("directions = 2", "directions = 3"), "utf-8")
    before = config.read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        main(["image", "use", "gemini-image", "gpt-image"])  # 6 candidates
    with pytest.raises(SystemExit):
        main(["image", "use", "dall-e"])
    assert config.read_text(encoding="utf-8") == before
