"""The poster library: import from paperdata, folders by orientation and layout, labels."""

from __future__ import annotations

import io
import json
from collections.abc import Mapping

from figo.library import posters
from figo.library.posters import Orientation, Poster, PosterLibrary


def _png(width: int, height: int) -> bytes:
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def _export(folder) -> None:
    """A paperdata folder with a wide poster, a tall poster, and a method figure."""
    (folder / "figures").mkdir(parents=True)
    papers, figures = [], []
    for key, size, kind in [
        ("iclr-1", (3000, 1500), "conference_poster"),
        ("icml-2", (900, 1300), "conference_poster"),
        ("icml-3", (800, 400), "method_figure"),
    ]:
        image = f"figures/{key}.png"
        (folder / image).write_bytes(_png(*size))
        papers.append(
            {
                "paper_id": key,
                "title": f"Paper {key}",
                "venue": "ICLR 2026",
                "abstract": "We study posters.",
                "program_url": f"https://x/{key}",
            }
        )
        figures.append({"id": f"v/{key}/poster", "image": image, "asset_type": kind,
                        "source_url": f"https://x/{key}.png"})  # fmt: skip
    (folder / "manifest.json").write_text(
        json.dumps({"papers": papers, "figures": figures}), encoding="utf-8"
    )


def test_posters_come_in_kept_scaled_and_filed_by_orientation(tmp_path) -> None:
    _export(tmp_path / "export")
    library = PosterLibrary(tmp_path / "posters")
    assert posters.import_posters(library, tmp_path / "export", source="src") == 2

    reread = PosterLibrary(library.root)
    wide, tall = reread.get("src/iclr-1"), reread.get("src/icml-2")
    assert (wide.orientation, wide.width, wide.height) == ("landscape", 3000, 1500)
    assert tall.orientation == "portrait" and tall.review == "keep"
    assert wide.paper == "Paper iclr-1" and wide.origin["program"] == "https://x/iclr-1"
    path = reread.image_path("src/iclr-1")
    assert path == library.root / "landscape/unlabeled/src/iclr-1.jpg"
    # Stored as JPEG, the longer side cut to POSTER_SIDE.
    from PIL import Image

    with Image.open(path) as picture:
        assert picture.format == "JPEG"
        assert max(picture.size) == posters.POSTER_SIDE
    assert reread.image_path("src/icml-2") == (
        library.root / "portrait/unlabeled/src/icml-2.jpg"
    )


def test_labels_are_read_from_a_sheet_and_move_the_file(tmp_path) -> None:
    library = PosterLibrary(tmp_path / "posters")
    for name in ("a", "b"):
        library.add(Poster(f"s/{name}", f"Paper {name}", "abstract", "landscape",
                           2000, 1000, review="keep"), _png(400, 200))  # fmt: skip
    library.save()
    asked = []

    def consult(
        prompt: str, files: Mapping[str, bytes], *, title: str | None = None
    ) -> str:
        asked.append(prompt)
        assert (
            list(files) == ["posters.jpg"] and files["posters.jpg"][:2] == b"\xff\xd8"
        )
        return json.dumps({
            "0": {"layout": "wide_center", "columns": 3, "topics": ["agent_reasoning"]},
            # An invented layout is dropped: b stays unlabeled.
            "1": {"layout": "zigzag", "columns": 2, "topics": ["vision_perception"]},
        })  # fmt: skip

    assert posters.label(library, consult) == 1
    assert len(asked) == 1 and "Paper b" in asked[0]
    reread = PosterLibrary(library.root)
    a = reread.get("s/a")
    assert (a.layout, a.columns, a.topics) == ("wide_center", 3, ["agent_reasoning"])
    assert reread.image_path("s/a") == library.root / "landscape/wide_center/s/a.jpg"
    assert reread.image_path("s/a").is_file()
    assert not (library.root / "landscape/unlabeled/s/a.jpg").exists()
    assert reread.get("s/b").layout == ""
    # Only the unlabeled poster is asked about again.
    asked.clear()
    posters.label(reread, consult)
    assert len(asked) == 1 and "Paper a" not in asked[0]


def test_importing_again_keeps_the_labels(tmp_path) -> None:
    _export(tmp_path / "export")
    library = PosterLibrary(tmp_path / "posters")
    posters.import_posters(library, tmp_path / "export", source="src")
    poster = library.get("src/iclr-1")
    poster.layout, poster.columns, poster.topics = "columns", 4, ["generative_learning"]
    poster.analysis = "**Palette**: navy title bar, pale blue cards."
    library.save()
    posters.import_posters(library, tmp_path / "export", source="src")
    again = PosterLibrary(library.root).get("src/iclr-1")
    assert (again.layout, again.columns) == ("columns", 4)
    assert again.analysis.startswith("**Palette**")
    assert PosterLibrary(library.root).image_path("src/iclr-1").is_file()


def test_kept_posters_are_read_once_for_how_they_are_drawn(tmp_path) -> None:
    from figo.poster import SKILLS
    from figo.skills import load_skills, section

    library = PosterLibrary(tmp_path / "posters")
    for name in ("a", "b"):
        library.add(Poster(f"s/{name}", f"Paper {name}", "abstract", "landscape",
                           2000, 1000, review="keep"), _png(400, 200))  # fmt: skip
    library.get("s/b").review = "drop"
    library.save()
    (reader,) = [s for s in load_skills(SKILLS) if s.name == "read-poster"]
    instructions = section(reader, "Read")
    asked = []

    def consult(
        prompt: str, files: Mapping[str, bytes], *, title: str | None = None
    ) -> str:
        asked.append(prompt)
        assert list(files) == ["poster.jpg"] and files["poster.jpg"][:2] == b"\xff\xd8"
        return "**Page structure**: three columns under one title bar."

    # Kept posters only, each once.
    assert posters.analyze(library, consult, instructions) == 1
    assert "**Hierarchy**" in asked[0] and "Pick" not in asked[0]
    assert posters.analyze(library, consult, instructions) == 0
    reread = PosterLibrary(library.root)
    assert reread.get("s/a").analysis.startswith("**Page structure**")
    assert reread.get("s/b").analysis == ""


def test_search_keeps_the_orientation_layout_and_other_papers(tmp_path) -> None:
    library = PosterLibrary(tmp_path / "posters")
    data: list[tuple[str, str, Orientation, str, list[str], str]] = [
        ("src/a", "Diffusion Policy for Robots", "landscape", "columns",
         ["generative_learning"], "**Page structure**: three columns of cards."),
        ("src/b", "A Poster About Time Series", "landscape", "columns",
         ["science_applications"], "**Palette**: navy title bar."),
        ("src/c", "Diffusion Policy for Robots", "landscape", "rows",
         ["generative_learning"], "**Page structure**: rows of panels."),
        ("src/d", "Diffusion Policy in Vision", "portrait", "columns",
         ["vision_perception"], "**Card finish**: framed cards."),
    ]  # fmt: skip
    for pid, paper, orientation, layout, topics, analysis in data:
        size = (2000, 1000) if orientation == "landscape" else (1000, 2000)
        library.add(Poster(pid, paper, "abstract", orientation, *size,
                           layout=layout, columns=3, topics=topics,
                           review="keep", analysis=analysis), _png(400, 200))  # fmt: skip
    library.save()

    found = posters.search(library, "diffusion robot policy",
                           orientation="landscape", layout="columns")  # fmt: skip
    assert [p.id for p in found] == ["src/a", "src/b"]
    # One orientation and one layout only.
    assert [p.id for p in posters.search(library, "diffusion", orientation="portrait",
                                         layout="columns")] == ["src/d"]  # fmt: skip
    assert "src/c" not in [p.id for p in posters.search(
        library, "diffusion", orientation="landscape", layout="columns")]  # fmt: skip
    # The paper being drawn never comes back (its title, normalized).
    assert [p.id for p in posters.search(library, "diffusion policy",
                                         orientation="landscape",
                                         exclude_papers=["diffusion policy for robots"])] == ["src/b"]  # fmt: skip
    # A topic narrows only when at least two of the pool have it.
    assert {p.id for p in posters.search(
        library, "diffusion", orientation="landscape", topic="generative_learning")} == {
        "src/a", "src/c",
    }  # fmt: skip
    assert len(posters.search(library, "diffusion", orientation="landscape",
                              topic="science_applications")) == 3  # fmt: skip
