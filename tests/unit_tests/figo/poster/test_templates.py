"""The poster template parts compose into one page, part by part."""

from __future__ import annotations

import re

import pytest

from figo.fonts.faces import FONTS_DIR
from figo.poster import templates
from figo.poster.limits import FIGURE_MIN_FILL

HOOKS = ("{{STYLE_CSS}}", "{{HEADER}}", "{{SCAN_SECTION}}")


def _page(
    *,
    layout: str = "portrait-full",
    style: str = "solid",
    titlebar: str = "pv1",
    theme: str = "slate",
    scan: str | None = None,
) -> str:
    return templates.page(
        layout=layout, style=style, titlebar=titlebar, theme=theme, scan=scan
    )


def test_every_layout_composes_with_its_defaults() -> None:
    for layout in templates.LAYOUTS:
        orientation = templates.orientation_of(layout)
        page = _page(
            layout=layout,
            titlebar=templates.TITLEBARS[orientation][0],
            scan="aside" if orientation == "landscape" else None,
        )
        assert not any(hook in page for hook in HOOKS), layout
        assert "{{CARD:" in page, layout


def test_every_style_and_theme_composes_in_both_orientations() -> None:
    for orientation, layout, titlebar in (
        ("portrait", "portrait-full", "pv1"),
        ("landscape", "landscape-half", "v1"),
    ):
        for style in templates.styles(orientation):
            for theme in templates.THEMES:
                page = _page(
                    layout=layout,
                    style=style,
                    titlebar=titlebar,
                    theme=theme,
                    scan="aside" if orientation == "landscape" else None,
                )
                accent, accent_soft = templates.THEMES[theme]
                assert f"--accent: {accent}" in page, (style, theme)
                assert f"--accent-soft: {accent_soft}" in page, (style, theme)


def test_a_layout_keeps_its_cards_and_measure_hooks() -> None:
    page = _page()
    # One slot per card, the Method hero's bullets being their own card.
    assert set(re.findall(r"\{\{CARD:([a-z-]+)\}\}", page)) == {
        "problem",
        "motivation",
        "method",
        "key-result",
        "ablation-study",
        "headline-numbers",
        "takeaway",
    }
    assert page.count('data-measure-role="card"') == 7
    assert "{{FIG_MIN_RATIO}}" not in page
    assert f"const FIG_MIN_RATIO = {FIGURE_MIN_FILL:g};" in page


def test_every_page_sets_its_text_in_one_roman_serif_face() -> None:
    """The method figure's face, for every word and every glyph: Reel's Arial,
    Inter webfont, math, and code stacks were all replaced at the port."""
    for layout in templates.LAYOUTS:
        orientation = templates.orientation_of(layout)
        page = _page(
            layout=layout,
            titlebar=templates.TITLEBARS[orientation][0],
            scan="aside" if orientation == "landscape" else None,
        )
        families = {
            " ".join(family.split())
            for family in re.findall(r"font-family:\s*([^;}]*)", page)
            if "PH Termes" not in family
        }
        assert families <= {"var(--font-sans)", "inherit"}, (layout, families)
        faces = set(re.findall(r"@font-face\s*\{[^}]*font-family:\s*'([^']+)'", page))
        assert faces == {"PH Termes"}, (layout, faces)
        for name in re.findall(r"url\('assets/fonts/([^']+)'\)", page):
            assert (FONTS_DIR / name).is_file(), (layout, name)


def test_the_landscape_page_carries_its_scan_block() -> None:
    page = _page(layout="landscape-full", titlebar="v1", scan="hero")
    assert "{{QR_PAPER}}" in page
    with pytest.raises(ValueError, match="no scan block"):
        _page(layout="portrait-full", scan="hero")


def test_a_part_from_the_other_orientation_is_refused() -> None:
    with pytest.raises(ValueError, match="no titlebar 'v1' for portrait"):
        _page(titlebar="v1")
    with pytest.raises(ValueError, match="no titlebar 'pv1' for landscape"):
        _page(layout="landscape-full", titlebar="pv1", scan="aside")
    with pytest.raises(ValueError, match="no layout 'portrait-wide'"):
        _page(layout="portrait-wide")
    with pytest.raises(ValueError, match="no style 'underline' for portrait"):
        _page(style="underline")
    with pytest.raises(ValueError, match="no theme 'pink'"):
        _page(theme="pink")
    with pytest.raises(ValueError, match="no scan block 'nope'"):
        _page(layout="landscape-full", titlebar="v1", scan="nope")


def test_every_part_opens_and_closes_its_comments_and_divs() -> None:
    """A comment cut at either end shows its tail as text or hides the markup
    after it (the port once lost the 3col's Takeaway and its figure fitter
    that way); an unclosed div nests every later band inside it."""
    for path in sorted(templates.PARTS.rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        depth = 0
        for mark in re.findall(r"<!--|-->", text):
            depth += 1 if mark == "<!--" else -1
            assert depth in (0, 1), path
        assert depth == 0, path
        live = re.sub(r"<!--[\s\S]*?-->", "", text)
        assert live.count("<div") == live.count("</div>"), path


def test_every_layout_ends_with_its_takeaway() -> None:
    for layout in templates.LAYOUTS:
        orientation = templates.orientation_of(layout)
        page = _page(
            layout=layout,
            titlebar=templates.TITLEBARS[orientation][0],
            scan="aside" if orientation == "landscape" else None,
        )
        assert re.findall(r"\{\{CARD:([a-z-]+)\}\}", page)[-1] == "takeaway", layout


def test_every_layout_declares_the_canvas_it_draws_in_whole_pixels() -> None:
    # A 46.8 in @page is 4492.8 px; a poster box of 4494 px then spills onto a
    # second PDF page. The page rule and the poster's own box must agree exactly.
    from figo.poster.measure import canvas_px

    for layout in templates.LAYOUTS:
        orientation = templates.orientation_of(layout)
        page = _page(
            layout=layout,
            titlebar=templates.TITLEBARS[orientation][0],
            scan="aside" if orientation == "landscape" else None,
        )
        width, height = canvas_px(page)
        for rule in re.findall(r"@page\s*\{[^}]*\}", page):
            assert f"size: {width}px {height}px" in rule, (layout, rule)
        drawn = re.search(r"CANVAS_W = (\d+), CANVAS_H = (\d+)", page)
        assert drawn and (int(drawn[1]), int(drawn[2])) == (width, height), layout
