"""One round of the fill loop (design §21.7): measure, close small gaps, judge, record.

A round measures the fragments as they are when it starts, so the state it
records is exactly what it measured even while the agent's writes land (pi
runs one response's calls in parallel). It then lets the harness close small
gaps itself (autofit: a card's block gap, within bounds, taken back when it
does not help), judges the page, and warns about cards that oscillate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from figo.poster import limits
from figo.poster.compile import compose
from figo.poster.gate import judge
from figo.poster.measure import CardFill, PosterRender, print_poster, render_poster
from figo.poster.pack import PosterPack


@dataclass
class FillRound:
    index: int
    cards: list[CardFill]
    findings: list[str]
    #: Fragments composed empty for using what they may not, by card.
    rejected: dict[str, list[str]]
    #: What autofit changed (or took back), by card.
    autofit: dict[str, str] = field(default_factory=dict)
    oscillation: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.findings and not self.rejected


def run_round(run: PosterPack, renderer: Any) -> FillRound:
    fragments = run.fragments()
    measured, rejected = _measure(run, fragments, renderer)
    gaps = autofit(measured.cards)
    notes = {card: note for card, (_, note) in gaps.items()}
    if gaps:
        before = {c.id: c for c in measured.cards}
        run.set_levers({card: {"gap": gap} for card, (gap, _) in gaps.items()})
        measured, rejected = _measure(run, fragments, renderer)
        # A gap that left a blank band, or moved nothing (a card sized by its
        # content grows with it), is taken back: such a card needs content.
        undo = [
            c.id for c in measured.cards
            if c.id in gaps and (c.voids or abs(c.need_px) > abs(before[c.id].need_px) / 2)
        ]  # fmt: skip
        if undo:
            run.set_levers({card: {"gap": before[card].row_gap} for card in undo})
            for card in undo:
                notes[card] += (
                    " — taken back: it left a blank band inside the card, or had no "
                    "effect (the card grows with its content); fill it with content"
                )
            measured, rejected = _measure(run, fragments, renderer)
    findings = judge(run.page, measured.cards, run.spec(), fragments)
    history = run.record({
        "round": len(run.history()) + 1,
        "need": {c.id: round(c.need_px, 1) for c in measured.cards},
        "side": {c.id: side(c) for c in measured.cards},
        "state": run.state(fragments),
    })  # fmt: skip
    index = len(history)
    run.save_revision(
        index, fragments, measured.png, [_summary(c) for c in measured.cards]
    )
    return FillRound(index, measured.cards, findings, rejected, notes, oscillation(history))


def print_page(run: PosterPack, renderer: Any) -> Any:
    """The current fragments and levers, composed and printed to PDF."""
    page, _ = compose(run.template, run.fragments(), run.levers(), run.figures)
    run.page.write_text(page, encoding="utf-8")
    return print_poster(renderer, run.page)


def _measure(
    run: PosterPack, fragments: dict[str, str], renderer: Any
) -> tuple[PosterRender, dict[str, list[str]]]:
    page, rejected = compose(run.template, fragments, run.levers(), run.figures)
    run.page.write_text(page, encoding="utf-8")
    return render_poster(renderer, run.page), rejected


def autofit(cards: list[CardFill]) -> dict[str, tuple[float, str]]:
    """The block gap that would close each card's small gap to the FULL band.

    Only within AUTOFIT_MAX_PX and the gap lever's range; a larger gap is the
    agent's to fill with content. Returns (gap, note) by card.
    """
    low, high = limits.CARD_LEVERS["gap"]
    out = {}
    for c in cards:
        inked = [b for b in c.blocks if b["bottom"] is not None]
        if not c.need_px or abs(c.need_px) > limits.AUTOFIT_MAX_PX or len(inked) < 2:
            continue
        count = len(c.blocks) - 1
        gap = round(min(high, max(low, c.row_gap + c.need_px / count)), 1)
        if abs(gap - c.row_gap) >= 0.5:
            out[c.id] = (gap, f"card '{c.id}': gap {c.row_gap:.0f} → {gap:.0f} px "
                              f"({(gap - c.row_gap) * count:+.0f} px over {count} gaps)")  # fmt: skip
    return out


def side(card: CardFill) -> int:
    """Below the FULL band (-1), in it (0), or past it (1)."""
    return {"FULL": 0, "SPARSE": -1, "EMPTY": -1}.get(card.verdict, 1)


def oscillation(history: list[dict[str, Any]]) -> list[str]:
    """Cards whose recent edits cross the FULL band or stop approaching it.

    Only rounds in which the card itself changed count: a card nobody touched
    has not failed to approach. A card back in the band needs no warning.
    """
    out = []
    for card in history[-1]["need"]:
        changed = [
            (h["need"][card], h["side"][card])
            for i, h in enumerate(history)
            if i == 0 or h["state"].get(card) != history[i - 1]["state"].get(card)
        ]
        recent = changed[-limits.OSCILLATION_WINDOW :]
        if len(recent) < 2 or recent[-1][1] == 0:
            continue
        trail = " → ".join(f"{need:+.0f} px" for need, _ in recent)
        pairs = list(zip(recent, recent[1:], strict=False))
        crossings = [(a, b) for a, b in pairs if a[1] * b[1] < 0]
        # One overshoot on the way in from far is convergence, not oscillation:
        # flag a crossing that left the card farther off than before, or two.
        if len(crossings) >= 2 or any(abs(b[0]) >= abs(a[0]) for a, b in crossings):
            out.append(
                f"card '{card}' crossed the FULL band over its last edits ({trail}): "
                f"your edits move it more than the band is wide; use a lever or a "
                f"smaller edit"
            )
        elif len(recent) == limits.OSCILLATION_WINDOW and all(
            abs(b[0]) >= abs(a[0]) - 1 for a, b in pairs
        ):
            out.append(
                f"card '{card}' has not moved toward the FULL band over its last "
                f"{len(recent)} edits ({trail})"
            )
    return out


def _summary(c: CardFill) -> dict[str, Any]:
    """What a revision keeps of a card's measurement, for a person reading it."""
    return {
        "id": c.id, "verdict": c.verdict, "slack_px": round(c.slack_px, 1),
        "need_px": round(c.need_px, 1), "card": [c.card.x, c.card.y, c.card.w, c.card.h],
        "line_px": c.line_px, "row_gap": c.row_gap, "figure_fill": c.figure_fill,
        "voids": [round(gap) for _, _, gap in c.voids], "clipped": c.clipped,
        "min_font": c.min_font,
    }  # fmt: skip
