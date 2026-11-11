"""Font sets and TeX-compiled formulas.

Compiling needs the system's XeLaTeX and dvisvgm, which are optional (without
them a figure simply has no formulas), so those tests skip when they are absent.
Every set is compiled: a set this machine cannot load must fail here, not in a
paid draw session.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from paperharness.cli.main import main
from paperharness.figure.pipeline import TEMPLATE
from paperharness.fonts import (
    DEFAULT_FONT,
    FONT_SETS,
    get_font_set,
    list_font_sets,
    render_formula,
)
from paperharness.fonts.texrender import font_preamble
from tests.unit_tests.helpers import GOOD, TOY_PAPER

needs_tex = pytest.mark.skipif(
    shutil.which("xelatex") is None or shutil.which("dvisvgm") is None,
    reason="needs XeLaTeX and dvisvgm (apt install texlive-xetex dvisvgm)",
)


def test_the_default_set_is_the_figures_own_face() -> None:
    font = get_font_set(None)
    assert font.name == DEFAULT_FONT == "liberation-sans" and font.style == "sans"
    # The blank canvas names the same family first, so labels and formulas share
    # one typeface, and sets no weight: regular is what the quick version's
    # text measures (stroke / cap height 0.13), bold would be 1.5 times that.
    root = TEMPLATE.read_text(encoding="utf-8").split(">", 1)[0]
    family = re.search(r'font-family="([^"]*)"', root).group(1)
    assert family.split(",")[0].strip() == font.text_font
    assert "font-weight" not in root


def test_an_unknown_set_names_the_choices() -> None:
    with pytest.raises(ValueError, match="liberation-sans"):
        get_font_set("comic-sans")


def test_sets_name_fonts_and_never_paths() -> None:
    """The Docker toolbox's absolute ``/opt/texlive`` paths are gone for good."""
    for font in list_font_sets():
        names = (
            font.text_font,
            font.math_font,
            font.bold_font,
            font.italic_font,
            font.bold_italic_font,
            font.letters_font,
            font.letters_italic_font,
        )
        assert all(name is None or "/" not in name for name in names), font.name


def test_a_sans_set_takes_its_letters_from_the_text_font() -> None:
    sans = font_preamble(get_font_set("liberation-sans"))
    assert r"\mathup/{Latin,latin,Greek,greek,num}}]{Liberation Sans}" in sans
    assert r"\mathit/{Latin,latin,Greek,greek}}]{Liberation Sans Italic}" in sans
    assert "range" not in font_preamble(get_font_set("stix-two"))


@needs_tex
@pytest.mark.parametrize("name", list(FONT_SETS))
def test_every_set_compiles_a_formula(name: str, tmp_path: Path) -> None:
    result = render_formula(
        r"\hat{y}_t + \mathcal{L}", font_set=name, cache_dir=tmp_path
    )
    assert result.error is None, result.error
    assert "<svg" in result.svg and result.bbox[2] > 0 and result.bbox[3] > 0


@needs_tex
def test_formulas_are_cached_by_how_they_were_compiled(tmp_path: Path) -> None:
    first = render_formula(r"\alpha+\beta", font_set="liberation-sans", cache_dir=tmp_path)
    assert first.error is None and len(list(tmp_path.glob("*.svg"))) == 1
    # Another set compiles separately; the same set reuses its file.
    render_formula(r"\alpha+\beta", font_set="stix-two", cache_dir=tmp_path)
    assert len(list(tmp_path.glob("*.svg"))) == 2
    again = render_formula(r"\alpha+\beta", font_set="liberation-sans", cache_dir=tmp_path)
    assert again.svg == first.svg and len(list(tmp_path.glob("*.svg"))) == 2


@needs_tex
def test_a_bad_formula_is_an_error_not_an_exception(tmp_path: Path) -> None:
    result = render_formula(r"\frac{", font_set=None, cache_dir=tmp_path)
    assert result.svg == "" and "XeLaTeX" in (result.error or "")


@needs_tex
def test_the_formula_tool_uses_the_packs_font_set(make_pack, figure_toolkit) -> None:
    default = figure_toolkit(GOOD, pack=make_pack()).execute_tool(
        "render_formula", {"latex": r"\hat{y}"}
    )
    assert "error" not in default.data, default.data
    assert default.data["font"] == "liberation-sans" and "<svg" in default.data["svg"]
    chosen = figure_toolkit(GOOD, pack=make_pack(font="latin-modern")).execute_tool(
        "render_formula", {"latex": r"\hat{y}"}
    )
    assert "error" not in chosen.data, chosen.data
    assert chosen.data["font"] == "latin-modern"


def test_a_font_typo_is_a_usage_error_before_any_paid_session(
    isolated_home: Path,
) -> None:
    with pytest.raises(SystemExit) as exited:
        main(["new", str(TOY_PAPER), "--no-ask", "--font", "comic-sans"])
    assert exited.value.code == 2
    # The same typo in config.toml fails just as early.
    isolated_home.mkdir(parents=True, exist_ok=True)
    (isolated_home / "config.toml").write_text('[font]\nset = "comic-sans"\n', encoding="utf-8")
    with pytest.raises(SystemExit) as exited:
        main(["new", str(TOY_PAPER), "--no-ask"])
    assert exited.value.code == 2
