"""The gate: what is wrong with the poster, each finding naming the card and amount.

Three sources, in the order a reader is hurt by them: geometry (overflow,
hidden ink, blank, spread, small text; from the browser's measurements), the
page's static lint, and the frozen spec (claims, numbers, figures, words).
The poster passes when the list is empty.
"""

from __future__ import annotations

from pathlib import Path

from figo.poster import limits
from figo.poster.lint import lint_poster
from figo.poster.measure import CardFill
from figo.poster.spec import PosterSpec, spec_findings


def judge(
    page: Path,
    cards: list[CardFill],
    spec: PosterSpec | None,
    fragments: dict[str, str],
) -> list[str]:
    """Every finding, ordered: lost content first, then underfill, then the rest."""
    findings = fill_findings(cards) + lint_poster(page)
    if spec is not None:
        findings += spec_findings(spec, fragments)
    return sorted(findings, key=_rank)


def _rank(finding: str) -> int:
    if any(word in finding for word in ("OVERFLOW", "SPILLAGE", " hides ")):
        return 0
    return 1 if (" is EMPTY" in finding or " is SPARSE" in finding) else 2


def fill_findings(cards: list[CardFill]) -> list[str]:
    """What is wrong with the cards' geometry, naming the card and the pixels."""
    out = []
    for c in cards:
        name = f"card '{c.id}'" if c.id else "a card without data-section"
        if c.verdict != "FULL":
            change = (
                f"cut {-c.need_px:.0f} px"
                if c.need_px < 0
                else f"add {c.need_px:.0f} px"
            )
            where = (
                f"leaves {c.slack_px:.0f} px blank at its bottom"
                if c.slack_px > 0
                else f"runs {-c.slack_px:.0f} px past its padding"
            )
            out.append(
                f"{name} is {c.verdict}: its content {where} (FULL leaves at most "
                f"{c.full_slack_px:.0f} px; {change})"
            )
        if c.painted_bottom is not None:
            past = c.painted_bottom - c.padding.y2
            if past > limits.PADDING_TOLERANCE_PX:
                out.append(
                    f"{name} has a painted block {past:.0f} px into its bottom padding"
                )
        for above, below, gap in c.voids:
            out.append(
                f"{name} has {gap:.0f} px blank between <{above['element']}> "
                f'"{above["text"][:24]}" and <{below["element"]}> "{below["text"][:24]}" '
                f"(at most {limits.INNER_VOID_LINES * c.line_px:.0f} px, "
                f"{limits.INNER_VOID_LINES:g} lines): the card is spread, not filled; "
                f"give it content or a smaller gap"
            )
        fill = c.figure_fill
        if fill is not None and fill < limits.FIGURE_MIN_FILL:
            out.append(
                f"{name}'s figure {c.figure['src']} spans {fill:.1%} of the card on its "
                f"larger axis (at least {limits.FIGURE_MIN_FILL:.0%})"
            )
        if c.min_font and c.min_font["px"] < limits.MIN_TEXT_PX - 0.5:
            out.append(
                f'{name} sets "{c.min_font["text"]}" at {c.min_font["px"]:.0f} px '
                f"(at least {limits.MIN_TEXT_PX:.0f} px)"
            )
        for clip in c.clipped:
            # The card clipping its own overflow is the OVERFLOW reported above.
            if clip.get("self") and c.verdict in ("OVERFLOW", "SPILLAGE"):
                continue
            out.append(
                f"{name} hides {clip['px']:.0f} px of {clip['element']} "
                f'("{clip["text"]}") behind its overflow'
            )
    return out
