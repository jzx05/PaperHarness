"""Palettes: figures colored like the ones the user likes move up the search."""

from __future__ import annotations

import io
from pathlib import Path

from figo.library import look
from figo.library.search import search
from figo.library.store import Exemplar, Library


def _png(*colors: tuple[int, int, int]) -> bytes:
    """A white picture with one band of each color."""
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (300, 100), "white")
    pen = ImageDraw.Draw(image)
    for n, color in enumerate(colors):
        pen.rectangle([20 + 90 * n, 20, 90 + 90 * n, 80], fill=color)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


BLUE, ORANGE, PALE_BLUE = (40, 90, 220), (240, 140, 30), (200, 220, 250)


def test_a_palette_counts_hues_not_paper_or_ink() -> None:
    blue = look.palette(_png(BLUE))
    assert len(blue) == look.HUES * look.BANDS and abs(sum(blue) - 1) < 1e-3
    # White paper and black ink carry no hue: a caption does not change it.
    assert look.distance(blue, look.palette(_png(BLUE, (0, 0, 0)))) < 0.01
    # A pale fill of the same hue is a different band, an orange another hue.
    assert look.distance(blue, look.palette(_png(PALE_BLUE))) == 1.0
    assert look.distance(blue, look.palette(_png(ORANGE))) == 1.0
    # Each liked palette draws in its own kind: the nearest one counts.
    orange = look.palette(_png(ORANGE))
    assert look.nearest(blue, [orange, blue]) == 0.0
    assert look.palette(_png()) == [0.0] * 24  # no color at all


def _library(root: Path) -> Library:
    """Two figures that fit the query alike, one orange and one blue, and three
    half-blue ones that fit it less: by color, blue, the halves, then orange."""
    library = Library(root / "library")
    library.add(Exemplar("a/orange", "A", "encoder decoder pipeline", review="keep"),
                _png(ORANGE))  # fmt: skip
    library.add(Exemplar("a/blue", "B", "encoder decoder pipeline", review="keep"),
                _png(BLUE))  # fmt: skip
    for n in range(3):
        library.add(Exemplar(f"a/other-{n}", f"C{n}", "encoder graph network",
                             review="keep"), _png(BLUE, ORANGE))  # fmt: skip
    assert look.index(library) == 5 and look.index(library) == 0  # read once
    return Library(library.root)


def test_liked_colors_lift_a_figure_but_text_still_leads(tmp_path: Path) -> None:
    library = _library(tmp_path)
    plain = [e.id for e in search(library, "encoder decoder pipeline")]
    assert plain[:2] == ["a/orange", "a/blue"]  # a tie, kept in index order
    liked = [look.palette(_png(BLUE))]
    ranked = [e.id for e in search(library, "encoder decoder pipeline", liked=liked)]
    assert ranked[:2] == ["a/blue", "a/orange"]
    # A figure the text does not fit stays below those it does.
    assert set(ranked[2:]) == {"a/other-0", "a/other-1", "a/other-2"}
    # A figure whose palette is unread comes last in the colors, not first.
    library.get("a/blue").palette = []
    assert [e.id for e in search(library, "encoder decoder pipeline", liked=liked)][
        0
    ] == "a/orange"


def test_the_style_session_searches_with_the_users_liked_pictures(
    make_pack, tmp_path: Path, isolated_home: Path
) -> None:
    from figo.figure.style_toolkit import StyleToolkit

    library = _library(tmp_path)

    def first(toolkit: StyleToolkit) -> str:
        found = toolkit.execute_tool(
            "find_exemplars", {"query": "encoder decoder pipeline"}
        )
        return found.data["exemplars"][0]["id"]

    pack = make_pack()
    toolkit = StyleToolkit(pack=pack, library=library, own_paper="", directions=1)
    assert first(toolkit) == "a/orange"
    liked = isolated_home / "preferences" / "liked"
    liked.mkdir(parents=True)
    (liked / "mine.jpg").write_bytes(_jpeg(_png(BLUE)))
    toolkit = StyleToolkit(pack=pack, library=library, own_paper="", directions=1)
    assert first(toolkit) == "a/blue"


def _jpeg(png: bytes) -> bytes:
    from figo.utils.images import jpeg

    return jpeg(png)
