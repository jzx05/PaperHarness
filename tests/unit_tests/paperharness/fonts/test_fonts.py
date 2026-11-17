"""Font sets and TeX-compiled formulas.

Compiling needs the system's XeLaTeX and dvisvgm, which are optional (without
them a figure simply has no formulas), so those tests skip when they are absent.
Every set is compiled: a set this machine cannot load must fail here, not in a
paid draw session.
"""

from __future__ import annotations

import json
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
from paperharness.fonts.files import FACES, FAMILY, FONT_FAMILY
from paperharness.fonts.texrender import font_preamble
from tests.unit_tests.helpers import GOOD, TOY_PAPER

needs_tex = pytest.mark.skipif(
    shutil.which("xelatex") is None or shutil.which("dvisvgm") is None,
    reason="needs XeLaTeX and dvisvgm (apt install texlive-xetex dvisvgm)",
)

SVG, XLINK = "http://www.w3.org/2000/svg", "http://www.w3.org/1999/xlink"


def test_the_default_set_is_the_figures_own_face() -> None:
    font = get_font_set(None)
    assert font.name == DEFAULT_FONT == "tex-gyre-termes" and font.style == "serif"
    # The blank canvas draws in Termes too, embedded from the pack, so labels
    # and formulas share one typeface; the weight is set per text, not here.
    root = TEMPLATE.read_text(encoding="utf-8").split(">", 1)[0]
    assert 'font-family="{{font_family}}"' in root and "font-weight" not in root
    assert FONT_FAMILY.startswith(FAMILY) and "TeX Gyre Termes" in FONT_FAMILY
    # The labels' faces are the formula set's own, as TrueType.
    assert {Path(name).stem for name in FACES.values()} == {
        Path(font.text_font).stem,
        Path(font.bold_font).stem,
    }


def test_an_unknown_set_names_the_choices() -> None:
    with pytest.raises(ValueError, match="tex-gyre-termes"):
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
    first = render_formula(
        r"\alpha+\beta", font_set="liberation-sans", cache_dir=tmp_path
    )
    assert first.error is None and len(list(tmp_path.glob("*.svg"))) == 1
    # Another set compiles separately; the same set reuses its file.
    render_formula(r"\alpha+\beta", font_set="stix-two", cache_dir=tmp_path)
    assert len(list(tmp_path.glob("*.svg"))) == 2
    again = render_formula(
        r"\alpha+\beta", font_set="liberation-sans", cache_dir=tmp_path
    )
    assert again.svg == first.svg and len(list(tmp_path.glob("*.svg"))) == 2


@needs_tex
def test_a_bad_formula_is_an_error_not_an_exception(tmp_path: Path) -> None:
    result = render_formula(r"\frac{", font_set=None, cache_dir=tmp_path)
    assert result.svg == "" and "XeLaTeX" in (result.error or "")


@needs_tex
def test_formulas_are_placed_into_the_figure_by_the_tool(
    make_pack, figure_toolkit
) -> None:
    toolkit = figure_toolkit(GOOD, pack=make_pack())
    hat = {"latex": r"\hat{y}", "into": "node-a", "font_size": 24, "x": 10, "y": 20}
    placed = toolkit.execute_tool("place_formulas", {"formulas": [hat]})
    assert not placed.is_error, placed.data
    assert placed.data["font"] == "tex-gyre-termes"
    assert placed.data["placed"][0]["width"] > 0
    source = toolkit.pack.read_source()
    assert source.count('ph-formula="\\hat{y}"') == 1
    # Placing it again in the same element moves it instead of adding a copy.
    toolkit.execute_tool("place_formulas", {"formulas": [{**hat, "x": 30}]})
    source = toolkit.pack.read_source()
    assert source.count('ph-formula="\\hat{y}"') == 1 and 'x="30"' in source
    # Several formulas compile side by side; spacing variants share one compile.
    many = [
        {**hat, "latex": latex, "into": into}
        for latex, into in (
            (r"x_{1}", "node-a"),
            (r"x_{ 1 }", "node-b"),
            (r"\tau", "node-b"),
        )
    ]
    placed = toolkit.execute_tool("place_formulas", {"formulas": many})
    assert not placed.is_error and len(placed.data["placed"]) == 3
    # One bad entry places nothing.
    bad = {**hat, "latex": "x_1", "into": "node-missing"}
    refused = toolkit.execute_tool("place_formulas", {"formulas": [hat, bad]})
    assert refused.is_error and "node-missing" in json.dumps(refused.data)
    assert "x_1" not in toolkit.pack.read_source()
    chosen = figure_toolkit(GOOD, pack=make_pack(font="latin-modern")).execute_tool(
        "place_formulas", {"formulas": [hat]}
    )
    assert chosen.data["font"] == "latin-modern"


def test_a_font_typo_is_a_usage_error_before_any_paid_session(
    isolated_home: Path,
) -> None:
    with pytest.raises(SystemExit) as exited:
        main(["new", str(TOY_PAPER), "--no-ask", "--font", "comic-sans"])
    assert exited.value.code == 2
    # The same typo in config.toml fails just as early.
    isolated_home.mkdir(parents=True, exist_ok=True)
    (isolated_home / "config.toml").write_text(
        '[font]\nset = "comic-sans"\n', encoding="utf-8"
    )
    with pytest.raises(SystemExit) as exited:
        main(["new", str(TOY_PAPER), "--no-ask"])
    assert exited.value.code == 2


def test_the_spec_session_is_told_how_to_write_formulas(make_pack) -> None:
    """Formulas are decided in the spec session, so that is where the format is taught.

    The drawing prompt alone was not enough: by then the labels are frozen. The
    image model gets plain symbols, since it cannot typeset LaTeX.
    """
    from paperharness.figure.prompts import SPEC_EXAMPLE, spec_prompts
    from paperharness.figure.spec import FigureSpec

    pack = make_pack()
    system, _ = spec_prompts(pack, pack.paper())
    assert "Math in a label" in system and "inline LaTeX" in system
    assert "plain Unicode symbols" in system
    assert any("$" in item["label"] for item in SPEC_EXAMPLE["components"])
    FigureSpec.model_validate(SPEC_EXAMPLE)


# ---------------------------------------------------------------------------
# The formula gate: every ``$...$`` of the spec must be typeset and embedded
# ---------------------------------------------------------------------------


def _formula_spec():
    from tests.unit_tests.helpers import spec_data

    return spec_data(
        components=[
            {"id": "node-a", "label": "Latent $z_t$", "ref": "s1"},
            {"id": "node-b", "label": "Plan $\\hat{a}_t$", "ref": "s1"},
        ]
    )


def _node(node_id: str, body: str = "") -> str:
    return f'<g id="{node_id}" ph-role="node"><rect width="10" height="10"/>{body}</g>'


def _fragment(latex: str, tmp_path: Path) -> str:
    from paperharness.fonts import place_formula

    result = render_formula(latex, font_set=None, cache_dir=tmp_path)
    assert result.error is None, result.error
    return place_formula(result, latex=latex, font_size=20)[0]


@needs_tex
def test_a_typeset_formula_in_its_node_passes_and_an_imitation_fails(tmp_path) -> None:
    from paperharness.figure.gate import formula_findings
    from paperharness.figure.spec import FigureSpec

    spec = FigureSpec.model_validate(_formula_spec())

    def wrap(inner: str) -> str:
        return f'<svg xmlns="{SVG}" xmlns:xlink="{XLINK}">{inner}</svg>'

    good = wrap(
        _node("node-a", _fragment("z_t", tmp_path))
        + _node("node-b", _fragment(r"\hat{a}_t", tmp_path))
    )
    assert formula_findings(spec, good, None) == []

    # <text> and <tspan> imitations look right and are not the formula.
    imitation = wrap(
        _node("node-a", '<text>z<tspan baseline-shift="sub">t</tspan></text>')
        + _node("node-b", _fragment(r"\hat{a}_t", tmp_path))
    )
    findings = formula_findings(spec, imitation, None)
    assert len(findings) == 1 and findings[0].ids == ("node-a",)
    assert "z_t" in findings[0].message and "not typeset" in findings[0].message

    # The right formula in the wrong node does not count for the other one.
    swapped = wrap(
        _node("node-a", _fragment(r"\hat{a}_t", tmp_path))
        + _node("node-b", _fragment("z_t", tmp_path))
    )
    assert len(formula_findings(spec, swapped, None)) == 2


@needs_tex
def test_whitespace_in_the_latex_does_not_change_the_formula(tmp_path) -> None:
    from paperharness.fonts import formula_key

    assert formula_key(r"s_t  -  \tau", None) == formula_key(r"s_t - \tau", None)
    assert formula_key(r"s_t - \tau", None) != formula_key(r"s_t + \tau", None)
    assert formula_key("x", "liberation-sans") != formula_key("x", "stix-two")


@needs_tex
def test_a_relation_label_formula_may_sit_anywhere(tmp_path) -> None:
    from paperharness.figure.gate import formula_findings
    from paperharness.figure.spec import FigureSpec
    from tests.unit_tests.helpers import spec_data

    spec = FigureSpec.model_validate(
        spec_data(
            relations=[
                {
                    "source": "node-a",
                    "target": "node-b",
                    "label": "$\\tau$",
                    "ref": "s1",
                }
            ]
        )
    )

    def wrap(inner: str) -> str:
        return f'<svg xmlns="{SVG}" xmlns:xlink="{XLINK}">{inner}</svg>'

    without = wrap(_node("node-a") + _node("node-b"))
    with_it = wrap(_node("node-a") + _node("node-b") + _fragment(r"\tau", tmp_path))
    assert len(formula_findings(spec, without, None)) == 1
    assert formula_findings(spec, with_it, None) == []


@needs_tex
def test_two_fragments_in_one_svg_share_no_ids(tmp_path) -> None:
    import re

    ids = lambda text: set(re.findall(r"""(?<![\w:-])id=['"]([^'"]+)""", text))  # noqa: E731
    first, second = _fragment("z_t", tmp_path), _fragment(r"\hat{a}_t", tmp_path)
    assert not ids(first) & ids(second)
    # Every reference stays inside its own fragment.
    for fragment in (first, second):
        assert set(re.findall(r"href=['\"]#([^'\"]+)", fragment)) <= ids(fragment)


def test_the_gate_asks_for_nothing_a_machine_cannot_draw(monkeypatch) -> None:
    """Without XeLaTeX the spec may not require formulas, and the gate does not either."""
    from paperharness.figure import gate, spec_toolkit
    from paperharness.figure.spec import FigureSpec

    monkeypatch.setattr(gate, "tex_available", lambda: False)
    spec = FigureSpec.model_validate(_formula_spec())
    assert (
        gate.formula_findings(spec, "<svg xmlns='http://www.w3.org/2000/svg'/>", None)
        == []
    )

    monkeypatch.setattr(spec_toolkit, "tex_available", lambda: False)
    problems = spec_toolkit.SpecToolkit._formula_problems(object(), spec)
    assert (
        len(problems) == 1 and "node-a" in problems[0] and "plain text" in problems[0]
    )
    assert (
        spec_toolkit.SpecToolkit._formula_problems(
            object(),
            FigureSpec.model_validate(
                __import__(
                    "tests.unit_tests.helpers", fromlist=["spec_data"]
                ).spec_data()
            ),
        )
        == []
    )


def test_the_formula_prompt_follows_what_the_spec_contains(make_pack) -> None:
    from paperharness.figure.prompts import draw_prompts
    from paperharness.figure.spec import FigureSpec
    from tests.unit_tests.helpers import spec_data

    pack = make_pack()
    plain = FigureSpec.model_validate(spec_data())
    with_math = FigureSpec.model_validate(_formula_spec())
    args = {
        "canvas": (1200, 480),
        "guides_dir": "guides",
        "blueprint_size": (2400, 960),
    }
    assert "Formulas:" not in draw_prompts(pack, plain, **args)[0]
    text = draw_prompts(pack, with_math, **args)[0]
    assert (
        "Formulas: the labels of node-a, node-b" in text and "`place_formulas`" in text
    )
    # The spec session is told not to write formulas on a machine that cannot typeset them.
    from paperharness.figure.prompts import spec_prompts

    assert "Math in a label" in spec_prompts(pack, pack.paper())[0]
    assert "Math in a label" not in spec_prompts(pack, pack.paper(), formulas=False)[0]
    assert (
        "plain Unicode symbols"
        not in spec_prompts(pack, pack.paper(), formulas=False)[0]
    )


@needs_tex
@pytest.mark.parametrize(
    "latex",
    [r"\hat{a}_t", "z_t", r"\mathcal{L}_{\text{critic}}", r"\delta_t = s_t - \tau"],
)
def test_a_placed_fragment_is_well_formed_svg(latex: str, tmp_path: Path) -> None:
    """Regression: the fragment once kept dvisvgm's XML declaration and root tag.

    The first ``>`` of a dvisvgm file ends its XML declaration, not its ``<svg>``
    tag, so slicing after it left ``<svg><svg>...</svg></svg>`` and a figure
    that pasted the fragment could not be parsed at all.
    """
    from xml.etree import ElementTree

    fragment = _fragment(latex, tmp_path)
    assert "<?xml" not in fragment and "<!--" not in fragment
    root = ElementTree.fromstring(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">{fragment}</svg>'
    )
    nested = [
        item for item in root.iter() if item.tag.endswith("}svg") and item is not root
    ]
    assert len(nested) == 1
    assert nested[0].get("ph-formula") == latex
    assert float(nested[0].get("width")) > 0 and float(nested[0].get("height")) > 0


@needs_tex
def test_a_fragment_scales_with_the_text_beside_it(tmp_path: Path) -> None:
    from paperharness.fonts import place_formula

    result = render_formula("x", font_set=None, cache_dir=tmp_path)
    _, small_w, small_h = place_formula(result, latex="x", font_size=12)
    _, large_w, large_h = place_formula(result, latex="x", font_size=24)
    assert large_w == pytest.approx(2 * small_w, rel=1e-3)
    assert large_h == pytest.approx(2 * small_h, rel=1e-3)


@needs_tex
def test_a_figure_that_cannot_be_read_is_not_silently_passed() -> None:
    from paperharness.figure.gate import formula_findings
    from paperharness.figure.spec import FigureSpec

    spec = FigureSpec.model_validate(_formula_spec())
    findings = formula_findings(spec, "<svg><g></svg>", None)
    assert len(findings) == 1 and "cannot be read as XML" in findings[0].message
    # Nothing to check when the spec has no formulas, readable or not.
    from tests.unit_tests.helpers import spec_data

    assert (
        formula_findings(FigureSpec.model_validate(spec_data()), "<svg><g></svg>", None)
        == []
    )


# ---------------------------------------------------------------------------
# A formula that cannot compile must not be frozen into the spec
# ---------------------------------------------------------------------------


@needs_tex
def test_submit_spec_refuses_a_formula_that_does_not_compile(make_pack) -> None:
    """Regression: a frozen formula nobody can typeset left the gate unpassable.

    The spec is read-only after ``submit_spec``, and the gate requires each of
    its formulas to be typeset, so the only moment to catch ``\\unknown`` is
    before the freeze.
    """
    import json

    from paperharness.figure.spec_toolkit import SpecToolkit
    from tests.unit_tests.helpers import spec_data

    pack = make_pack()
    toolkit = SpecToolkit(pack=pack, paper=pack.paper())

    def submit(label: str) -> dict:
        data = spec_data(
            components=[{"id": "node-a", "label": label, "ref": "s1"}], relations=[]
        )
        toolkit.execute_tool(
            "write_text_file",
            {"path": "figure_spec.json", "content": json.dumps(data)},
        )
        return toolkit.execute_tool("submit_spec", {}).data

    refused = submit(r"Loss $\unknown{x}$")
    assert refused["error"]["code"] == "invalid_spec" and not pack.spec_frozen
    assert (
        "node-a" in refused["error"]["message"]
        and "does not compile" in refused["error"]["message"]
    )
    assert "Undefined control sequence" in refused["error"]["message"]

    # A corrected label freezes, and its formula is already cached for the drawing session.
    assert submit(r"Loss $\mathcal{L}$")["frozen"] is True
    assert list((pack.root / "assets" / "tex").glob("*.svg"))


@needs_tex
@pytest.mark.parametrize(
    "latex",
    [
        r"\bm{x}_t + \bm{\mu}",
        r"\mathbbm{1}[y=k]",
        r"\mathds{R}",
        r"\textcolor{blue}{x} + y",
        r"\mathbf{W}x + \boldsymbol{\mu}",
        r"\operatorname{softmax}(z)_i",
    ],
)
def test_commands_papers_take_from_packages_compile(latex: str, tmp_path: Path) -> None:
    """``bm``, ``bbm``, ``dsfont`` and ``xcolor`` are not loaded by the formula document."""
    result = render_formula(latex, font_set=None, cache_dir=tmp_path)
    assert result.error is None, result.error


def test_bold_letters_of_the_sans_set_come_from_its_own_bold_faces() -> None:
    preamble = font_preamble(get_font_set("liberation-sans"))
    assert (
        r"\mathbfup/{Latin,latin,Greek,greek,num}}]{Liberation Sans Bold}" in preamble
    )
    assert (
        r"\mathbfit/{Latin,latin,Greek,greek}}]{Liberation Sans Bold Italic}"
        in preamble
    )
