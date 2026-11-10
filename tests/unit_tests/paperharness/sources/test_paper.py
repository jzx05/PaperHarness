"""Inputs: PDF extraction with masking, ideas, and the pack built from them."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from paperharness.figure.pipeline import create_pack
from paperharness.pack import FigureOptions, Pack
from paperharness.sources.paper import Mask, load_idea, split_markdown
from tests.unit_tests.helpers import TOY_PAPER, make_pdf

PAGES = [
    "Gated Fusion for Toy Graphs\n\n1 Introduction\n\nWe fuse two branches.",
    "2 Method\n\nThe encoder feeds a gate.\n\nSECRET FIGURE TEXT\n\nFigure 1: Overview.",
]


def test_an_idea_is_split_into_sections_with_stable_ids(make_pack) -> None:
    pack = make_pack()
    paper = pack.paper()
    assert (
        paper.title
        == load_idea(TOY_PAPER).title
        == "TinyLoop: A Toy Planner–Critic Pipeline"
    )
    assert paper.pages == 0
    assert paper.outline() == load_idea(TOY_PAPER).outline()
    # The Markdown view labels each heading with the IDs the paper tools use.
    markdown = pack.paper_path.read_text(encoding="utf-8")
    labels = re.findall(r"^#+ \[(\w+)\] ", markdown, flags=re.MULTILINE)
    assert labels == [section["id"] for section in paper.outline()]


def test_markdown_headings_in_code_fences_are_ignored() -> None:
    paper = split_markdown(
        "# T\n\n```\n# not a heading\n```\n## **3 Method**\nx", title="t"
    )
    assert [s.title for s in paper.sections] == ["T", "3 Method"]


def test_a_pdf_is_extracted_into_sections_and_page_images(tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "paper.pdf", PAGES)
    pack = create_pack(pdf, options=FigureOptions(draft=False), root=tmp_path / "pack")
    paper = pack.paper()
    assert paper.pages == 2
    assert sorted(p.name for p in pack.pages_dir.iterdir()) == ["p1.png", "p2.png"]
    assert "SECRET FIGURE TEXT" in pack.paper_path.read_text(encoding="utf-8")
    assert pack.pdf_path.is_file() and pack.meta["inputs"]["kind"] == "pdf"


def test_a_mask_removes_the_region_everywhere_the_agent_looks(tmp_path: Path) -> None:
    import pymupdf

    pdf = make_pdf(tmp_path / "paper.pdf", PAGES)
    with pymupdf.open(pdf) as document:
        hits = document[1].search_for("SECRET FIGURE TEXT")
        rect = document[1].rect
    box = hits[0]
    mask = Mask(
        2,
        (
            box.x0 / rect.width - 0.01,
            box.y0 / rect.height - 0.01,
            box.x1 / rect.width + 0.01,
            box.y1 / rect.height + 0.01,
        ),
    )
    pack = create_pack(
        pdf, options=FigureOptions(draft=False), mask=mask, root=tmp_path / "pack"
    )
    assert "SECRET" not in pack.paper_path.read_text(encoding="utf-8")
    assert "The encoder feeds a gate." in pack.paper_path.read_text(encoding="utf-8")
    with pymupdf.open(pack.pdf_path) as redacted:
        assert "SECRET" not in redacted[1].get_text()
    assert pack.meta["inputs"]["mask"] == {"page": 2, "box": list(mask.box)}


def test_masks_are_parsed_strictly() -> None:
    assert Mask.parse("5:0.17,0.11,0.80,0.29") == Mask(5, (0.17, 0.11, 0.80, 0.29))
    for text in ("5:0.9,0.1,0.2,0.3", "0.1,0.1,0.2,0.2", "2:0,0,1"):
        with pytest.raises(ValueError):
            Mask.parse(text)


def test_inputs_that_do_not_fit_together_are_refused(tmp_path: Path) -> None:
    options = FigureOptions(draft=False)
    notes = tmp_path / "notes.docx"
    notes.write_bytes(b"x")
    with pytest.raises(ValueError, match="PDF"):
        create_pack(notes, options=options)
    with pytest.raises(ValueError, match="need a paper PDF"):
        create_pack(TOY_PAPER, options=options, sketch_figure="Fig. 1")
    with pytest.raises(ValueError, match="PNG or JPEG"):
        create_pack(TOY_PAPER, options=options, sketch=notes)
    with pytest.raises(FileNotFoundError):
        create_pack(tmp_path / "missing.pdf", options=options)


def test_a_sketch_image_is_stored_as_png(tmp_path: Path, renderer) -> None:
    import pymupdf

    jpeg = tmp_path / "sketch.jpg"
    pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 30, 20), 0).save(jpeg)
    pack = create_pack(
        TOY_PAPER,
        options=FigureOptions(draft=False),
        sketch=jpeg,
        root=tmp_path / "pack",
    )
    assert pack.sketch_path.read_bytes().startswith(b"\x89PNG")
    assert pack.sketch["kind"] == "image"


def test_packs_get_dated_names_under_the_home(isolated_home: Path) -> None:
    first = create_pack(TOY_PAPER, options=FigureOptions(draft=False))
    second = create_pack(TOY_PAPER, options=FigureOptions(draft=False))
    assert (
        first.root.parent == second.root.parent == (isolated_home / "packs").resolve()
    )
    assert re.fullmatch(r"\d{8}-tinyloop", first.root.name)
    assert second.root.name == first.root.name + "-2"
    assert Pack.open(first.root).status == "new"


def test_the_pack_protects_inputs_and_state_and_tracks_status(make_pack) -> None:
    pack = make_pack()
    protected = set(pack.protected_paths())
    assert {
        pack.input_dir,
        pack.extracted_dir,
        pack.state_dir,
        pack.meta_path,
    } <= protected
    assert pack.spec_path not in protected
    pack.spec_path.write_text("{}", encoding="utf-8")
    pack.freeze_spec(by="agent")
    assert pack.spec_path in pack.protected_paths() and pack.status == "spec_ready"
    pack.update(result={"status": "needs_decision"})
    assert pack.status == "needs_decision"
    pack.update(
        decision={"choice": "reject", "note": "", "copied_to": None, "decided_at": "x"}
    )
    assert Pack.open(pack.root).status == "rejected"
    with pytest.raises(FileExistsError):
        Pack.create(pack.root, inputs={}, options=FigureOptions())
