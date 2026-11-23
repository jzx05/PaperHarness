"""Finding the exemplars that fit a new figure.

Text first, then the labels. BM25 scores each exemplar's caption and method
text against the query (the new figure's summary); exemplars of the asked
topic come first, and only when there are too few does the search widen to
the whole library; a matching structure adds a bonus, since a figure's
composition is what an exemplar mostly lends. With palettes the user likes
(:mod:`figo.library.look`), that text ranking is fused with a second one, by
how close each figure's palette is to the nearest liked one. The ranking is
a shortlist: an agent looks at the pictures (:func:`contact_sheet`) and picks.

BM25 needs no model and no network; a vector search can replace
:func:`search` behind the same signature.
"""

from __future__ import annotations

import io
import math
import re
from collections import Counter
from collections.abc import Iterable, Sequence

from figo.library.look import Palette, nearest
from figo.library.store import Exemplar, Library

#: BM25 parameters: term saturation and length normalization (the usual values).
K1, B = 1.5, 0.75
#: Score added for the asked structure, as a share of the best text score.
STRUCTURE_BONUS = 0.5
#: Fewest exemplars of the asked topic before the search widens to all.
MIN_IN_TOPIC = 6
#: Rank offset of reciprocal-rank fusion: the usual 60, so a ranking's first
#: places outweigh its tail without drowning the other ranking.
RRF = 60
#: The palette ranking's weight against the text's 1. At 0.5 the shortlist
#: keeps most of its structure and topic (structure 0.944 -> 0.903, topic
#: 0.46 -> 0.41) while the liked colors move up (``docs/retrieval.md``).
LIKED_WEIGHT = 0.5
#: Words too common in method text to tell figures apart.
STOP = set(
    "the a an of and or to in on for with by from is are we our this that as at be "
    "it its which each into using use used via over then than can figure fig method "
    "model section".split()
)


def search_pool(
    library: Library, *, exclude_papers: Iterable[str] = ()
) -> list[Exemplar]:
    """The figures a session may use: reviewed and kept, none from the excluded
    papers (the paper being drawn, so a benchmark run never sees its answer)."""
    excluded = {_normal(title) for title in exclude_papers if title}
    return [e for e in library.usable() if _normal(e.paper) not in excluded]


def search(
    library: Library,
    query: str,
    *,
    topic: str | None = None,
    structure: str | None = None,
    exclude_papers: Iterable[str] = (),
    liked: Sequence[Palette] = (),
    limit: int = 12,
) -> list[Exemplar]:
    """The ``limit`` exemplars that best fit ``query``.

    Args:
        topic: Prefer exemplars with this topic (primary or secondary).
        structure: Rank exemplars with this structure higher.
        exclude_papers: Titles whose figures must not come back: the paper
            being drawn, so a benchmark run never sees its own answer.
        liked: Palettes of the pictures the user likes; figures colored like
            one of them move up.
    """
    pool = search_pool(library, exclude_papers=exclude_papers)
    if topic:
        in_topic = [e for e in pool if topic in e.topics]
        pool = in_topic if len(in_topic) >= MIN_IN_TOPIC else pool
    # The analysis says how a figure is drawn, so a query may ask for a look
    # ("pale cards with shadows") as well as for a method.
    documents = [_tokens(f"{e.caption} {e.text} {e.analysis}") for e in pool]
    scores = _bm25(_tokens(query), documents)
    best = max(scores, default=0.0) or 1.0
    ranked = sorted(
        zip(pool, scores, strict=True),
        key=lambda item: (
            -(
                item[1]
                + (
                    STRUCTURE_BONUS * best
                    if structure and item[0].structure == structure
                    else 0.0
                )
            )
        ),
    )
    text = [exemplar for exemplar, _ in ranked]
    return _with_liked(text, liked)[:limit] if liked else text[:limit]


def _with_liked(text: list[Exemplar], liked: Sequence[Palette]) -> list[Exemplar]:
    """``text`` fused by rank with the order of palette closeness to ``liked``.
    A figure whose palette is not read yet (``figo library index``) comes last
    in that order."""
    colors = sorted(
        text, key=lambda e: nearest(e.palette, liked) if e.palette else float("inf")
    )
    places = {e.id: 1 / (RRF + n) for n, e in enumerate(text)}
    for n, e in enumerate(colors):
        places[e.id] += LIKED_WEIGHT / (RRF + n)
    return sorted(text, key=lambda e: -places[e.id])


def contact_sheet(
    library: Library, exemplars: Sequence[Exemplar], *, columns: int = 4, first: int = 1
) -> bytes:
    """The exemplars' figures in a grid, each tagged with its number in the
    list (counting from ``first``), as one PNG an agent can look at in one go."""
    from PIL import Image, ImageDraw, ImageFont

    cell, pad = 400, 12
    rows = max(1, math.ceil(len(exemplars) / columns))
    sheet = Image.new("RGB", (columns * cell, rows * cell), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(28)
    for index, exemplar in enumerate(exemplars):
        x, y = (index % columns) * cell, (index // columns) * cell
        picture = Image.open(library.image_path(exemplar.id)).convert("RGB")
        picture.thumbnail((cell - 2 * pad, cell - 2 * pad - 30))
        sheet.paste(picture, (x + pad, y + pad + 30))
        draw.text(
            (x + pad, y + 4), f"{index + first}. {exemplar.id}", fill="black", font=font
        )
    buffer = io.BytesIO()
    sheet.save(buffer, format="PNG")
    return buffer.getvalue()


def _bm25(query: list[str], documents: list[list[str]]) -> list[float]:
    if not documents:
        return []
    average = sum(map(len, documents)) / len(documents) or 1.0
    frequency = Counter(word for doc in documents for word in set(doc))
    count = len(documents)
    scores = []
    for doc in documents:
        terms = Counter(doc)
        score = 0.0
        for word in set(query):
            if word not in terms:
                continue
            idf = math.log(
                1 + (count - frequency[word] + 0.5) / (frequency[word] + 0.5)
            )
            tf = terms[word]
            score += idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * len(doc) / average))
        scores.append(score)
    return scores


def _tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z][a-z0-9-]+", text.lower()) if w not in STOP]


def _normal(title: str) -> str:
    """A title compared ignoring case, punctuation, and a ``.pdf`` suffix."""
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"\.pdf$", "", title.lower())).strip()
