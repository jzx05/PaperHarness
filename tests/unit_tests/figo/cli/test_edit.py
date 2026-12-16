"""``figo editer``: the edit models in ``config.toml``; ``figo edit`` outside pi."""

from __future__ import annotations

import io
import json
import sys

import pytest

from figo.cli.catalog import choices
from figo.cli.main import main

CONFIG = """\
[[image.models]]
api = "gemini"
base_url = "https://g.example/v1beta"
model = "gemini-image"
api_key = "sk-secret-image"

# gpt-image for edits
[[edit.models]]
base_url = "https://o.example/v1"
model = "gpt-image-a"
api_key = "sk-secret-a"

[[edit.models]]
base_url = "https://p.example/v1"
model = "gpt-image-b"
api_key = "sk-secret-b"
enabled = false
"""


@pytest.fixture
def config(isolated_home):
    path = isolated_home / "config.toml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


def test_editer_lists_and_switches_the_edit_models_without_keys(config, capsys) -> None:
    assert main(["--json", "editer", "show"]) == 0
    out = capsys.readouterr().out
    assert "sk-secret" not in out
    data = json.loads(out)["data"]
    assert [(m["model"], m["api"], m["edits"]) for m in data["models"]] == [
        ("gpt-image-a", "openai", "yes"), ("gpt-image-b", "openai", "no"),
    ]  # fmt: skip
    assert data["settings"] == "ok"
    assert [c["value"] for c in choices("edit-model")] == ["gpt-image-a", "gpt-image-b"]

    assert main(["editer", "use", "gpt-image-b"]) == 0
    text = config.read_text(encoding="utf-8")
    # Only the edit models moved; the comment and the image model stay.
    assert "# gpt-image for edits" in text and text.count("enabled = false") == 1
    assert main(["--json", "image", "show"]) == 0
    capsys.readouterr()
    assert main(["--json", "editer", "show"]) == 0
    data = json.loads(capsys.readouterr().out)["data"]
    assert [m["edits"] for m in data["models"]] == ["no", "yes"]


def test_edit_runs_only_in_pi(config, tmp_path, capsys, monkeypatch) -> None:
    # A person typing the command: stdin is a terminal, so there is no pi to
    # talk to, and the command says where it runs instead of waiting.
    monkeypatch.setattr(sys, "stdin", _tty())
    image = tmp_path / "figure.png"
    image.write_bytes(b"")
    with pytest.raises(SystemExit) as exit:
        main(["edit", str(image)])
    assert exit.value.code == 2
    assert "/figo-edit" in capsys.readouterr().err


def _tty() -> io.StringIO:
    """A stdin that answers ``isatty()`` like a terminal's."""

    class Tty(io.StringIO):
        def isatty(self) -> bool:
            return True

    return Tty()


def _edit_pack(home):
    from PIL import Image

    from figo.edit.pack import EditPack
    from figo.utils.images import encode_png

    image = home / "figure.png"
    image.write_bytes(encode_png(Image.new("RGB", (40, 20), "white")))
    return EditPack.create(image, home / "packs" / "edit")


def _poster_pack(home, name="20261216-poster", **meta):
    from figo.poster.pack import PosterPack

    pack = PosterPack.create(home / "packs" / "poster" / name, source={"kind": "pdf"})
    if meta:
        pack.update(**meta)
    return pack


def test_edit_and_poster_packs_have_their_own_pickers(isolated_home, capsys) -> None:
    edit = _edit_pack(isolated_home)
    poster = _poster_pack(isolated_home)
    _poster_pack(isolated_home, "20261216-done", fill={"passed": True})
    assert [c["value"] for c in choices("edit-pack")] == [str(edit.root)]
    assert [c["value"] for c in choices("poster-pack")] == [str(poster.root)]
    assert choices("edit-pack")[0]["description"] == "v0, 0 rounds"
    # Archived, an edit leaves its picker; its files stay.
    assert main(["--json", "archive", str(edit.root)]) == 0
    assert json.loads((edit.root / "edit.json").read_text())["archived"] is True
    assert choices("edit-pack") == []
    assert main(["--json", "archive", str(poster.root)]) == 0
    assert choices("poster-pack") == []


def test_edit_sends_its_progress_and_keeps_its_session(
    config, isolated_home, monkeypatch, capsys
) -> None:
    import figo.edit.pipeline as edit_flow
    from figo.planner import pi
    from tests.unit_tests.fake_planner import FakeBridge

    class Bridge(FakeBridge):
        def request(self, method, params):
            super().request(method, params)
            return {"session_file": "/sessions/edit.jsonl"} if method == "pack" else {}

    bridge = Bridge()
    monkeypatch.setattr(pi, "connect", lambda: bridge)
    monkeypatch.setattr(edit_flow, "run", lambda pack, **kw: {"pack": str(pack.root)})
    edit = _edit_pack(isolated_home)
    assert main(["edit", str(edit.root)]) == 0
    (opened,) = [params for method, params in bridge.requests if method == "pack"]
    assert opened["progress"]["status"] == "version 0"
    assert opened["progress"]["sessions"] == []
    meta = json.loads((edit.root / "edit.json").read_text())
    assert meta["pi_session"] == "/sessions/edit.jsonl"


def test_the_next_step_follows_the_kept_choice(
    config, isolated_home, monkeypatch, capsys
) -> None:
    import figo.edit.pipeline as edit_flow
    from figo.planner import pi
    from tests.unit_tests.fake_planner import FakeBridge

    bridge = FakeBridge()
    monkeypatch.setattr(pi, "connect", lambda: bridge)
    edit = _edit_pack(isolated_home)

    def reconstruct_fails(pack, **kw):
        pack.meta["mode"] = "svg"
        pack.save()
        return {"pack": str(pack.root), "svg_status": "failed"}

    monkeypatch.setattr(edit_flow, "run", reconstruct_fails)
    main(["edit", str(edit.root)])
    (summary,) = [p for m, p in bridge.requests if m == "summary"]
    assert summary["next"].endswith("goes on with the reconstruction")
