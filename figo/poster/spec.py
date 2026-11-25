"""The frozen poster spec, and the gate's check of the cards against it (design §21.3, §21.5).

``poster_spec.json`` is written once, confirmed by the user, and never changed
in the fill loop. Per section (a card of the template, by the same id) it
holds the claims to make, the figures to show, and a capacity contract::

    {"sections": [
      {"id": "problem",
       "claims": [{"id": "train-memory", "text": "...", "numbers": ["O(L×T)"]}],
       "figures": ["fig2.png"],
       "words": [60, 140],
       "bullets_max": 4}
    ]}

A card shows a claim by marking the element that makes it with
``data-spec-id="<claim id>"``; every number the claim lists must appear in that
element's text, verbatim. Words count the card's visible text, captions
included. The geometry checks (fill, clipping) say whether a card fits; these
say whether it says what was agreed, no less and not padded past its range.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

WORD_RE = re.compile(r"[A-Za-z0-9][\w.%×+-]*")
# Tags whose text a reader does not see.
_VOID = {"br", "img", "hr", "wbr"}


@dataclass(frozen=True)
class Claim:
    id: str
    text: str
    numbers: tuple[str, ...] = ()


@dataclass(frozen=True)
class Section:
    id: str
    claims: tuple[Claim, ...]
    figures: tuple[str, ...]
    words: tuple[int, int]
    bullets_max: int | None = None


@dataclass(frozen=True)
class PosterSpec:
    sections: tuple[Section, ...]

    def section(self, card: str) -> Section | None:
        return next((s for s in self.sections if s.id == card), None)


def load_spec(path: Path) -> PosterSpec:
    """Read and validate ``poster_spec.json``.

    Raises:
        ValueError: If a field is missing or malformed, or an id repeats.
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    sections = []
    seen: set[str] = set()
    for item in raw.get("sections", []):
        claims = tuple(
            Claim(c["id"], c["text"], tuple(c.get("numbers", ())))
            for c in item.get("claims", [])
        )
        for key in [item["id"], *(c.id for c in claims)]:
            if key in seen:
                raise ValueError(f"id '{key}' appears twice in the poster spec")
            seen.add(key)
        low, high = item["words"]
        if not 0 <= low <= high:
            raise ValueError(f"section '{item['id']}': words must be [low, high]")
        sections.append(
            Section(
                id=item["id"],
                claims=claims,
                figures=tuple(item.get("figures", ())),
                words=(int(low), int(high)),
                bullets_max=item.get("bullets_max"),
            )
        )
    if not sections:
        raise ValueError("the poster spec has no sections")
    return PosterSpec(tuple(sections))


class _Card(HTMLParser):
    """The visible words, list items, images, and spec-marked elements' text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.words = 0
        self.bullets = 0
        self.images: list[str] = []
        self.marked: dict[str, str] = {}
        self._open: list[tuple[str, str | None]] = []  # (tag, spec id)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "li":
            self.bullets += 1
        if tag == "img":
            self.images.append(Path(a.get("src") or "").name)
        if tag in _VOID:
            return
        spec_id = a.get("data-spec-id")
        if spec_id:
            self.marked.setdefault(spec_id, "")
        self._open.append((tag, spec_id))

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self._open) - 1, -1, -1):
            if self._open[i][0] == tag:
                del self._open[i:]
                break

    def handle_data(self, data: str) -> None:
        self.words += len(WORD_RE.findall(data))
        for _, spec_id in self._open:
            if spec_id:
                self.marked[spec_id] += data


def spec_findings(spec: PosterSpec, cards: dict[str, str]) -> list[str]:
    """What the cards' fragments miss or overdo against the spec.

    Args:
        cards: Each card's fragment HTML, by card id.
    """
    out = []
    for section in spec.sections:
        name = f"card '{section.id}'"
        if section.id not in cards:
            out.append(f"{name} is in the spec but not in the template")
            continue
        parser = _Card()
        parser.feed(cards[section.id])
        parser.close()
        low, high = section.words
        if parser.words < low:
            out.append(
                f"{name} has {parser.words} words; the spec asks for at least {low} "
                f"(add {low - parser.words})"
            )
        elif parser.words > high:
            out.append(
                f"{name} has {parser.words} words; the spec allows at most {high} "
                f"(cut {parser.words - high})"
            )
        if section.bullets_max is not None and parser.bullets > section.bullets_max:
            out.append(
                f"{name} has {parser.bullets} bullets; the spec allows "
                f"{section.bullets_max}"
            )
        for claim in section.claims:
            if claim.id not in parser.marked:
                out.append(
                    f"{name} does not make claim '{claim.id}' (\"{_clip(claim.text)}\"): "
                    f'mark the element that makes it with data-spec-id="{claim.id}"'
                )
                continue
            text = parser.marked[claim.id]
            missing = [n for n in claim.numbers if n not in text]
            if missing:
                out.append(
                    f"{name}'s claim '{claim.id}' lacks {', '.join(missing)} "
                    f"(the spec's numbers, verbatim)"
                )
        for figure in section.figures:
            if figure not in parser.images:
                out.append(
                    f"{name} does not show figures/{figure}, which the spec puts there"
                )
        known = {c.id for c in section.claims}
        for spec_id in parser.marked:
            if spec_id not in known:
                out.append(
                    f'{name} marks data-spec-id="{spec_id}", which is not one of its '
                    f"claims ({', '.join(sorted(known)) or 'none'})"
                )
    return out


def _clip(text: str, size: int = 60) -> str:
    return text if len(text) <= size else text[: size - 1] + "…"
