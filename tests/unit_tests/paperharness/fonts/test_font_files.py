"""The figure's text face: found, checked, cached, and embedded per pack."""

from __future__ import annotations

import hashlib
from pathlib import Path

import httpx
import pytest

from paperharness.fonts import files

REGULAR, BOLD = b"regular face", b"bold face"


@pytest.fixture
def faces(monkeypatch) -> None:
    """Two small stand-in faces with their hashes pinned, and no local TeX."""
    monkeypatch.setattr(files, "FACES", {
        400: ("a-regular.otf", hashlib.sha256(REGULAR).hexdigest()),
        700: ("a-bold.otf", hashlib.sha256(BOLD).hexdigest()),
    })  # fmt: skip
    monkeypatch.setattr(files, "_local_tex", lambda name: None)
    monkeypatch.setattr(files, "_to_truetype", lambda data: data)


def _ctan(served: dict[str, bytes], requests: list[str]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        name = str(request.url).removeprefix(files.CTAN)
        return (
            httpx.Response(200, content=served[name])
            if name in served
            else httpx.Response(404)
        )

    return httpx.MockTransport(handler)


def test_faces_download_once_and_are_checked(faces, tmp_path: Path) -> None:
    requests: list[str] = []
    transport = _ctan({"a-regular.otf": REGULAR, "a-bold.otf": BOLD}, requests)
    found = files.font_files(cache_dir=tmp_path, transport=transport)
    assert found[700].read_bytes() == BOLD and len(requests) == 2
    files.font_files(cache_dir=tmp_path, transport=transport)  # cached
    assert len(requests) == 2
    tampered = _ctan({"a-regular.otf": b"other", "a-bold.otf": BOLD}, [])
    with pytest.raises(RuntimeError, match="does not match"):
        files.font_files(cache_dir=tmp_path / "fresh", transport=tampered)


def test_the_local_tex_tree_comes_before_the_network(
    faces, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        files, "_local_tex", {"a-regular.otf": REGULAR, "a-bold.otf": BOLD}.get
    )
    offline = httpx.MockTransport(lambda request: pytest.fail("went online"))
    assert files.font_files(cache_dir=tmp_path, transport=offline)[400].is_file()


def test_a_pack_gets_its_own_copies_and_the_rules_point_at_them(
    faces, tmp_path: Path
) -> None:
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "a-regular.ttf").write_bytes(REGULAR)
    (cache / "a-bold.ttf").write_bytes(BOLD)
    files.install_fonts(tmp_path / "pack", cache_dir=cache)
    assert (tmp_path / "pack" / files.PACK_DIR / "a-bold.ttf").read_bytes() == BOLD
    css = files.font_face_css()
    assert f"url('{files.PACK_DIR}/a-bold.ttf')" in css and "font-weight:700" in css
