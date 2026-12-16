"""Input classification, acquisition, and ``create_pack`` for arXiv IDs and LaTeX projects.

Every network call goes through an ``ArxivClient`` with a mock transport and a fake
clock; the LaTeX is a small synthetic project, and the figures are real PDF and PNG
files made with PyMuPDF, so rendering is exercised for real.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from figo.figure import pipeline
from figo.figure.pack import FigureOptions, Pack
from figo.sources.acquire import acquire, folder_name
from figo.sources.arxiv import ArxivClient, ArxivError
from figo.sources.inputs import classify_input
from figo.sources.paper import Mask, Paper
from figo.sources.tex_project import LatexSourceError
from tests.unit_tests.arxiv_double import Arxiv, project_files
from tests.unit_tests.helpers import TOY_PAPER as TOY_PAPER_PATH
from tests.unit_tests.helpers import tarball


def _options(**overrides) -> FigureOptions:
    return FigureOptions(**overrides)


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------


def test_what_the_user_typed_is_a_path_or_an_arxiv_paper(tmp_path: Path) -> None:
    (tmp_path / "idea.md").write_text("x")
    (tmp_path / "paper.pdf").write_bytes(b"%PDF")
    (tmp_path / "proj").mkdir()
    (tmp_path / "src.tar.gz").write_bytes(b"x")
    (tmp_path / "solo.tex").write_text("x")
    cases = {
        str(tmp_path / "idea.md"): "idea",
        str(tmp_path / "paper.pdf"): "pdf",
        str(tmp_path / "proj"): "latex",
        str(tmp_path / "src.tar.gz"): "latex",
        str(tmp_path / "solo.tex"): "latex",
        "2605.11987": "arxiv",
        "https://arxiv.org/abs/2605.11987v2": "arxiv",
        "arXiv:hep-th/9901001": "arxiv",
    }
    for text, kind in cases.items():
        assert classify_input(text).kind == kind, text


def test_a_path_that_exists_wins_over_an_arxiv_id(tmp_path: Path, monkeypatch) -> None:
    """A folder called ``2605.11987`` is a project, not a download."""
    (tmp_path / "2605.11987").mkdir()
    monkeypatch.chdir(tmp_path)
    assert classify_input("2605.11987").kind == "latex"


def test_a_typo_is_a_missing_file_and_a_bad_suffix_says_what_is_accepted(
    tmp_path: Path,
) -> None:
    with pytest.raises(FileNotFoundError, match=r"no such file: papr\.pdf.*arXiv ID"):
        classify_input("papr.pdf")
    # Text no file system takes as a name is just not a file.
    with pytest.raises(FileNotFoundError):
        classify_input("an idea " * 100)
    (tmp_path / "paper.docx").write_text("x")
    with pytest.raises(ValueError, match=r"cannot use paper\.docx"):
        classify_input(tmp_path / "paper.docx")


# ---------------------------------------------------------------------------
# An arXiv paper with source
# ---------------------------------------------------------------------------


def test_an_arxiv_paper_reads_from_its_latex_and_keeps_the_pdf_for_pages(
    tmp_path: Path,
) -> None:
    network = Arxiv(tmp_path)
    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=network.client(tmp_path),
    )
    paper = pack.paper()
    assert paper.title == "Tiny Loop for Graphs" and paper.pages == 1
    # The text is the LaTeX's: math stays LaTeX, the figure is a placeholder with its caption.
    method = next(s for s in paper.sections if s.title == "Method")
    assert (
        "$z_t$" in method.text
        and "[Figure 1: The architecture of $z_t$.]" in method.text
    )
    assert "Fig. 1" in method.text  # \ref resolved to the number
    assert pack.pdf_path.is_file() and (pack.pages_dir / "p1.png").is_file()
    meta = pack.meta["inputs"]
    assert meta["kind"] == "arxiv" and meta["source"] == "arXiv:2605.99999v1"
    assert meta["text_from"] == "latex" and meta["main"] == "main.tex"
    assert meta["arxiv"]["title"] == "Tiny Loop for Graphs" and meta["notes"] == []
    assert [(a.name, a.affiliation) for a in paper.authors] == [
        ("Ann Lee", "Univ A"),
        ("Bo Wu", "Univ B"),
    ]


def test_the_papers_figures_are_rendered_into_the_pack(tmp_path: Path) -> None:
    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=Arxiv(tmp_path).client(tmp_path),
    )
    figures = {f.number: f for f in pack.paper().figures}
    # A vector PDF (found without its extension), and a PNG with transparency.
    assert figures[1].images == ["figures/fig01.png"] and figures[1].missing == ""
    assert figures[2].images == ["figures/fig02.png"]
    assert (
        (pack.extracted_dir / "figures" / "fig01.png")
        .read_bytes()
        .startswith(b"\x89PNG")
    )
    # EPS needs Ghostscript: no image, and the record says why.
    assert (
        figures[3].images == []
        and "EPS" in figures[3].missing
        and "Ghostscript" in figures[3].missing
    )


def test_a_transparent_figure_is_flattened_onto_white(tmp_path: Path) -> None:
    import pymupdf

    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=Arxiv(tmp_path).client(tmp_path),
    )
    flat = pymupdf.Pixmap(str(pack.extracted_dir / "figures" / "fig02.png"))
    assert flat.alpha == 0
    assert tuple(flat.pixel(0, 0)) != (0, 0, 0)  # the corner of the file is not black


def test_a_masked_run_does_not_keep_the_papers_figures(tmp_path: Path) -> None:
    """The masked figure is what the run redraws; a file in the pack is readable by the agent."""
    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        mask=Mask(1, (0.1, 0.1, 0.9, 0.5)),
        root=tmp_path / "pack",
        arxiv=Arxiv(tmp_path).client(tmp_path),
    )
    assert not pack.figures_dir.exists()
    assert not list(pack.root.rglob("fig0*.png")) and not list(pack.root.rglob("*.eps"))
    figures = pack.paper().figures
    assert len(figures) == 3 and all(
        f.images == [] and "masked run" in f.missing for f in figures
    )
    # The captions stay.
    assert "The architecture of $z_t$." in pack.paper_path.read_text(encoding="utf-8")
    # And the redacted PDF is what the pack keeps.
    assert pack.meta["inputs"]["mask"] == {"page": 1, "box": [0.1, 0.1, 0.9, 0.5]}


def test_the_download_is_made_once_and_a_second_pack_costs_nothing(
    tmp_path: Path,
) -> None:
    network = Arxiv(tmp_path)
    client = network.client(tmp_path)
    pipeline.create_pack(
        "2605.99999", options=_options(), root=tmp_path / "p1", arxiv=client
    )
    seen = len(network.requests)
    assert seen == 3  # the record, the PDF, the source
    pipeline.create_pack(
        "2605.99999v1", options=_options(), root=tmp_path / "p2", arxiv=client
    )
    assert len(network.requests) == seen


# ---------------------------------------------------------------------------
# An arXiv paper without usable source
# ---------------------------------------------------------------------------


def test_a_pdf_only_submission_reads_from_the_pdf_and_says_so(tmp_path: Path) -> None:
    network = Arxiv(tmp_path, source=None)  # the source URL answers with the PDF
    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=network.client(tmp_path),
    )
    meta = pack.meta["inputs"]
    assert meta["text_from"] == "pdf" and "PDF only" in meta["notes"][0]
    paper = pack.paper()
    assert (
        paper.title == "Tiny Loop for Graphs" and paper.sections and paper.figures == []
    )
    # The record's authors stand in, without affiliations.
    assert [(a.name, a.affiliation) for a in paper.authors] == [
        ("Ann Lee", ""),
        ("Bo Wu", ""),
    ]


def test_a_source_that_yields_no_paper_falls_back_to_the_pdf(tmp_path: Path) -> None:
    thin = tarball(
        {
            "main.tex": b"\\documentclass{article}\\begin{document}\\section{A}short.\\end{document}"
        }
    )
    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=Arxiv(tmp_path, source=thin).client(tmp_path),
    )
    assert (
        pack.meta["inputs"]["text_from"] == "pdf"
        and "too little text" in pack.meta["inputs"]["notes"][0]
    )


def test_an_unsafe_source_archive_is_refused_but_the_pdf_still_works(
    tmp_path: Path,
) -> None:
    import io
    import tarfile

    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        info = tarfile.TarInfo("../escape.tex")
        info.size = 1
        tar.addfile(info, io.BytesIO(b"x"))
    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=Arxiv(tmp_path, source=buffer.getvalue()).client(tmp_path),
    )
    assert "unsafe path" in pack.meta["inputs"]["notes"][0]
    assert not (tmp_path / "escape.tex").exists()


def test_an_unknown_paper_fails_before_a_pack_exists(
    tmp_path: Path, monkeypatch
) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<feed xmlns='http://www.w3.org/2005/Atom'/>")

    client = ArxivClient(
        tmp_path / "c", transport=httpx.MockTransport(refuse), sleep=lambda s: None
    )
    packs = tmp_path / "home" / "packs"
    monkeypatch.setenv("FIGO_HOME", str(tmp_path / "home"))
    with pytest.raises(ArxivError, match="no paper"):
        pipeline.create_pack("2605.00000", options=_options(), arxiv=client)
    assert not packs.exists() or not list(packs.iterdir())  # nothing was left behind


# ---------------------------------------------------------------------------
# A LaTeX project of the user's
# ---------------------------------------------------------------------------


def _write_project(root: Path, files: dict[str, bytes]) -> Path:
    for name, content in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(content)
    return root


def test_a_latex_folder_becomes_a_pack_without_a_pdf(tmp_path: Path) -> None:
    folder = _write_project(tmp_path / "paper", project_files(tmp_path))
    pack = pipeline.create_pack(folder, options=_options(), root=tmp_path / "pack")
    paper = pack.paper()
    assert paper.title == "Tiny Loop for Graphs" and paper.pages == 0
    assert not pack.pdf_path.exists() and not pack.pages_dir.exists()
    assert (
        pack.meta["inputs"]["kind"] == "latex"
        and pack.meta["inputs"]["main"] == "main.tex"
    )
    assert (pack.figures_dir / "fig01.png").is_file() and len(paper.sections) >= 2
    assert [a.name for a in paper.authors] == ["Ann Lee", "Bo Wu"]


def test_a_latex_archive_works_like_the_folder(tmp_path: Path) -> None:
    archive = tmp_path / "paper.tar.gz"
    archive.write_bytes(tarball(project_files(tmp_path)))
    pack = pipeline.create_pack(archive, options=_options(), root=tmp_path / "pack")
    assert (
        pack.paper().title == "Tiny Loop for Graphs"
        and (pack.figures_dir / "fig01.png").is_file()
    )


def test_latex_without_a_pdf_cannot_be_masked_or_cropped(tmp_path: Path) -> None:
    folder = _write_project(tmp_path / "paper", project_files(tmp_path))
    with pytest.raises(
        ValueError, match="need a paper PDF, and a LaTeX project has none"
    ):
        pipeline.create_pack(
            folder, options=_options(), mask=Mask(1, (0, 0, 1, 1)), root=tmp_path / "a"
        )
    with pytest.raises(ValueError, match="arXiv ID"):
        pipeline.create_pack(
            folder, options=_options(), sketch_figure="Fig. 1", root=tmp_path / "b"
        )
    assert not (tmp_path / "a").exists() and not (tmp_path / "b").exists()


def test_a_project_with_no_paper_in_it_is_an_error_and_leaves_nothing(
    tmp_path: Path,
) -> None:
    folder = _write_project(tmp_path / "empty", {"notes.txt": b"x"})
    with pytest.raises(LatexSourceError, match=r"no \.tex file"):
        pipeline.create_pack(folder, options=_options(), root=tmp_path / "pack")
    thin = _write_project(
        tmp_path / "thin",
        {"main.tex": b"\\documentclass{article}\\begin{document}hi\\end{document}"},
    )
    with pytest.raises(LatexSourceError, match="too little text"):
        pipeline.create_pack(thin, options=_options(), root=tmp_path / "pack")
    assert not (tmp_path / "pack").exists()


def test_the_report_names_the_source_of_the_text(tmp_path: Path) -> None:
    from figo.figure.report import render_report

    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=Arxiv(tmp_path).client(tmp_path),
    )
    report = render_report(pack)
    assert "arXiv:2605.99999v1" in report and "LaTeX source" in report
    assert "Ann Lee" in report and "Univ A" in report
    fallback = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack2",
        # Its own cache: the first paper's LaTeX is already in the shared one.
        arxiv=Arxiv(tmp_path, source=None).client(tmp_path, cache="cache2"),
    )
    assert "PDF only" in render_report(fallback)


def test_acquire_alone_writes_no_pack(tmp_path: Path) -> None:
    folder = _write_project(tmp_path / "paper", project_files(tmp_path))
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    acquired = acquire(classify_input(folder), scratch)
    assert (
        acquired.kind == "latex" and acquired.pdf is None and acquired.text_from_latex
    )
    assert acquired.latex is not None and isinstance(acquired.latex[0], Paper)
    assert not Pack.is_pack(tmp_path)
    assert json.dumps(acquired.meta)  # what pack.json will hold must be serializable


# ---------------------------------------------------------------------------
# What the agent is told and shown
# ---------------------------------------------------------------------------


def test_the_agent_is_told_where_the_figure_files_are(tmp_path: Path) -> None:
    from figo.figure.prompts import spec_prompts

    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=Arxiv(tmp_path).client(tmp_path),
    )
    system, _ = spec_prompts(pack, pack.paper())
    assert "read from the LaTeX source" in system and "`[Figure N: caption]`" in system
    assert (
        "`extracted/figures/figNN.png` (1, 2)" in system
    )  # the EPS figure has no file
    assert "Page images:" in system


def test_a_latex_only_pack_is_not_described_as_an_idea(tmp_path: Path) -> None:
    """A pack with no pages is not taken for an idea."""
    from figo.figure.prompts import spec_prompts

    folder = _write_project(tmp_path / "paper", project_files(tmp_path))
    pack = pipeline.create_pack(folder, options=_options(), root=tmp_path / "pack")
    system, _ = spec_prompts(pack, pack.paper())
    assert "Idea:" not in system and "Page images" not in system
    assert "read from the LaTeX source" in system and "Figures:" in system


def test_an_idea_and_a_plain_pdf_are_described_as_before(
    tmp_path: Path, make_pack
) -> None:
    from figo.figure.prompts import spec_prompts

    pack = make_pack()  # the toy idea
    system, _ = spec_prompts(pack, pack.paper())
    assert "Idea:" in system and "Figures:" not in system
    # "inline LaTeX" is about formula labels; the input-source sentence is what must be absent.
    assert "read from the LaTeX source" not in system


def test_paper_outline_lists_the_figures_with_their_files(tmp_path: Path) -> None:
    from figo.figure.spec_tools import SpecTools

    pack = pipeline.create_pack(
        "2605.99999",
        options=_options(),
        root=tmp_path / "pack",
        arxiv=Arxiv(tmp_path).client(tmp_path),
    )
    toolkit = SpecTools(pack=pack, paper=pack.paper())
    outline = toolkit.execute_tool("paper_outline", {}).data
    by_number = {figure["number"]: figure for figure in outline["figures"]}
    assert by_number[1]["images"] == ["figures/fig01.png"] and by_number[1][
        "caption"
    ].startswith("The architecture")
    assert by_number[3]["images"] == [] and "EPS" in by_number[3]["missing"]
    # The agent can open a figure it was pointed at.
    shown = toolkit.execute_tool("view_image", {"path": "extracted/figures/fig01.png"})
    assert shown.images and shown.images[0].startswith(b"\x89PNG")
    # An idea has no figures, and its outline says nothing about them.
    idea_pack = pipeline.create_pack(
        __import__("tests.unit_tests.helpers", fromlist=["TOY_PAPER"]).TOY_PAPER,
        options=_options(),
        root=tmp_path / "idea",
    )
    idea_outline = (
        SpecTools(pack=idea_pack, paper=idea_pack.paper())
        .execute_tool("paper_outline", {})
        .data
    )
    assert "figures" not in idea_outline


# ---------------------------------------------------------------------------
# pylatexenc is optional: the command line starts without it
# ---------------------------------------------------------------------------


def _without_pylatexenc(code: str) -> str:
    import subprocess
    import sys

    from tests.unit_tests.helpers import REPO_ROOT

    program = "import sys; sys.modules['pylatexenc'] = None\n" + code
    run = subprocess.run(
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=120,
    )
    return (run.stdout + run.stderr).strip()


def test_the_command_line_starts_without_the_latex_extra() -> None:
    """``pipeline`` imports ``pylatexenc`` at its use site, so even ``--help`` works without it."""
    out = _without_pylatexenc(
        "import figo.cli.main as cli\ncli.main(['new', '--help'])"
    )
    assert "ModuleNotFoundError" not in out and "usage: figo new" in out


def test_latex_input_without_the_extra_says_what_to_install(tmp_path: Path) -> None:
    folder = _write_project(tmp_path / "paper", project_files(tmp_path))
    out = _without_pylatexenc(
        "from pathlib import Path\n"
        "from figo.sources.latex_pack import read_latex\n"
        f"try:\n    read_latex(Path({str(folder)!r}))\n"
        "except RuntimeError as exc:\n    print('RuntimeError:', exc)"
    )
    assert "figo[latex]" in out


def test_a_pdf_and_an_idea_do_not_need_the_latex_extra(tmp_path: Path) -> None:
    out = _without_pylatexenc(
        "import os, tempfile\n"
        "from pathlib import Path\n"
        f"os.environ['FIGO_HOME'] = {str(tmp_path / 'home')!r}\n"
        "from figo.figure import pipeline\n"
        "from figo.figure.pack import FigureOptions\n"
        f"pack = pipeline.create_pack(Path({str(TOY_PAPER_PATH)!r}), options=FigureOptions(), root=Path({str(tmp_path / 'p')!r}))\n"
        "print('pack ok', pack.paper().title)"
    )
    assert "pack ok TinyLoop" in out


def test_a_generic_file_name_takes_the_folder_s_name(tmp_path: Path) -> None:
    # Every PaperBanana item has a method.md, so the item's folder is what
    # tells two runs apart.
    item = tmp_path / "test_3"
    item.mkdir()
    (item / "method.md").write_text("# Method\n", encoding="utf-8")
    named = tmp_path / "ideas"
    named.mkdir()
    (named / "test_0.md").write_text("# Idea\n", encoding="utf-8")

    assert classify_input(item / "method.md").name == "test_3"
    assert classify_input(named / "test_0.md").name == "test_0"
    # A folder is already named for the paper.
    assert classify_input(item).name == "test_3"


def test_a_folder_holding_one_idea_file_is_that_idea(tmp_path: Path) -> None:
    # A benchmark item is test/<id>/method.md beside its figure; pointing at
    # the folder should read the idea, not fail as a LaTeX project.
    item = tmp_path / "test_5"
    item.mkdir()
    (item / "method.md").write_text("# Method\n", encoding="utf-8")
    (item / "figure.jpg").write_bytes(b"\xff\xd8\xff")
    given = classify_input(item)
    assert given.kind == "idea" and given.name == "test_5"

    # A folder with LaTeX in it is still a LaTeX project.
    project = tmp_path / "proj"
    project.mkdir()
    (project / "main.tex").write_text("\\documentclass{article}", encoding="utf-8")
    (project / "notes.md").write_text("# notes\n", encoding="utf-8")
    assert classify_input(project).kind == "latex"

    # The idea file may be named for its paper; a README is not an idea.
    titled = tmp_path / "test_3"
    titled.mkdir()
    paper = titled / "4DGT Learning a 4D Gaussian Transformer.md"
    paper.write_text("# 3 Method\n", encoding="utf-8")
    assert classify_input(titled) == classify_input(paper)
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "README.md").write_text("# About\n", encoding="utf-8")
    assert classify_input(notes).kind == "latex"


@pytest.mark.parametrize(
    ("title", "arxiv", "name"),
    [
        # A short name before the colon is the paper's name.
        (
            "pixelSplat: 3D Gaussian Splats from Image Pairs for Scalable "
            "Generalizable 3D Reconstruction",
            "2312.12337",
            "pixelsplat-2312.12337",
        ),
        ("Segment Anything - A Foundation Model", None, "segment-anything"),
        # No short name: the first words, and a slash cannot make a subfolder.
        (
            "4D Gaussian Splatting for Real-Time Dynamic Scene Rendering",
            None,
            "4d-gaussian-splatting-for-real-time",
        ),
        ("Lift3D: Foundation Policy / 3D Manipulation?", None, "lift3d"),
        # Letters of any script stay.
        (
            "基于扩散模型的机器人操作策略：一种新方法",
            None,
            "基于扩散模型的机器人操作策略",
        ),
        # No title: the input's own name, once.
        ("", "2212.09561", "2212.09561"),
    ],
)
def test_a_project_folder_is_named_for_its_paper(
    title: str, arxiv: str | None, name: str
) -> None:
    assert folder_name(title, fallback=arxiv or "x", arxiv=arxiv) == name


def test_an_idea_is_named_for_its_title_not_a_section_heading(tmp_path: Path) -> None:
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    item = tmp_path / "test_3"
    item.mkdir()
    (item / "method.md").write_text(
        "# 3 Method\n\nWe predict 4DGS.\n", encoding="utf-8"
    )
    assert acquire(classify_input(item / "method.md"), scratch).name == "test-3"
    titled = tmp_path / "idea.md"
    titled.write_text("# TinyLoop: A Training Loop\n\nText.\n", encoding="utf-8")
    assert acquire(classify_input(titled), scratch).name == "tinyloop"
    named = tmp_path / "4DGT Learning a 4D Gaussian Transformer.md"
    named.write_text("# 3 Method\n\nText.\n", encoding="utf-8")
    assert (
        acquire(classify_input(named), scratch).name
        == "4dgt-learning-a-4d-gaussian-transformer"
    )
    # A numbered heading is a section whatever it says; "3D ..." is a title.
    numbered = tmp_path / "1000+ FPS 4D Gaussian Splatting.md"
    numbered.write_text("# 4.2 4DGS-1K for Fast Rendering\n\nText.\n", encoding="utf-8")
    assert acquire(classify_input(numbered), scratch).name == (
        "1000-fps-4d-gaussian-splatting"
    )
    three_d = tmp_path / "idea-3d.md"
    three_d.write_text("# 3D Gaussian Splatting for Rendering\n", encoding="utf-8")
    assert acquire(classify_input(three_d), scratch).name.startswith("3d-gaussian")
