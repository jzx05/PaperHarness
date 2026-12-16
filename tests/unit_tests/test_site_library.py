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
        "Left: the encoder. We use L_{dis}."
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
    assert record["subtitle"] == "stage_panels"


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
