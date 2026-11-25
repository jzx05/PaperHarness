"""The figure's text face: shipped in the checkout, copied into each pack."""

from __future__ import annotations

from pathlib import Path

import pytest

from figo.fonts import faces as files


@pytest.mark.parametrize("face", sorted(files.TEXT_FACES))
def test_every_face_installs_and_embeds(face: str, tmp_path: Path) -> None:
    files.install_fonts(tmp_path, face)
    catalog = files.TEXT_FACES[face]
    for weight, name in catalog.files.items():
        copy = tmp_path / files.PACK_DIR / name
        assert copy.read_bytes() == (files.FONTS_DIR / name).read_bytes()
        assert copy.read_bytes()[:4] == b"\x00\x01\x00\x00"  # TrueType, not CFF
        assert f"font-weight:{weight};src:url('{files.PACK_DIR}/{name}')" in (
            files.font_face_css(face)
        )
    assert f"font-family:'{catalog.family}'" in files.font_face_css(face)


@pytest.mark.parametrize("face", sorted(files.TEXT_FACES))
def test_every_face_renders_in_the_browser(face: str, tmp_path: Path, renderer) -> None:
    files.install_fonts(tmp_path, face)
    catalog = files.TEXT_FACES[face]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="60">'
        f"<defs><style>{files.font_face_css(face)}</style></defs>"
        '<rect width="200" height="60" fill="white"/>'
        f'<text x="10" y="40" font-family="{catalog.family}" font-size="30">Ag</text>'
        "</svg>"
    )
    output = renderer.render_svg(svg, base_dir=tmp_path)
    assert output.error is None and output.png


def test_a_pack_gets_its_own_copies_and_the_rules_point_at_them(tmp_path: Path) -> None:
    files.install_fonts(tmp_path)
    for weight, name in files.FACES.items():
        copy = tmp_path / files.PACK_DIR / name
        assert copy.read_bytes() == (files.FONTS_DIR / name).read_bytes()
        assert copy.read_bytes()[:4] == b"\x00\x01\x00\x00"  # TrueType, not CFF
        assert f"font-weight:{weight};src:url('{files.PACK_DIR}/{name}')" in (
            files.font_face_css()
        )
