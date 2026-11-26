"""`figo view`: render the current figure.svg without a model or a gate."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from figo.cli.main import main


class _Renderer:
    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def render_svg(self, source: str, *, base_dir: Path, scale: float):
        assert source.startswith("<svg")
        assert base_dir.is_dir()
        assert scale == 2.0
        return SimpleNamespace(png=b"png-bytes", error=None)


def test_view_renders_the_current_source(
    isolated_home, make_pack, monkeypatch, capsys
) -> None:
    pack = make_pack()
    pack.source_path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>',
        encoding="utf-8",
    )
    monkeypatch.setattr("figo.canvas.render.open_renderer", lambda: _Renderer())
    assert main(["--json", "view", str(pack.root)]) == 0
    shown = json.loads(capsys.readouterr().out)
    view = Path(shown["data"]["view"])
    assert view.read_bytes() == b"png-bytes"
    assert shown["images"] == [str(view)]
