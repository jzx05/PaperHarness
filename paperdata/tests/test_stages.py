"""The stages that read text: the roster page, LaTeX source, and the ranking."""

from __future__ import annotations

from pathlib import Path

from paperdata import extract, roster, score

INDEX = """
<div class="paper">
  <p class="title">A &amp; B: A Title</p>
  <p class="details">
    <span class="authors">Ada Lovelace,&nbsp;Alan Turing</span>;
    <span class="info"><i>Proceedings of ICML</i>, PMLR 306:1-21</span>
  </p>
  <p class="links">
    [<a href="https://proceedings.mlr.press/v306/lovelace26a.html">abs</a>]
    [<a href="https://raw.githubusercontent.com/mlresearch/v306/main/assets/lovelace26a/lovelace26a.pdf">pdf</a>]
  </p>
</div>
<div class="paper"><p>No title or abstract page here.</p></div>
"""

TEX = r"""
\documentclass{article}
\begin{document}
\section{Introduction}
We study things. % a comment
\input{method}
\section{Experiments}
Results.
\end{document}
"""

METHOD = r"""
\section{Our Method}
\begin{figure}[t]
  \includegraphics[width=0.8\linewidth]{Figures/arch}
  \caption{Overview of our framework. It has two parts.}
  \label{fig:arch}
\end{figure}
The method works as follows.
"""


def test_the_roster_reads_titles_authors_pages_and_links() -> None:
    (entry,) = roster.parse(INDEX)
    assert entry.key == "lovelace26a"
    assert entry.title == "A & B: A Title"
    assert entry.authors == ["Ada Lovelace", "Alan Turing"]
    assert entry.pages == "1-21"
    assert entry.pdf_url.endswith("lovelace26a.pdf")
    assert entry.venue == "ICML 2026"


def _project(tmp_path: Path) -> Path:
    (tmp_path / "main.tex").write_text(TEX, encoding="utf-8")
    (tmp_path / "method.tex").write_text(METHOD, encoding="utf-8")
    return tmp_path


def test_input_files_are_spliced_and_sections_keep_their_text(tmp_path: Path) -> None:
    project = _project(tmp_path)
    text = extract.inline(project, extract.main_tex(project))
    assert "Our Method" in text and "a comment" not in text
    found = extract.sections(text)
    assert [section.title for section in found] == [
        "Introduction",
        "Our Method",
        "Experiments",
    ]
    assert "The method works" in extract.method_section(found)


def test_a_figure_keeps_its_caption_label_width_and_graphic(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "Figures").mkdir()
    (project / "Figures" / "arch.pdf").write_bytes(b"%PDF-1.4")
    text = extract.inline(project, extract.main_tex(project))
    (figure,) = extract.figures(project, text)
    assert figure.number == 1
    assert figure.caption.startswith("Overview of our framework")
    assert figure.label == "fig:arch"
    assert figure.width_fraction == 0.8
    assert figure.file is not None and figure.file.name == "arch.pdf"


def test_an_overview_caption_outranks_a_late_ablation() -> None:
    overview = score.guess(1, "Overview of our framework.", "Title", 1600, 900)
    ablation = score.guess(7, "Ablation on the number of layers.", "Title", 800, 600)
    assert overview.score > ablation.score
    assert "not-overview" in ablation.labels
    assert overview.structure == "unknown" and overview.topic


def test_the_plain_text_strips_commands_and_keeps_paragraphs() -> None:
    plain = extract._plain(
        "See \\cite{x} and \\textbf{bold} text.\\\\ Next~one.\n\nSecond."
    )
    assert "cite" not in plain and "textbf" not in plain
    assert "bold" in plain and "\n\n" in plain
