"""A LaTeX project as the input of a pack: its text, its authors, and its figure files.

The pack's extraction is made once and frozen (``docs/architecture.md``). For a
paper that came as LaTeX it is richer than what a PDF gives: the math is LaTeX
(a spec label such as ``Latent state $z_t$`` is typeset from exactly that),
captions are the author's, and a figure is its own file instead of a region of
a page.

:func:`read_latex` reads the paper and writes nothing, so a project with no paper
in it fails before a pack exists. :func:`render_figures` then puts the figures
into the pack, under ``extracted/figures/``, one PNG per graphics file named by
the figure's number. They are left out of an *evaluation* run: the paper's own
method figure is the answer, and a file in the pack is a file the agent can
read. The captions stay, as they do in the benchmark's input; the page images of
the redacted PDF still show the other figures.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from paperharness.sources.authors import parse_authors
from paperharness.sources.figures import find_graphic, render_graphic
from paperharness.sources.paper import Paper, PaperAuthor
from paperharness.sources.tex_project import TexProject, load_project
from paperharness.utils.logging import get_logger

logger = get_logger("latex_input")

#: Below this much text the LaTeX did not yield a paper (a source that includes
#: files it does not ship, a template alone): the PDF's text is better.
MIN_TEXT_CHARS = 1500


def read_latex(
    root: Path,
    *,
    main: str | None = None,
    title: str = "",
    abstract: str = "",
    authors: Sequence[str] = (),
) -> tuple[Paper, TexProject]:
    """Read the LaTeX project at ``root`` into a paper, without writing anything.

    Reading comes first so that a project with no paper in it fails before a
    pack directory exists, and so the pack can be named after the title.

    Args:
        root: The project directory.
        main: The main file, relative to ``root``; found when not given.
        title: Used when the source has no ``\\title``.
        abstract: Used when the source has no abstract.
        authors: Author names to use when the source's own author block cannot
            be read (the arXiv record has them, without affiliations).

    Raises:
        LatexSourceError: If the project has no paper in it.
    """
    try:
        # Imported here: pylatexenc is optional (the ``latex`` extra), and the
        # command line must start without it.
        from paperharness.sources.latex import parse_latex
    except ImportError as exc:
        raise RuntimeError(
            "LaTeX and arXiv input need the 'latex' extra: pip install 'paperharness[latex]'"
        ) from exc
    project = load_project(root, main)
    paper = parse_latex(project.text, title=title, abstract=abstract)
    paper.authors = parse_authors(project.text) or [
        PaperAuthor(name) for name in authors
    ]
    return paper, project


def text_is_usable(paper: Paper) -> bool:
    """Whether the LaTeX gave enough text to stand in for the paper."""
    return sum(len(section.text) for section in paper.sections) >= MIN_TEXT_CHARS


def render_figures(
    paper: Paper, project: TexProject, figures_dir: Path, *, render: bool = True
) -> None:
    """Render each figure's graphics into ``figures_dir`` and record where they went.

    Args:
        paper: The paper read from ``project``; its figures get their ``images``
            and ``missing`` filled in.
        project: The project the figure files are found in.
        figures_dir: The pack's ``extracted/figures``.
        render: ``False`` for an evaluation run, which must not hold the paper's
            own figures: nothing is written and each figure says why.
    """
    for figure in paper.figures:
        problems: list[str] = []
        for index, name in enumerate(figure.files, start=1):
            if not render:
                problems.append(f"{name}: left out of an evaluation run")
                continue
            found = find_graphic(project, name)
            if found.path is None:
                problems.append(f"{name}: {found.problem}")
                continue
            stem = f"fig{figure.number:02d}" + (
                f"-{index}" if len(figure.files) > 1 else ""
            )
            try:
                render_graphic(found.path, figures_dir / f"{stem}.png")
            except ValueError as exc:
                problems.append(f"{name}: {exc}")
                continue
            figure.images.append(f"figures/{stem}.png")
        figure.missing = "; ".join(problems)
        if problems:
            logger.info("figure %d: %s", figure.number, figure.missing)
