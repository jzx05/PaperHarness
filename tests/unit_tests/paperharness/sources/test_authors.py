"""Authors from LaTeX: the two readable template families, and the honest empty answer."""

from __future__ import annotations

import pytest

from paperharness.sources.authors import parse_authors


def _pairs(source: str) -> list[tuple[str, str]]:
    return [(author.name, author.affiliation) for author in parse_authors(source)]


def test_llncs_authors_get_the_institutes_their_numbers_name() -> None:
    source = (
        "\\author{Ann Lee\\inst{1}\\orcidID{0000-0001-0002-0003} \\and Bo Wu\\inst{1,2} \\and Cy Ng\\inst{2}}"
        "\\institute{Dept of CS, Univ A\\\\\\email{a@b.c} \\and Lab B, Univ B}"
    )
    assert _pairs(source) == [
        ("Ann Lee", "Dept of CS, Univ A"),
        ("Bo Wu", "Dept of CS, Univ A; Lab B, Univ B"),
        ("Cy Ng", "Lab B, Univ B"),
    ]


def test_one_institute_serves_authors_without_numbers() -> None:
    source = "\\author{Ann Lee \\and Bo Wu}\\institute{Univ A}"
    assert _pairs(source) == [("Ann Lee", "Univ A"), ("Bo Wu", "Univ A")]


def test_neurips_blocks_name_first_and_affiliate_after() -> None:
    source = (
        "\\author{Ann Lee \\\\ Dept of CS \\\\ Univ A \\\\ \\texttt{ann@a.org} \\And "
        "Bo Wu \\\\ Lab B \\\\ Univ B \\AND Cy Ng \\\\ Univ C}"
    )
    assert _pairs(source) == [
        ("Ann Lee", "Dept of CS, Univ A"),
        ("Bo Wu", "Lab B, Univ B"),
        ("Cy Ng", "Univ C"),
    ]


def test_the_last_definition_wins_as_in_tex() -> None:
    source = "\\author{First Author}\\author{Real Person \\\\ Real Univ}"
    assert _pairs(source) == [("Real Person", "Real Univ")]


@pytest.mark.parametrize(
    "source",
    [
        # Template filler that was never replaced.
        "\\author{First Author\\inst{1} \\and Second Author\\inst{2}}\\institute{Univ \\and Springer Heidelberg}",
        "\\author{Anonymous Authors \\\\ Anonymous Institution}",
        "\\author{Author Name \\\\ Your Institution}",
        # One real author next to a filler one: the whole result is distrusted.
        "\\author{Real Person\\inst{1} \\and Second Author\\inst{1}}\\institute{Univ A}",
        # Families this module does not read.
        "\\author{\\IEEEauthorblockN{Ann Lee}\\IEEEauthorblockA{Univ A}}",
        # No author at all, and nothing sensible inside.
        "\\section{Only}text",
        "\\author{}",
        "\\author{\\email{a@b.c}}",
    ],
)
def test_filler_and_unreadable_templates_give_no_authors(source: str) -> None:
    assert parse_authors(source) == []


def test_an_unbalanced_author_block_does_not_raise() -> None:
    assert parse_authors("\\author{Ann Lee \\and ") == []


def test_accents_and_markers_are_cleaned_from_names() -> None:
    source = '\\author{Fran\\c{c}ois M\\"uller$^1$ \\and Zo\\"e K.$^{2}$}\\institute{U}'
    assert [a.name for a in parse_authors(source)] == ["François Müller", "Zoë K."]
