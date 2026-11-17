"""A LaTeX project made plain: the main file, comments, includes, and the author's macros.

Every case is a small synthetic project; the three real arXiv papers are exercised
by hand (``docs/roadmap.md`` M3), since the tests never reach the network.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from paperharness.sources.tex_project import (
    MAX_INCLUDE_DEPTH,
    LatexSourceError,
    find_main,
    load_project,
    strip_comments,
)


def _project(tmp_path: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def _doc(body: str, preamble: str = "") -> str:
    return f"\\documentclass{{article}}\n{preamble}\n\\begin{{document}}\n{body}\n\\end{{document}}\n"


# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------


def test_comments_go_but_an_escaped_percent_stays() -> None:
    assert strip_comments("50\\% of it % a note\nnext") == "50\\% of it \nnext"
    # \\ is a line break, so the % after it does start a comment.
    assert strip_comments("a \\\\% note\nb") == "a \\\\\nb"


def test_a_line_that_was_only_a_comment_leaves_no_paragraph_break() -> None:
    text = "first line\n% hidden\nsecond line\n\nnew paragraph"
    assert strip_comments(text) == "first line\nsecond line\n\nnew paragraph"


def test_verbatim_keeps_its_percent_signs() -> None:
    text = "\\begin{verbatim}\nx = 1 % not a comment\n\\end{verbatim}\ny % comment"
    assert "x = 1 % not a comment" in strip_comments(text)
    assert "comment" not in strip_comments(text).split("\\end{verbatim}")[1]


def test_comment_environments_and_iffalse_blocks_hide_their_text() -> None:
    text = "keep \\begin{comment}secret\\end{comment} this"
    assert "secret" not in strip_comments(text) and "keep" in strip_comments(text)
    nested = "a \\iffalse x \\ifx\\a\\b y \\fi z \\fi b"
    assert strip_comments(nested).split() == ["a", "b"]
    assert strip_comments("a \\iffalse never closed").strip() == "a"


# ---------------------------------------------------------------------------
# Finding the main file
# ---------------------------------------------------------------------------


def test_the_readme_names_the_main_file(tmp_path: Path) -> None:
    root = _project(
        tmp_path,
        {
            "a.tex": _doc("A"),
            "b.tex": _doc("B"),
            "00README.json": json.dumps(
                {
                    "sources": [
                        {"usage": "toplevel", "filename": "b.tex"},
                        {"usage": "ignore", "filename": "a.tex"},
                    ]
                }
            ),
        },
    )
    assert find_main(root) == "b.tex"


def test_without_a_readme_the_main_file_is_the_one_nobody_includes(
    tmp_path: Path,
) -> None:
    root = _project(
        tmp_path,
        {
            "paper.tex": _doc("\\input{appendix}"),
            "appendix.tex": _doc("standalone appendix that compiles alone"),
            "notes.txt": "x",
        },
    )
    assert find_main(root) == "paper.tex"


def test_one_file_with_no_document_environment_is_still_the_paper(
    tmp_path: Path,
) -> None:
    assert find_main(_project(tmp_path, {"only.tex": "just text"})) == "only.tex"


def test_a_commented_begin_document_does_not_make_a_main_file(tmp_path: Path) -> None:
    root = _project(
        tmp_path, {"old.tex": "% \\begin{document}\n", "real.tex": _doc("x")}
    )
    assert find_main(root) == "real.tex"


def test_nothing_to_read_is_an_error_that_says_so(tmp_path: Path) -> None:
    with pytest.raises(LatexSourceError, match="no .tex file"):
        find_main(_project(tmp_path, {"notes.txt": "x"}))
    with pytest.raises(LatexSourceError, match="00README.json"):
        find_main(_project(tmp_path / "p", {"a.tex": "x", "b.tex": "y"}))


def test_a_bad_readme_falls_back_to_looking(tmp_path: Path) -> None:
    root = _project(tmp_path, {"m.tex": _doc("x"), "00README.json": "{not json"})
    assert find_main(root) == "m.tex"
    (root / "00README.json").write_text(json.dumps({"sources": ["m.tex", 3]}))
    assert find_main(root) == "m.tex"


# ---------------------------------------------------------------------------
# Includes
# ---------------------------------------------------------------------------


def test_includes_are_replaced_by_the_files_they_name(tmp_path: Path) -> None:
    root = _project(
        tmp_path,
        {
            "main.tex": _doc(
                "Intro.\n\\input{sections/method}\n\\include{results.tex}"
            ),
            "sections/method.tex": "Method text. \\input{sections/detail}",
            "sections/detail.tex": "Detail.",
            "results.tex": "Results.",
        },
    )
    project = load_project(root)
    assert "Method text. \nDetail." in project.text.replace("\n\n", "\n")
    assert "Results." in project.text
    assert project.included == [
        "sections/method.tex",
        "sections/detail.tex",
        "results.tex",
    ]


def test_includegraphics_and_inputenc_are_not_includes(tmp_path: Path) -> None:
    """Regression: ``\\include`` matched the front of ``\\includegraphics``."""
    root = _project(
        tmp_path,
        {
            "main.tex": _doc(
                "\\includegraphics[width=3cm]{graphics}\n\\includeonly{x}",
                "\\usepackage[utf8]{inputenc}",
            ),
            "graphics.tex": "WRONGLY INCLUDED",
        },
    )
    project = load_project(root)
    assert "WRONGLY INCLUDED" not in project.text and project.included == []
    assert "\\includegraphics[width=3cm]{graphics}" in project.text


def test_a_commented_input_is_not_followed(tmp_path: Path) -> None:
    root = _project(
        tmp_path, {"main.tex": _doc("% \\input{old}\nkept"), "old.tex": "OLD"}
    )
    assert "OLD" not in load_project(root).text


def test_an_include_outside_the_project_is_never_read(tmp_path: Path) -> None:
    secret = tmp_path / "secret.tex"
    secret.write_text("TOP SECRET")
    project_dir = tmp_path / "project"
    root = _project(
        project_dir,
        {
            "main.tex": _doc(
                f"\\input{{../secret}}\n\\input{{{secret}}}\n\\input{{/etc/hostname}}"
            )
        },
    )
    assert "TOP SECRET" not in load_project(root).text


def test_a_link_out_of_the_project_is_not_followed(tmp_path: Path) -> None:
    outside = tmp_path / "outside.tex"
    outside.write_text("OUTSIDE")
    root = _project(tmp_path / "p", {"main.tex": _doc("\\input{link}")})
    os.symlink(outside, root / "link.tex")
    assert "OUTSIDE" not in load_project(root).text


def test_a_cycle_and_a_missing_file_are_handled(tmp_path: Path) -> None:
    cyclic = _project(
        tmp_path / "c",
        {"main.tex": _doc("\\input{a}"), "a.tex": "\\input{b}", "b.tex": "\\input{a}"},
    )
    with pytest.raises(LatexSourceError, match="cycle"):
        load_project(cyclic)
    missing = _project(
        tmp_path / "m", {"main.tex": _doc("before \\input{generated} after")}
    )
    assert (
        "before" in load_project(missing).text
    )  # a missing file is left out, not fatal


def test_a_runaway_nesting_stops(tmp_path: Path) -> None:
    files = {f"n{i}.tex": f"\\input{{n{i + 1}}}" for i in range(MAX_INCLUDE_DEPTH + 5)}
    files["main.tex"] = _doc("\\input{n0}")
    with pytest.raises(LatexSourceError, match="nests more than"):
        load_project(_project(tmp_path, files))


def test_a_subfile_contributes_only_its_document(tmp_path: Path) -> None:
    root = _project(
        tmp_path,
        {
            "main.tex": _doc("\\subfile{part}"),
            "part.tex": "\\documentclass[main]{subfiles}\n" + _doc("PART BODY"),
        },
    )
    text = load_project(root).text
    assert "PART BODY" in text and "subfiles" not in text


def test_a_hostile_file_name_does_not_crash(tmp_path: Path) -> None:
    root = _project(
        tmp_path, {"main.tex": _doc("\\input{" + "x" * 5000 + "}\nstill here")}
    )
    assert "still here" in load_project(root).text


def test_latin1_sources_are_read(tmp_path: Path) -> None:
    root = tmp_path
    (root / "main.tex").write_bytes(_doc("caf\xe9 na\xefve").encode("latin-1"))
    assert "café naïve" in load_project(root).text


# ---------------------------------------------------------------------------
# The author's macros
# ---------------------------------------------------------------------------


def _expanded(tmp_path: Path, preamble: str, body: str) -> str:
    return load_project(_project(tmp_path, {"main.tex": _doc(body, preamble)})).text


def test_macros_without_arguments_are_expanded_in_text_and_math(tmp_path: Path) -> None:
    text = _expanded(
        tmp_path,
        "\\newcommand{\\ours}{NoPA\\xspace}\\newcommand{\\R}{\\mathbb{R}}",
        "\\ours{} works. \\ours is fast. $x\\in\\R^d$ and \\Rightarrow stays.",
    )
    assert "NoPA works. NoPA is fast." in text
    assert (
        "$x\\in\\mathbb{R}^d$" in text and "\\Rightarrow" in text
    )  # \R did not eat \Rightarrow
    assert "\\newcommand" not in text and "\\xspace" not in text


def test_macros_with_arguments_and_defaults(tmp_path: Path) -> None:
    text = _expanded(
        tmp_path,
        "\\newcommand{\\figref}[1]{Fig.~\\ref{#1}}\\newcommand{\\pair}[2][x]{(#1,#2)}\\def\\twice#1{#1#1}",
        "\\figref{fig:a} \\pair{b} \\pair[a]{b} \\twice{ab} \\twice c",
    )
    assert "Fig.~\\ref{fig:a}" in text and "(x,b)" in text and "(a,b)" in text
    assert "abab" in text and "cc" in text


def test_a_math_operator_declaration_becomes_an_operator(tmp_path: Path) -> None:
    text = _expanded(
        tmp_path,
        "\\DeclareMathOperator{\\proj}{proj}\\DeclareMathOperator*{\\argmax}{arg\\,max}",
        "$\\proj(x)$ $\\argmax_k p_k$",
    )
    assert "\\operatorname{proj}(x)" in text and "\\operatorname*{arg\\,max}_k" in text


def test_macros_that_use_macros_are_expanded_through(tmp_path: Path) -> None:
    text = _expanded(tmp_path, "\\newcommand{\\a}{\\b!}\\newcommand{\\b}{B}", "\\a")
    assert "B!" in text


def test_macros_that_change_typesetting_are_not_content(tmp_path: Path) -> None:
    text = _expanded(
        tmp_path,
        "\\renewcommand{\\figurename}{Fig.}\\makeatletter\\newcommand\\foo@bar{x}\\makeatother\\newcommand{\\keep}{K}",
        "\\keep \\figurename",
    )
    assert (
        "K" in text and "\\figurename" in text
    )  # structural name left alone, not replaced by "Fig."


def test_a_macro_cycle_and_a_macro_bomb_end_in_an_error_or_a_stop(
    tmp_path: Path,
) -> None:
    cyclic = _expanded(
        tmp_path / "c", "\\newcommand{\\a}{\\b}\\newcommand{\\b}{\\a}", "\\a"
    )
    assert "\\" in cyclic  # gave up, kept the text
    preamble = (
        "\\newcommand{\\x}{"
        + "y" * 1000
        + "}\\newcommand{\\a}[1]{#1#1#1#1#1#1#1#1#1#1}"
    )
    # Each round expands one nesting level and multiplies the text by ten; nine
    # levels outgrow the limit within the rounds that are allowed.
    bomb = "\\a{" * 9 + "\\x" + "}" * 9
    with pytest.raises(LatexSourceError, match="macro"):
        _expanded(tmp_path / "b", preamble, bomb)


def test_a_malformed_definition_is_left_alone(tmp_path: Path) -> None:
    text = _expanded(tmp_path, "\\newcommand{\\broken", "plain text \\def")
    assert "plain text" in text


def test_a_local_style_file_may_define_macros(tmp_path: Path) -> None:
    root = _project(
        tmp_path,
        {
            "main.tex": _doc(
                "\\method is new", "\\usepackage{mymacros}\\usepackage{amsmath}"
            ),
            "mymacros.sty": "\\newcommand{\\method}{TinyLoop}% a comment\n",
        },
    )
    assert "TinyLoop is new" in load_project(root).text
