"""Inputs: PDF extraction with masking, ideas, and the pack built from them."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from figo.figure.pack import FigureOptions, Pack
from figo.figure.pipeline import add_figure, create_pack
from figo.sources.paper import Mask, load_idea, split_markdown
from figo.tools.file_tools import FileAccess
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
    pack = create_pack(pdf, options=FigureOptions(), root=tmp_path / "pack")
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
    pack = create_pack(pdf, options=FigureOptions(), mask=mask, root=tmp_path / "pack")
    assert "SECRET" not in pack.paper_path.read_text(encoding="utf-8")
    assert "The encoder feeds a gate." in pack.paper_path.read_text(encoding="utf-8")
    with pymupdf.open(pack.pdf_path) as redacted:
        assert "SECRET" not in redacted[1].get_text()
    assert pack.meta["inputs"]["mask"] == {"page": 2, "box": list(mask.box)}


def test_masks_are_parsed_strictly() -> None:
    assert Mask.parse("5:0.17,0.11,0.80,0.29") == Mask(5, (0.17, 0.11, 0.80, 0.29))
    for text in ("5:0.9,0.1,0.2,0.3", "0.1,0.1,0.2,0.2", "2:0,0,1"):
        with pytest.raises(ValueError, match="a mask looks like"):
            Mask.parse(text)


def test_inputs_that_do_not_fit_together_are_refused(tmp_path: Path) -> None:
    options = FigureOptions()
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
        options=FigureOptions(),
        sketch=jpeg,
        root=tmp_path / "pack",
    )
    assert pack.sketch_path.read_bytes().startswith(b"\x89PNG")
    assert pack.sketch is not None and pack.sketch["kind"] == "image"


def test_a_new_pack_lives_in_a_paper_project(isolated_home: Path) -> None:
    first = create_pack(TOY_PAPER, options=FigureOptions())
    second = create_pack(TOY_PAPER, options=FigureOptions())
    project = first.project
    assert project is not None and first.root.parent == project.figures_dir
    assert project.root.parent == (isolated_home / "packs" / "paper").resolve()
    assert re.fullmatch(r"tinyloop", project.root.name)
    assert second.project is not None
    assert second.project.root.name == "tinyloop-2"
    assert first.root.name == second.root.name == "fig-method"
    assert project.current is not None
    assert project.current["id"] == "fig-method"
    assert project.current["path"] == "figures/fig-method"
    assert (project.input_dir / "idea.md").is_file()
    assert (project.extracted_dir / "paper.md").is_file()
    assert first.extracted_dir.is_symlink()
    assert first.extracted_dir.resolve() == project.extracted_dir.resolve()
    assert first.paper_path.resolve() == (project.extracted_dir / "paper.md")
    assert first.input_dir != project.input_dir
    assert not (first.input_dir / "idea.md").exists()
    assert Pack.open(first.root).status == "new"
    from figo.figure.pack import resolve_pack

    assert resolve_pack(project.root).root == first.root
    assert resolve_pack(first.root).root == first.root


def test_a_pdf_project_puts_the_paper_and_pages_in_the_project(
    tmp_path: Path, isolated_home: Path
) -> None:
    pdf = make_pdf(tmp_path / "paper.pdf", PAGES)
    pack = create_pack(pdf, options=FigureOptions())
    project = pack.project
    assert project is not None
    assert pack.pdf_path == project.input_dir / "paper.pdf"
    assert pack.pdf_path.is_file()
    assert (project.extracted_dir / "pages" / "p1.png").is_file()
    assert pack.pages_dir.resolve() == (project.extracted_dir / "pages").resolve()
    assert pack.paper_path.resolve() == (project.extracted_dir / "paper.md")


def test_a_second_figure_reuses_the_project_extraction(isolated_home: Path) -> None:
    first = create_pack(TOY_PAPER, options=FigureOptions())
    project = first.project
    assert project is not None
    marker = project.extracted_dir / "keep.txt"
    marker.write_text("shared", encoding="utf-8")
    second = add_figure(
        project,
        figure="training loop",
        options=FigureOptions(),
    )
    assert second.root == project.figures_dir / "fig-training-loop"
    assert second.project is not None and second.project.root == project.root
    assert second.extracted_dir.resolve() == project.extracted_dir.resolve()
    assert second.idea_path == first.idea_path
    assert second.paper_path.resolve() == first.paper_path.resolve()
    assert marker.read_text(encoding="utf-8") == "shared"
    assert project.current is not None
    assert project.current["id"] == "fig-training-loop"
    assert [item["id"] for item in project.figures] == [
        "fig-method",
        "fig-training-loop",
    ]
    assert second.input_dir != first.input_dir
    # The paper is shared, but the sketch and brief stay with their figure.
    assert not (second.input_dir / "idea.md").exists()


def test_a_project_figure_reads_the_shared_extraction_without_writing_it(
    isolated_home: Path,
) -> None:
    pack = create_pack(TOY_PAPER, options=FigureOptions())
    access = FileAccess(
        base_dir=pack.root,
        read_roots=(pack.root, *pack.shared_dirs),
        write_roots=(pack.root,),
        protected=pack.protected_paths,
    )
    assert access.resolve("extracted/paper.md", write=False).is_file()
    with pytest.raises(PermissionError):
        access.resolve("extracted/paper.md", write=True)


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
