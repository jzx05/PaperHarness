"""Card fill measured in the browser, and the poster's static lint."""

from __future__ import annotations

import base64
import io
from pathlib import Path

import pytest

from figo.poster.gate import fill_findings
from figo.poster.lint import lint_poster
from figo.poster.measure import canvas_px, print_poster, render_poster


def _block(height: int) -> str:
    """Ink of an exact height: an SVG counts as content, a bare div does not."""
    return f'<svg width="200" height="{height}" style="display:block"></svg>'


def _png(width: int, height: int) -> str:
    pytest.importorskip("PIL")
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (width, height), "red").save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def _poster(tmp_path: Path, cards: str) -> Path:
    html = f"""<!doctype html><html><head><style>
      @page {{ size: 4in 12in; margin: 0 }}
      body {{ margin: 0 }}
      .card {{ box-sizing: border-box; height: 400px; width: 300px; padding: 20px;
               overflow: visible; margin-bottom: 200px }}
      figure {{ margin: 0 }}
    </style></head><body>
    <div data-measure-role="poster"><div data-measure-role="column">{cards}</div></div>
    </body></html>"""
    path = tmp_path / "poster.html"
    path.write_text(html, encoding="utf-8")
    return path


def test_cards_are_judged_by_the_blank_space_under_their_ink(
    renderer, tmp_path
) -> None:
    # 400 px cards with 20 px padding: a 360 px padding box. No running text, so
    # a line is 1.45 x 16 px = 23.2 px, and FULL leaves at most that much blank.
    card = '<div class="card" data-measure-role="card" data-section="{}">{}</div>'
    path = _poster(tmp_path, "".join([
        card.format("full", _block(350)),  # 10 px blank
        card.format("empty", _block(100)),  # 260 px blank, over 30% of 360
        card.format("over", _block(460)),  # ink 80 px past the border
    ]))  # fmt: skip

    cards = {c.id: c for c in render_poster(renderer, path).cards}

    assert cards["full"].verdict == "FULL" and cards["full"].slack_px == pytest.approx(
        10
    )
    assert cards["empty"].verdict == "EMPTY"
    # To the middle of the band: leave half the allowed blank.
    assert cards["empty"].need_px == pytest.approx(260 - 23.2 / 2)
    assert cards["over"].verdict == "OVERFLOW"
    assert cards["over"].need_px == pytest.approx(-100 - 23.2 / 2)
    findings = fill_findings(list(cards.values()))
    assert any("card 'over' is OVERFLOW" in f and "cut 112 px" in f for f in findings)
    assert any("card 'empty' is EMPTY" in f and "add 248 px" in f for f in findings)
    assert not any("card 'full'" in f for f in findings)


def test_a_short_card_filled_to_its_last_line_is_full(renderer, tmp_path) -> None:
    # Ink to the bottom of the padding box of a 120 px card reaches only 0.83 of
    # its height (Reel's ratio): it is full all the same.
    card = (
        '<div class="card" data-measure-role="card" data-section="short" '
        'style="height:120px">' + _block(80) + "</div>"
    )
    short = render_poster(renderer, _poster(tmp_path, card)).cards[0]
    assert short.full_ratio == pytest.approx(100 / 120)
    assert short.verdict == "FULL"


def test_a_letterboxed_figure_counts_at_its_painted_size(renderer, tmp_path) -> None:
    # A 4:1 picture in a 260 x 300 box with object-fit: contain paints 260 x 65:
    # it fills the width of the 260 px padding box, so it passes; the same picture
    # in a 100 px wide box fills 38% and fails.
    img = '<figure><img src="{}" style="width:{}px;height:300px;object-fit:contain"></figure>'
    card = '<div class="card" data-measure-role="card" data-section="{}">{}{}</div>'
    picture = _png(400, 100)
    path = _poster(tmp_path, "".join([
        card.format("wide", img.format(picture, 260), _block(50)),
        card.format("narrow", img.format(picture, 100), _block(50)),
    ]))  # fmt: skip

    cards = {c.id: c for c in render_poster(renderer, path).cards}

    assert cards["wide"].figure["h"] == pytest.approx(65)
    assert cards["wide"].figure_fill == pytest.approx(1.0)
    assert cards["narrow"].figure_fill == pytest.approx(100 / 260)
    findings = fill_findings(list(cards.values()))
    assert any("card 'narrow''s figure" in f and "38.5%" in f for f in findings)
    assert not any("card 'wide''s figure" in f for f in findings)


def test_a_painted_block_in_the_bottom_padding_is_named(renderer, tmp_path) -> None:
    callout = '<div style="background:#eef;height:375px"></div>'  # 20 + 375 > 380
    card = (
        f'<div class="card" data-measure-role="card" data-section="c">{callout}</div>'
    )
    cards = render_poster(renderer, _poster(tmp_path, card)).cards
    assert (
        "card 'c' has a painted block 15 px into its bottom padding"
        in fill_findings(cards)
    )


def test_lint_names_markup_text_and_image_problems(tmp_path: Path) -> None:
    (tmp_path / "fig.png").write_bytes(b"")
    path = tmp_path / "poster.html"
    path.write_text(
        """<div data-measure-role="poster">
<div data-measure-role="card" data-section="method">
<p>We follow \\cite{vaswani} and set \\(x \\le 1\\).</p>
<img src="fig.png"><img src="figures/missing.png">
</div>
<div data-measure-role="card" data-section="method"><p>TODO results</p></div>
<script>const s = "\\\\cite{x}";</script>
</div>""",
        encoding="utf-8",
    )

    findings = lint_poster(path)

    assert (
        'no element has data-measure-role="column"; nothing can be measured' in findings
    )
    assert "line 6: card id 'method' repeats line 2" in findings
    assert any(f.startswith("line 3: leftover text '\\cite'") for f in findings)
    assert any(f.startswith("line 6: leftover text 'TODO'") for f in findings)
    assert "line 4: image 'figures/missing.png' does not exist" in findings
    assert len(findings) == 5


def test_the_canvas_comes_from_the_page_rule() -> None:
    assert canvas_px("<style>@page { size: 33.1in 46.8in; margin: 0; }</style>") == (
        3178,
        4493,
    )
    assert canvas_px("@page { size: 3178px 4494px }") == (3178, 4494)
    with pytest.raises(ValueError, match="@page"):
        canvas_px("<style>body { margin: 0 }</style>")


def test_the_page_is_laid_out_at_its_canvas_size(renderer, tmp_path) -> None:
    # A card 50vh tall is half the canvas, not half of some default window.
    card = (
        '<div data-measure-role="card" data-section="half" style="height:50vh"></div>'
    )
    measured = render_poster(renderer, _poster(tmp_path, card))
    assert measured.size == (384, 1152)
    assert measured.cards[0].card.h == pytest.approx(576)


def test_content_hidden_by_overflow_is_named(renderer, tmp_path) -> None:
    # A label box 40 px tall with 100 px of text in it shows 40 px of it.
    label = (
        '<div class="lbl" style="height:40px;overflow:hidden">' + _block(100) + "</div>"
    )
    card = f'<div class="card" data-measure-role="card" data-section="c">{label}</div>'
    findings = fill_findings(render_poster(renderer, _poster(tmp_path, card)).cards)
    assert "card 'c' hides 60 px of div.lbl (\"\") behind its overflow" in findings


def test_the_poster_prints_to_one_page_of_its_canvas(renderer, tmp_path) -> None:
    card = '<div class="card" data-measure-role="card" data-section="c"></div>'
    output = print_poster(renderer, _poster(tmp_path, card))
    assert output.error is None and output.canvas == (384, 1152)
    assert output.fits_canvas(), output.pages


def test_a_poster_taller_than_its_canvas_spills_onto_a_second_page(
    renderer, tmp_path
) -> None:
    # Reel's template: a 4494 px poster under a 46.8 in (4492.8 px) @page.
    path = tmp_path / "poster.html"
    path.write_text(
        "<style>@page { size: 4in 12in } body { margin: 0 }</style>"
        '<div style="height:1153px;background:#eee"></div>',
        encoding="utf-8",
    )
    output = print_poster(renderer, path)
    assert len(output.pages) == 2 and not output.fits_canvas()


def test_a_margin_past_a_clipping_box_hides_nothing(renderer, tmp_path) -> None:
    # The block's ink ends 10 px inside the 100 px box; only its margin passes it.
    inner = (
        '<svg width="50" height="90" style="display:block;margin-bottom:40px"></svg>'
    )
    box = f'<div class="lbl" style="height:100px;overflow:hidden">{inner}</div>'
    card = f'<div class="card" data-measure-role="card" data-section="c">{box}</div>'
    findings = fill_findings(render_poster(renderer, _poster(tmp_path, card)).cards)
    assert not any("hides" in f for f in findings)


def test_a_gap_stretched_inside_a_card_is_named(renderer, tmp_path) -> None:
    # No running text: a line is 23.2 px, so a blank band over 27.8 px (1.2 lines)
    # between two blocks reads as a spread card; 10 px does not.
    card = (
        '<div class="card" data-measure-role="card" data-section="{}" '
        'style="display:flex;flex-direction:column;row-gap:{}px">'
        + _block(50)
        + _block(50)
        + "</div>"
    )
    path = _poster(tmp_path, card.format("spread", 40) + card.format("tight", 10))
    cards = {c.id: c for c in render_poster(renderer, path).cards}
    assert [round(gap) for _, _, gap in cards["spread"].voids] == [40]
    assert cards["tight"].voids == []
    findings = fill_findings(list(cards.values()))
    assert any(
        f.startswith("card 'spread' has 40 px blank between <svg>") for f in findings
    )
    assert not any("card 'tight' has" in f for f in findings)


def test_a_tinted_tile_is_ink_and_the_card_itself_is_not(renderer, tmp_path) -> None:
    # A gradient tile reaching the padding box fills the card; the card's own
    # background does not make an empty card full.
    tile = (
        '<div style="height:360px;background-image:linear-gradient(#eee,#ddd)"></div>'
    )
    card = (
        '<div class="card" data-measure-role="card" data-section="{}" '
        'style="background:#f4f4f4">{}</div>'
    )
    path = _poster(tmp_path, card.format("tiled", tile) + card.format("bare", ""))
    cards = {c.id: c for c in render_poster(renderer, path).cards}
    assert cards["tiled"].verdict == "FULL" and cards[
        "tiled"
    ].slack_px == pytest.approx(0)
    assert cards["bare"].verdict == "EMPTY"
