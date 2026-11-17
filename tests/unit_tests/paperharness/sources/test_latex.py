"""LaTeX to a Paper: what a reader sees, with math kept as LaTeX.

Cases come from constructs found in real arXiv sources (RS-GNN, GL-LFGNN,
NoPA); the three papers themselves are checked by hand and recorded in
``docs/roadmap.md`` M3, since the tests never reach the network.
"""

from __future__ import annotations

import pytest

from paperharness.sources.latex import parse_latex
from paperharness.sources.paper import Paper


def _doc(body: str, preamble: str = "") -> str:
    return f"\\documentclass{{article}}\n{preamble}\n\\begin{{document}}\n{body}\n\\end{{document}}\n"


def _section(paper: Paper, title: str) -> str:
    return next(s.text for s in paper.sections if s.title == title)


# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------


def test_sections_ids_levels_and_the_title() -> None:
    paper = parse_latex(
        _doc(
            "\\begin{abstract}We do X.\\end{abstract}\n"
            "\\section{Intro}Text one.\n\\subsection{Detail}Text two.\n"
            "\\subsubsection{Fine}Text three.\n\\section*{Unnumbered}Text four.",
            "\\title{A \\emph{Great} Paper}",
        )
    )
    assert paper.title == "A Great Paper"
    assert [(s.id, s.level, s.title) for s in paper.sections] == [
        ("s1", 1, "Abstract"),
        ("s2", 1, "Intro"),
        ("s3", 2, "Detail"),
        ("s4", 3, "Fine"),
        ("s5", 1, "Unnumbered"),
    ]
    assert _section(paper, "Detail") == "Text two."


def test_a_title_after_begin_document_is_found() -> None:
    """llncs-style templates put ``\\title`` after ``\\begin{document}``."""
    paper = parse_latex(_doc("\\title{Late Title}\\maketitle\\section{A}text"))
    assert paper.title == "Late Title"
    assert "Late Title" not in _section(paper, "A")


def test_the_title_block_is_not_the_papers_text() -> None:
    paper = parse_latex(
        _doc(
            "\\maketitle\\section{A}body",
            "\\title{T}\\author{Ann \\inst{1} \\and Bob}\\institute{Univ \\email{a@b.c}}"
            "\\date{\\today}\\authorrunning{A}",
        )
    )
    assert [s.title for s in paper.sections] == ["A"]  # no front matter section at all


def test_text_before_the_first_heading_is_front_matter() -> None:
    paper = parse_latex(_doc("Preface words.\n\\section{A}body"))
    assert (
        paper.sections[0].title == "Front matter"
        and paper.sections[0].text == "Preface words."
    )


def test_the_arxiv_abstract_stands_in_for_a_missing_one() -> None:
    paper = parse_latex(_doc("\\section{A}body"), abstract="From the record.")
    assert [(s.id, s.title) for s in paper.sections] == [
        ("s1", "Abstract"),
        ("s2", "A"),
    ]
    given = parse_latex(
        _doc("\\begin{abstract}Own.\\end{abstract}\\section{A}x"), abstract="Other."
    )
    assert _section(given, "Abstract") == "Own."


def test_a_paper_with_no_document_environment_is_read_as_a_fragment() -> None:
    paper = parse_latex("\\section{Only}just a fragment", title="Given")
    assert paper.title == "Given" and _section(paper, "Only") == "just a fragment"


# ---------------------------------------------------------------------------
# Math stays LaTeX: it is typeset later from exactly this source
# ---------------------------------------------------------------------------


def test_inline_and_display_math_are_kept_as_latex() -> None:
    paper = parse_latex(
        _doc(
            "\\section{M}Let $\\mathcal{Y}=\\{1,\\dots,C\\}$ and \\(x_t\\) and "
            "\\[ a \\leq b \\] then $$ c = d $$ end."
        )
    )
    text = _section(paper, "M")
    assert "$\\mathcal{Y}=\\{1,\\dots,C\\}$" in text and "$x_t$" in text
    assert "$$ a \\leq b $$" in text and "$$ c = d $$" in text
    assert "\\(" not in text and "\\[" not in text


def test_equation_environments_become_blocks_without_numbering_commands() -> None:
    paper = parse_latex(
        _doc(
            "\\section{M}Before.\n\\begin{equation}\\label{eq:a} y = f(x) \\tag{1}\\end{equation}\n"
            "After.\n\\begin{align} a &= b \\\\ c &= d \\nonumber \\end{align}\nEnd."
        )
    )
    text = _section(paper, "M")
    assert "$$ y = f(x) $$" in text and "label" not in text and "tag" not in text
    assert "$$ a &= b \\\\\nc &= d $$" in text
    assert (
        text.index("Before.")
        < text.index("$$ y")
        < text.index("After.")
        < text.index("$$ a")
        < text.index("End.")
    )


def test_a_literal_percent_and_dollar_survive() -> None:
    text = _section(
        parse_latex(_doc("\\section{S}It costs \\$5 and rose 10\\% today.")), "S"
    )
    assert "$5" in text and "10%" in text


# ---------------------------------------------------------------------------
# References: what the reader sees, not what the source says
# ---------------------------------------------------------------------------


def test_refs_become_numbers_even_before_the_float_they_name() -> None:
    paper = parse_latex(
        _doc(
            "\\section{A}See Fig.~\\ref{fig:one}, \\autoref{fig:two}, Table~\\ref{tab:x} and "
            "\\ref{sec:b}, \\eqref{eq:q}.\n"
            "\\begin{figure}\\includegraphics{a.png}\\caption{First.}\\label{fig:one}\\end{figure}\n"
            "\\section{B}\\label{sec:b}\n"
            "\\begin{figure}\\includegraphics{b.png}\\caption{Second.}\\label{fig:two}\\end{figure}\n"
            "\\begin{table}\\caption{Numbers.}\\label{tab:x}\\end{table}"
            "\\begin{equation}\\label{eq:q} z \\end{equation}"
        )
    )
    text = _section(paper, "A")
    assert "Fig.~1" in text.replace("\u00a0", "~") or "Fig. 1" in text
    assert "Figure 2" in text  # \autoref names the kind
    assert "Table~1" in text.replace("\u00a0", "~") or "Table 1" in text
    assert "(eq:q)" in text and " 2," in text  # section B is number 2


def test_a_reference_to_nothing_stays_visible() -> None:
    assert "[fig:ghost]" in _section(
        parse_latex(_doc("\\section{A}See \\ref{fig:ghost}.")), "A"
    )


def test_citations_are_their_keys_and_footnotes_are_dropped() -> None:
    text = _section(
        parse_latex(
            _doc(
                "\\section{A}Known \\cite{a, b} and \\citep[p.~3]{c} \\citet{d}.\\footnote{aside} Done."
            )
        ),
        "A",
    )
    assert "[a, b]" in text and "[c]" in text and "[d]" in text
    assert "aside" not in text and "Done." in text


def test_appendix_sections_are_lettered_for_references() -> None:
    paper = parse_latex(
        _doc(
            "\\section{Main}\\label{m}\\appendix\\section{Extra}\\label{x}\\section{More}see \\autoref{x}, \\ref{m}."
        )
    )
    text = _section(paper, "More")
    assert "Section A" in text and "1" in text


# ---------------------------------------------------------------------------
# Figures, tables, lists
# ---------------------------------------------------------------------------


def test_a_figure_is_a_placeholder_and_a_record() -> None:
    paper = parse_latex(
        _doc(
            "\\section{M}Intro.\n"
            "\\begin{figure}[t]\\centering\\includegraphics[width=\\linewidth]{Figures/arch.pdf}"
            "\\caption{\\textbf{Overview.} The method uses $z_t$ \\cite{k}.}\\label{fig:arch}\\end{figure}\n"
            "Outro."
        )
    )
    text = _section(paper, "M")
    assert "[Figure 1: Overview. The method uses $z_t$ [k].]" in text
    assert "Intro." in text and "Outro." in text and "includegraphics" not in text
    (figure,) = paper.figures
    assert (figure.number, figure.label, figure.files, figure.section) == (
        1,
        "fig:arch",
        ["Figures/arch.pdf"],
        "s1",
    )
    assert figure.caption == "Overview. The method uses $z_t$ [k]."


def test_figure_variants_are_figures() -> None:
    paper = parse_latex(
        _doc(
            "\\section{A}\\begin{figure*}\\includegraphics{a.png}\\caption{Wide.}\\end{figure*}"
            "\\begin{wrapfigure}{r}{0.4\\textwidth}\\includegraphics{b.png}\\caption{Wrapped.}\\end{wrapfigure}"
        )
    )
    assert [(f.number, f.caption, f.files) for f in paper.figures] == [
        (1, "Wide.", ["a.png"]),
        (2, "Wrapped.", ["b.png"]),
    ]
    # The wrapfigure's two arguments did not leak into the text.
    assert "0.4" not in _section(paper, "A") and "{r}" not in _section(paper, "A")


def test_subfigure_captions_belong_to_the_figure_not_to_a_new_one() -> None:
    paper = parse_latex(
        _doc(
            "\\section{A}\\begin{figure}"
            "\\begin{subfigure}{.5\\textwidth}\\includegraphics{l.png}\\caption{Left.}\\end{subfigure}"
            "\\begin{subfigure}{.5\\textwidth}\\includegraphics{r.png}\\caption{Right.}\\end{subfigure}"
            "\\caption{Both.}\\label{fig:both}\\end{figure}"
        )
    )
    (figure,) = paper.figures
    assert figure.caption == "Both. (a) Left. (b) Right." and figure.files == [
        "l.png",
        "r.png",
    ]


def test_a_float_with_no_caption_is_not_numbered() -> None:
    paper = parse_latex(
        _doc(
            "\\section{A}\\begin{figure}\\includegraphics{x.png}\\end{figure}"
            "\\begin{figure}\\includegraphics{y.png}\\caption{Real.}\\end{figure}"
        )
    )
    assert [(f.number, f.caption) for f in paper.figures] == [(1, "Real.")]


def test_tables_and_algorithms_are_named_by_their_captions() -> None:
    text = _section(
        parse_latex(
            _doc(
                "\\section{A}\\begin{table}\\caption{Results $\\uparrow$.}\\begin{tabular}{ll}a&b\\\\c&d\\end{tabular}\\end{table}"
                "\\begin{algorithm}\\caption{Train.}\\begin{algorithmic}\\State go\\end{algorithmic}\\end{algorithm}"
            )
        ),
        "A",
    )
    assert "[Table 1: Results $\\uparrow$.]" in text and "[Algorithm: Train.]" in text
    # The cells and the steps are not in the text: only the placeholders are.
    assert "a&b" not in text and "c&d" not in text and "State" not in text
    assert (
        text.replace("[Table 1: Results $\\uparrow$.]", "")
        .replace("[Algorithm: Train.]", "")
        .strip()
        == ""
    )


def test_lists_keep_their_items_and_descriptions_their_terms() -> None:
    text = _section(
        parse_latex(
            _doc(
                "\\section{A}\\begin{itemize}\\item one \\item two\\end{itemize}"
                "\\begin{enumerate}\\item first \\item second\\end{enumerate}"
                "\\begin{description}\\item[Term] meaning\\end{description}"
            )
        ),
        "A",
    )
    assert (
        "- one\n- two" in text
        and "1. first\n2. second" in text
        and "- **Term** meaning" in text
    )


def test_run_in_headings_and_text_styles() -> None:
    text = _section(
        parse_latex(
            _doc(
                "\\section{A}\\paragraph{Main Contributions.} We \\texttt{code}, \\textbf{bold}, \\emph{it}."
            )
        ),
        "A",
    )
    assert "**Main Contributions.**" in text and "code, bold, it." in text


# ---------------------------------------------------------------------------
# Robustness
# ---------------------------------------------------------------------------


def test_one_unreadable_construct_does_not_cost_the_paper(monkeypatch) -> None:
    """A section that cannot be converted is kept as LaTeX; the others read normally."""
    from paperharness.sources import latex

    original = latex._Text.nodelist_to_text
    calls = {"n": 0}

    def flaky(self, nodes):
        calls["n"] += 1
        if "POISON" in "".join(node.latex_verbatim() for node in nodes):
            raise RuntimeError("boom")
        return original(self, nodes)

    monkeypatch.setattr(latex._Text, "nodelist_to_text", flaky)
    paper = parse_latex(
        _doc("\\section{Bad}POISON \\textbf{x}\n\\section{Good}fine words")
    )
    assert "POISON \\textbf{x}" in _section(paper, "Bad")
    assert _section(paper, "Good") == "fine words"


def test_unbalanced_and_unknown_constructs_do_not_raise() -> None:
    paper = parse_latex(
        _doc("\\section{A}\\unknowncommand{x} {unclosed \\begin{nothing} text")
    )
    assert paper.sections and paper.sections[0].title == "A"
    assert parse_latex("").sections == []


@pytest.mark.parametrize("count", [60])
def test_a_long_paper_is_read_quickly(count: int) -> None:
    import time

    body = "".join(
        f"\\section{{S{i}}}Text $x_{i}$ \\ref{{fig:{i}}}.\n"
        f"\\begin{{figure}}\\includegraphics{{f{i}.png}}\\caption{{C{i}.}}\\label{{fig:{i}}}\\end{{figure}}\n"
        for i in range(count)
    )
    started = time.perf_counter()
    paper = parse_latex(_doc(body))
    assert len(paper.sections) == count and len(paper.figures) == count
    assert time.perf_counter() - started < 20
