"""The figure's text face: shipped in the checkout, copied into each pack."""

from __future__ import annotations

from pathlib import Path

from figo.fonts import faces as files


def test_a_pack_gets_its_own_copies_and_the_rules_point_at_them(tmp_path: Path) -> None:
    files.install_fonts(tmp_path)
    for weight, name in files.FACES.items():
        copy = tmp_path / files.PACK_DIR / name
        assert copy.read_bytes() == (files.FONTS_DIR / name).read_bytes()
        assert copy.read_bytes()[:4] == b"\x00\x01\x00\x00"  # TrueType, not CFF
        assert f"font-weight:{weight};src:url('{files.PACK_DIR}/{name}')" in (
            files.font_face_css()
        )
