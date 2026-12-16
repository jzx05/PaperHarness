"""The script that builds the showcase site's library data from ``library/paper/``."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

from PIL import Image

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "examples"
    / "scripts"
    / "site"
    / "build_library.py"
)


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_library", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _entry(**over: object) -> dict:
    entry = {
        "id": "figo-ref/iclr-1",
        "paper": "A plain title",
        "caption": "Figure 1: The pipeline. It has two stages.",
        "analysis": "Three bands.",
        "topics": ["vision_perception"],
        "structure": "stage_panels",
        "origin": {
            "dataset": "paperdata",
            "arxiv": "2403.07304",
            "license": "CC BY 4.0",
        },
    }
    entry.update(over)
    return entry


def test_clean_title_unwraps_latex_and_leaves_plain_titles() -> None:
    clean = _load().clean_title
    assert clean(r"$\mathcal{X}^2$-DFD A framework") == "X^2-DFD A framework"
    assert clean("A plain title") == "A plain title"


def test_clean_text_turns_latex_markup_into_plain_text() -> None:
    clean = _load().clean_text
    assert clean(r"\textbf{Left: the encoder.} We use $\mathcal{L}_{dis}$.") == (
        "Left: the encoder. We use L_dis."
    )
    assert clean(r"see Fig.~\ref{fig:a} and \cite{x}") == "see Fig. and"
    assert clean("plain text") == "plain text"


def test_the_analysis_loses_its_markdown_bold_markers() -> None:
    to_record = _load().to_record
    record = to_record(_entry(analysis="**Composition**: a wide figure."), "s", (1, 1))
    assert record["analysis"] == "Composition: a wide figure."


def test_a_caption_with_latex_is_cleaned_in_the_record() -> None:
    to_record = _load().to_record
    record = to_record(_entry(caption=r"\textbf{Overview.} The model."), "s", (1, 1))
    assert record["caption"] == "Overview. The model."
    assert record["subtitle"] == "Overview."


def test_an_arxiv_id_title_gets_the_first_caption_sentence_as_subtitle() -> None:
    record = _load().to_record(
        _entry(paper="arXiv:2404.18033"), "figo-ref__iclr-1", (480, 200)
    )
    assert record["title"] == "arXiv:2404.18033"
    assert record["subtitle"] == "Figure 1: The pipeline."


def test_without_a_caption_the_subtitle_is_the_structure() -> None:
    record = _load().to_record(_entry(caption=""), "s", (480, 200))
    assert record["subtitle"] == "stage panels"


def test_the_paper_link_comes_from_the_arxiv_id_when_there_is_one() -> None:
    to_record = _load().to_record
    assert (
        to_record(_entry(), "s", (1, 1))["paperUrl"]
        == "https://arxiv.org/abs/2403.07304"
    )
    bare = _entry(origin={"dataset": "dwzhu/PaperBananaBench"})
    assert to_record(bare, "s", (1, 1))["paperUrl"] is None


def test_an_empty_license_is_none() -> None:
    to_record = _load().to_record
    assert to_record(_entry(), "s", (1, 1))["license"] == "CC BY 4.0"
    blank = _entry(origin={"dataset": "paperdata", "license": ""})
    assert to_record(blank, "s", (1, 1))["license"] is None


def test_build_writes_the_index_and_both_image_sizes(tmp_path: Path) -> None:
    library = tmp_path / "library" / "paper"
    entries = []
    for name in ("a", "b"):
        folder = library / "vision_perception" / "figo-ref"
        folder.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (1000, 400), "white").save(folder / f"{name}.png")
        entries.append(_entry(id=f"figo-ref/{name}"))
    (library / "index.json").write_text(json.dumps(entries), encoding="utf-8")
    out = tmp_path / "site"

    count = _load().build(library, out)

    index = json.loads((out / "data" / "library.json").read_text(encoding="utf-8"))
    assert count == 2 and index["count"] == 2
    first = index["items"][0]
    assert first["w"] == 480 and first["h"] == 192
    for item in index["items"]:
        assert (out / item["thumb"]).is_file() and (out / item["large"]).is_file()
    with Image.open(out / first["large"]) as large:
        assert large.width == 1000  # never enlarged past the source


def test_clean_text_unwraps_commands_that_lost_their_backslash() -> None:
    # The library has titles like "$mathcal{X}^2$-DFD" where the backslash is gone.
    clean = _load().clean_text
    assert clean("$mathcal{X}^2$-DFD and e$mathcal{X}$plainable") == (
        "X^2-DFD and eXplainable"
    )
    assert clean("$texttt{STRCMP}$ Integrating priors") == "STRCMP Integrating priors"
    # An English word that merely precedes a brace is left alone.
    assert clean("the set {a, b} of items") == "the set {a, b} of items"


def test_clean_text_unwraps_math_with_spaces_inside_the_braces() -> None:
    clean = _load().clean_text
    assert clean(r"for $\mathcal { X } ^ { 2 }$ -DFD") == "for X^2 -DFD"


def test_clean_text_drops_the_braces_round_a_spaced_symbol() -> None:
    clean = _load().clean_text
    assert clean("the { C^3 M } framework and { H }^c o r e") == (
        "the C^3 M framework and H^c o r e"
    )
    assert clean("the set {a, b} of items") == "the set {a, b} of items"


def test_clean_text_unwraps_short_subscripts_and_colour_words() -> None:
    clean = _load().clean_text
    assert clean("loss L_{dis} and S_{s}") == "loss L_dis and S_s"
    assert clean("In red{Stage 1}, we") == "In Stage 1, we"
    assert clean("LaST_{0}: Latent") == "LaST_0: Latent"


def test_an_arxiv_field_that_is_already_a_url_is_used_as_it_is() -> None:
    to_record = _load().to_record
    entry = _entry(
        origin={"dataset": "paperdata", "arxiv": "https://arxiv.org/abs/2605.08329v1"}
    )
    assert to_record(entry, "s", (1, 1))["paperUrl"] == (
        "https://arxiv.org/abs/2605.08329v1"
    )


def _poster_entry(**over: object) -> dict:
    entry = {
        "id": "figo-ref/iclr-1",
        "paper": "A Poster Paper",
        "abstract": "We study posters. They are large.",
        "orientation": "landscape",
        "width": 4320,
        "height": 2880,
        "layout": "wide_center",
        "columns": 3,
        "topics": ["agent_reasoning"],
        "origin": {
            "dataset": "paperdata",
            "paper": "https://openreview.net/forum?id=abc",
            "venue": "ICLR 2026",
        },
        "review": "keep",
        "analysis": "1. **Page structure**: a white page.",
    }
    entry.update(over)
    return entry


def test_a_poster_record_reads_its_venue_layout_and_paper_link() -> None:
    record = _load().to_poster_record(_poster_entry(), "p", (480, 320))
    assert record["title"] == "A Poster Paper"
    assert record["subtitle"] == "We study posters."
    assert record["venue"] == "ICLR 2026"
    assert record["orientation"] == "landscape"
    assert record["structure"] == "wide_center"
    assert record["paperUrl"] == "https://openreview.net/forum?id=abc"
    assert record["analysis"] == "1. Page structure: a white page."
    assert record["thumb"] == "img/posters/thumbs/p.webp"
    assert record["large"] == "img/posters/large/p.webp"


def test_build_posters_writes_the_index_and_both_image_sizes(tmp_path: Path) -> None:
    library = tmp_path / "library" / "poster"
    folder = library / "landscape" / "wide_center" / "figo-ref"
    folder.mkdir(parents=True)
    Image.new("RGB", (3000, 2000), "white").save(folder / "iclr-1.jpg")
    (library / "index.json").write_text(json.dumps([_poster_entry()]), "utf-8")
    out = tmp_path / "site"

    count = _load().build_posters(library, out)

    index = json.loads((out / "data" / "posters.json").read_text(encoding="utf-8"))
    assert count == 1 and index["count"] == 1
    item = index["items"][0]
    assert (item["w"], item["h"]) == (480, 320)
    assert (out / item["thumb"]).is_file() and (out / item["large"]).is_file()
    with Image.open(out / item["large"]) as large:
        assert large.width == 1400  # readable, and half the bytes of 2000 px


def test_the_index_holds_what_the_grid_shows_and_the_long_text_sits_beside_it(
    tmp_path: Path,
) -> None:
    # The grid needs titles and pictures; the caption and analysis are read for search
    # and the dialog, so they load after the grid, from one file per collection.
    library = tmp_path / "library" / "paper"
    folder = library / "vision_perception" / "figo-ref"
    folder.mkdir(parents=True)
    Image.new("RGB", (1000, 400), "white").save(folder / "a.png")
    long = "**Composition**: " + "x" * 5000
    entry = _entry(id="figo-ref/a", analysis=long, caption="Figure 1: The model. More.")
    (library / "index.json").write_text(json.dumps([entry]), "utf-8")
    out = tmp_path / "site"
    _load().build(library, out)

    index = json.loads((out / "data" / "library.json").read_text(encoding="utf-8"))
    item = index["items"][0]
    assert "analysis" not in item and "caption" not in item
    assert item["subtitle"] == "Figure 1: The model."
    assert index["text"] == "data/library-text.json"
    assert len(json.dumps(index)) < 1200
    text = json.loads((out / index["text"]).read_text(encoding="utf-8"))
    assert text["figo-ref/a"]["caption"] == "Figure 1: The model. More."
    assert text["figo-ref/a"]["analysis"].startswith("Composition: ")


def test_the_poster_index_sets_its_long_text_aside_the_same_way(tmp_path: Path) -> None:
    library = tmp_path / "library" / "poster"
    folder = library / "landscape" / "wide_center" / "figo-ref"
    folder.mkdir(parents=True)
    Image.new("RGB", (3000, 2000), "white").save(folder / "iclr-1.jpg")
    (library / "index.json").write_text(json.dumps([_poster_entry()]), "utf-8")
    out = tmp_path / "site"
    _load().build_posters(library, out)

    index = json.loads((out / "data" / "posters.json").read_text(encoding="utf-8"))
    assert "analysis" not in index["items"][0] and "caption" not in index["items"][0]
    assert index["text"] == "data/posters-text.json"
    text = json.loads((out / index["text"]).read_text(encoding="utf-8"))
    assert text["figo-ref/iclr-1"]["caption"].startswith("We study posters.")
