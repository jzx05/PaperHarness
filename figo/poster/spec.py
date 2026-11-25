"""The frozen poster spec (design §21.3, §21.5).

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
from dataclasses import dataclass
from pathlib import Path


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
