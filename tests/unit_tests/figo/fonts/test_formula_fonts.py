"""The formula fonts the full image installs: every face a font set names is
installed either by Debian's packages or by ``docker/formula-fonts.tsv``.

The image dropped ``texlive-fonts-extra`` (1.7 GB) for a pinned manifest of
the three families it supplied. A set that names a file nothing installs
would only fail when a paid run typesets its first formula; this test fails
first.
"""

from __future__ import annotations

import re
from dataclasses import fields
from pathlib import Path

from figo.fonts import FONT_SETS, FontSet

MANIFEST = Path(__file__).resolve().parents[4] / "docker" / "formula-fonts.tsv"

#: Faces Debian's packages install in the full image: fonts-lmodern (through
#: texlive-latex-base) for Latin Modern; tex-gyre and fonts-texgyre-math for
#: TeX Gyre Termes. Names without an extension are fontconfig families
#: (Liberation Sans from fonts-liberation, Latin Modern Math from fonts-lmodern).
APT_FACES = {
    "lmroman10-regular.otf", "lmroman10-bold.otf", "lmroman10-italic.otf",
    "lmroman10-bolditalic.otf", "latinmodern-math.otf",
    "texgyretermes-regular.otf", "texgyretermes-bold.otf", "texgyretermes-italic.otf",
    "texgyretermes-bolditalic.otf", "texgyretermes-math.otf",
}  # fmt: skip


def _rows() -> list[list[str]]:
    lines = MANIFEST.read_text(encoding="utf-8").splitlines()
    return [
        line.split("\t") for line in lines if line.strip() and not line.startswith("#")
    ]


def faces_of(font_set: FontSet) -> list[str]:
    """Every font the set names (its text, math, and letter faces)."""
    names = [
        getattr(font_set, f.name) for f in fields(font_set) if f.name.endswith("_font")
    ]
    return [name for name in names if name]


def test_the_manifest_pins_each_archive() -> None:
    rows = _rows()
    assert rows
    for row in rows:
        assert len(row) == 3, row
        url, sha, members = row
        assert url.startswith("https://") and re.fullmatch(r"[0-9a-f]{64}", sha)
        assert members.split()


def test_every_formula_face_is_installed_by_apt_or_the_manifest() -> None:
    members = {Path(m).name for row in _rows() for m in row[2].split()}
    for font_set in FONT_SETS.values():
        for face in faces_of(font_set):
            if face.endswith((".otf", ".ttf")) and face not in APT_FACES:
                assert face in members, f"{font_set.name}: {face}"
