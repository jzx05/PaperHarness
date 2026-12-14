"""``figo library export``: the Hugging Face dataset ships every figure and
poster the user kept, each record naming the license it came under."""

from __future__ import annotations

import hashlib
import json

from figo.cli.main import main
from figo.library import dataset
from figo.library.dataset import export, figure_license
from figo.library.posters import Poster, PosterLibrary
from figo.library.store import Exemplar, Library
from tests.unit_tests.figo.library.test_posters import _png
from tests.unit_tests.helpers import DEMO_DIR

PNG = (DEMO_DIR / "blueprint.png").read_bytes()


def _libraries(tmp_path) -> tuple[Library, PosterLibrary]:
    papers = Library(tmp_path / "library" / "paper")
    figures = {
        "figurebench-dev/2403.1": {"dataset": "WestlakeNLP/FigureBench"},
        "figo-ref/open-fig01": {"dataset": "paperdata", "license": "CC BY 4.0"},
        "figo-ref/arxiv-fig01": {
            "dataset": "paperdata",
            "license": "arXiv nonexclusive-distrib 1.0",
            "arxiv": "https://arxiv.org/abs/2605.1",
        },
        "figo-ref/unknown-fig01": {"dataset": "paperdata", "license": ""},
    }
    for exemplar_id, origin in figures.items():
        papers.add(
            Exemplar(exemplar_id, "A paper", "Figure 1: the caption",
                     text="The method.", topics=["agent_reasoning"],
                     origin=origin, review="keep", analysis="Two rows."),
            PNG,
        )  # fmt: skip
    papers.add(Exemplar("figo-ref/dropped", "B", "c", review="drop"), PNG)
    papers.save()
    posters = PosterLibrary(tmp_path / "library" / "poster")
    posters.add(
        Poster("figo-ref/iclr-1", "A paper", "The abstract.", "landscape",
               2000, 1000, origin={"image": "https://iclr.cc/p.png"}, review="keep"),
        _png(400, 200),
    )  # fmt: skip
    posters.save()
    return papers, posters


def _rows(folder) -> dict[str, dict]:
    """Every row of a config's shards, by id."""
    import pyarrow.parquet as pq

    shards = sorted(folder.glob("train-*.parquet"))
    rows = [row for shard in shards for row in pq.read_table(shard).to_pylist()]
    return {row["id"]: row for row in rows}


def test_a_figure_takes_its_dataset_s_license_or_its_paper_s() -> None:
    assert figure_license({"dataset": "dwzhu/PaperBananaBench"}) == "Apache-2.0"
    assert figure_license({"license": "CC BY-NC-ND 4.0"}) == "CC-BY-NC-ND-4.0"
    assert figure_license({"dataset": "paperdata", "license": ""}) == ""


def test_export_ships_every_kept_figure_and_poster(tmp_path) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"

    counts = export(papers, posters, out)

    assert counts == {"figures": 4, "posters": 1}
    rows = _rows(out / "paper")
    # Only kept figures go out, each with its picture as the file holds it,
    # its text, and its license.
    assert "figo-ref/dropped" not in rows
    for row in rows.values():
        assert row["image"]["bytes"] == PNG
        assert row["caption"] and row["text"] and row["analysis"] == "Two rows."
    assert rows["figurebench-dev/2403.1"]["license"] == "CC-BY-4.0"
    assert rows["figo-ref/open-fig01"]["license"] == "CC-BY-4.0"
    assert rows["figo-ref/arxiv-fig01"]["license"] == "arXiv-nonexclusive-distrib-1.0"
    assert json.loads(rows["figo-ref/arxiv-fig01"]["origin"])["arxiv"].endswith(
        "2605.1"
    )
    assert rows["figo-ref/open-fig01"]["topics"] == ["agent_reasoning"]
    poster = _rows(out / "poster")["figo-ref/iclr-1"]
    assert poster["image"]["bytes"] == posters.image_path(poster["id"]).read_bytes()
    assert poster["abstract"] == "The abstract." and poster["width"] == 2000
    # The manifest pins every other file by its hash, for `figo library pull`.
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    files = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    assert set(manifest["files"]) == files - {"manifest.json"}
    shard = out / "paper" / "train-00000-of-00001.parquet"
    assert manifest["files"][shard.relative_to(out).as_posix()] == (
        hashlib.sha256(shard.read_bytes()).hexdigest()
    )
    card = (out / "README.md").read_text(encoding="utf-8")
    assert "| `paper`: method figures | 4 |" in card
    assert "| unknown | 1 |" in card


def test_the_image_column_is_a_picture_to_the_hubs(tmp_path) -> None:
    import pyarrow.parquet as pq

    papers, posters = _libraries(tmp_path)
    export(papers, posters, tmp_path / "dataset")
    shard = tmp_path / "dataset" / "paper" / "train-00000-of-00001.parquet"
    metadata = json.loads(pq.read_schema(shard).metadata[b"huggingface"])
    features = metadata["info"]["features"]
    assert features["image"] == {"_type": "Image"}
    assert features["topics"]["_type"] == "Sequence"


def test_pictures_are_split_into_shards(tmp_path, monkeypatch) -> None:
    papers, posters = _libraries(tmp_path)
    monkeypatch.setattr(dataset, "SHARD_BYTES", len(PNG) * 2)
    export(papers, posters, tmp_path / "dataset")
    shards = sorted((tmp_path / "dataset" / "paper").glob("*.parquet"))
    assert [s.name for s in shards] == [
        "train-00000-of-00002.parquet", "train-00001-of-00002.parquet",
    ]  # fmt: skip
    assert len(_rows(tmp_path / "dataset" / "paper")) == 4


def test_the_command_writes_the_dataset_and_names_the_upload(
    isolated_home, tmp_path, capsys
) -> None:
    _libraries(isolated_home)
    assert main(["--json", "library", "export", str(tmp_path / "out")]) == 0
    data = json.loads(capsys.readouterr().out)["data"]
    assert data["figures"] == 4 and data["posters"] == 1
    assert (tmp_path / "out" / "README.md").is_file()
