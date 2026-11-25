"""What the agent sees after a round: the report, and pictures cut from the render.

The report names every off-band card with how much to add or cut (and about
how many lines that is), where its blank space sits, and its fragment, so the
agent can edit without reopening files. Pictures are cut on demand from the
round's full-resolution render.
"""

from __future__ import annotations

import io
import re
from typing import Any

from figo.poster import limits
from figo.poster.fill import FillRound
from figo.poster.measure import CardFill


def report(result: FillRound, fragments: dict[str, str]) -> str:
    lines = [
        f"# Round {result.index} of {limits.FILL_ROUNDS}",
        "GATE PASSED" if result.passed else f"gate: {len(result.findings)} findings",
    ]
    if result.autofit:
        lines += ["", "## Autofit (done by the harness)"]
        lines += [f"- {note}" for note in result.autofit.values()]
    for card, errors in result.rejected.items():
        lines += ["", f"## cards/{card}.html was rejected (composed empty)"]
        lines += [f"- {e}" for e in errors]
    if result.findings:
        lines += ["", "## Findings", *(f"- {f}" for f in result.findings)]
    if result.oscillation:
        lines += ["", "## Oscillation", *(f"- {o}" for o in result.oscillation)]
    lines += ["", "## Cards"]
    for c in result.cards:
        state = f"{c.verdict}, {c.slack_px:.0f} px blank"
        if not needs_attention(c):
            lines.append(f"- {c.id}: {state}")
            continue
        need = c.need_px
        lines += [
            "",
            f"### {c.id}: {state}, {'add' if need > 0 else 'cut'} {abs(need):.0f} px "
            f"(≈ {abs(need) / c.line_px:.1f} lines of {c.line_px:.0f} px; FULL leaves "
            f"≤ {c.full_slack_px:.0f} px; gap {c.row_gap:.0f} px)",
        ]
        if last := c.last_block:
            lines.append(
                f"{c.padding.y2 - last['bottom']:.0f} px between the bottom of "
                f'<{last["element"]}> "{last["text"]}" and the card\'s bottom padding'
            )
        if text := fragments.get(c.id, "").strip():
            lines += [f"cards/{c.id}.html:", "```html", text, "```"]
    return "\n".join(lines)


def needs_attention(card: CardFill) -> bool:
    """Off the FULL band, or hiding or spreading content: shown with its picture."""
    return card.verdict != "FULL" or bool(card.clipped) or bool(card.voids)


def poster_view(png: bytes) -> bytes:
    """The whole poster, its long edge at FULL_VIEW_LONG_EDGE px."""
    image = _open(png)
    scale = min(1.0, limits.FULL_VIEW_LONG_EDGE / max(image.size))
    return _png(image.resize((round(image.width * scale), round(image.height * scale))))


def card_view(
    png: bytes, card: CardFill, width: int | None = limits.CARD_VIEW_WIDTH
) -> bytes:
    """One card, at most ``width`` px wide (full resolution with ``None``)."""
    box = tuple(
        round(v) for v in (card.card.x, card.card.y, card.card.x2, card.card.y2)
    )
    crop = _open(png).crop(box)
    if width and crop.width > width:
        crop = crop.resize((width, round(crop.height * width / crop.width)))
    return _png(crop)


def region_view(png: bytes, target: str) -> bytes:
    """A box ``x,y,w,h`` of the canvas at full resolution.

    Raises:
        ValueError: If ``target`` is not four integers.
    """
    if not re.fullmatch(r"\d+,\d+,\d+,\d+", target):
        raise ValueError(f"not a box x,y,w,h: {target}")
    x, y, w, h = (int(v) for v in target.split(","))
    return _png(_open(png).crop((x, y, x + w, y + h)))


def _open(png: bytes) -> Any:
    from PIL import Image

    return Image.open(io.BytesIO(png)).convert("RGB")


def _png(image: Any) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()
