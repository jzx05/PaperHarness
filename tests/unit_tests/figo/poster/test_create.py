"""A new poster run from a paper, the committed template, and settled content."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pymupdf = pytest.importorskip("pymupdf")

from figo.poster.compile import card_ids, compose  # noqa: E402
from figo.poster.create import TEMPLATES, create_run  # noqa: E402

PAGE = (TEMPLATES / "portrait" / "template.html").read_text(encoding="utf-8")
HEADER = {k: k.title() for k in re.findall(r"\{\{([A-Z_]+)\}\}", PAGE)}


def _paper(path: Path) -> Path:
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 60), "Pointers replace most searches.", fontsize=10)
    page.draw_rect(pymupdf.Rect(150, 100, 250, 160), color=(0, 0, 1))
    page.draw_rect(pymupdf.Rect(300, 100, 400, 160), color=(0, 0, 1))
    page.insert_text((72, 200), "Figure 1: Two boxes.", fontsize=10)
    out = path / "paper.pdf"
    doc.save(out)
    return out


def _make(tmp_path: Path, **change):
    args = {
        "pdf": _paper(tmp_path),
        "template": "portrait",
        "header": {**HEADER, "METHOD_FIGURE": "figures/fig1.png"},
        "fragments": {card: "<p>Start.</p>" for card in card_ids(PAGE)},
        "spec": {"sections": []},
    }
    return create_run(tmp_path / "run", **{**args, **change})


def test_a_run_gets_its_paper_figures_fonts_and_filled_header(tmp_path: Path) -> None:
    run = _make(tmp_path)

    assert (run.figures / "fig1.png").is_file()
    assert "Pointers replace most searches." in (run.root / "paper.md").read_text()
    assert sorted(p.name for p in (run.root / "assets" / "fonts").iterdir()) == [
        "texgyretermes-bold.ttf",
        "texgyretermes-regular.ttf",
    ]
    assert not re.findall(r"\{\{[A-Z_]+\}\}", run.template)
    assert 'src="figures/fig1.png"' in run.template
    page, rejected = compose(run.template, run.fragments(), run.levers(), run.figures)
    assert not rejected and "{{CARD:" not in page


def test_a_header_or_figure_that_does_not_fit_the_template_is_refused(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="the header lacks TITLE"):
        _make(tmp_path, header={k: v for k, v in HEADER.items() if k != "TITLE"})
    with pytest.raises(ValueError, match="fig9.png was not cropped"):
        _make(tmp_path, header={**HEADER, "METHOD_FIGURE": "figures/fig9.png"})
    assert not (tmp_path / "run").exists()
