"""``figo library export``: the Hugging Face dataset ships every figure and
poster the user kept, each record naming the license it came under."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import httpx
import pytest

from figo.cli.main import main
from figo.library import dataset
from figo.library.dataset import export, figure_license
from figo.library.posters import Poster, PosterLibrary
from figo.library.store import Exemplar, Library
from figo.sources.inputs import classify_input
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


def _serve(
    folder, *, tamper: str = ""
) -> tuple[httpx.MockTransport, list[httpx.Request]]:
    """The exported ``folder`` as a hub's answer to both URL shapes a pull
    uses; ``tamper`` corrupts one file's bytes."""
    import httpx

    files = {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in folder.rglob("*")
        if path.is_file()
    }
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        name = (
            request.url.params.get("FilePath")
            or request.url.path.split("/resolve/main/")[-1]
        )
        body = files.get(name)
        if body is None:
            return httpx.Response(404)
        return httpx.Response(200, content=b"changed" if name == tamper else body)

    return httpx.MockTransport(answer), seen


def test_pull_writes_both_libraries_back(isolated_home, tmp_path, monkeypatch) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"
    export(papers, posters, out)
    monkeypatch.setattr(
        dataset, "MANIFEST_SHA256", hashlib.sha256((out / "manifest.json").read_bytes()).hexdigest()
    )  # fmt: skip
    transport, _ = _serve(out)

    counts = dataset.pull(
        Library.default(), PosterLibrary.default(), "modelscope", transport=transport
    )

    assert counts == {"figures": 4, "posters": 1}
    pulled = Library.default()
    # Every kept figure comes back with its record and the picture's own bytes.
    assert sorted(e.id for e in pulled.all()) == [
        "figo-ref/arxiv-fig01", "figo-ref/open-fig01", "figo-ref/unknown-fig01",
        "figurebench-dev/2403.1",
    ]  # fmt: skip
    figure = pulled.get("figo-ref/open-fig01")
    assert figure.topics == ["agent_reasoning"] and figure.review == "keep"
    assert figure.analysis == "Two rows." and figure.text == "The method."
    # The origin comes back as JSON data, as the dataset stores it.
    assert json.loads(json.dumps(figure.origin))["dataset"] == "paperdata"
    assert pulled.image_path("figo-ref/open-fig01").read_bytes() == PNG
    poster = PosterLibrary.default().get("figo-ref/iclr-1")
    assert poster.width == 2000 and poster.abstract == "The abstract."
    assert PosterLibrary.default().image_path("figo-ref/iclr-1").read_bytes() == (
        posters.image_path("figo-ref/iclr-1").read_bytes()
    )


def test_a_dataset_newer_than_the_pin_is_refused(
    isolated_home, tmp_path, monkeypatch
) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"
    export(papers, posters, out)
    monkeypatch.setattr(dataset, "MANIFEST_SHA256", "0" * 64)
    transport, _ = _serve(out)

    with pytest.raises(RuntimeError, match="does not match the pinned file"):
        dataset.pull(
            Library.default(),
            PosterLibrary.default(),
            "modelscope",
            transport=transport,
        )


def test_a_shard_that_does_not_match_the_manifest_is_refused(
    isolated_home, tmp_path, monkeypatch
) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"
    export(papers, posters, out)
    monkeypatch.setattr(
        dataset, "MANIFEST_SHA256", hashlib.sha256((out / "manifest.json").read_bytes()).hexdigest()
    )  # fmt: skip
    transport, _ = _serve(out, tamper="paper/train-00000-of-00001.parquet")

    with pytest.raises(RuntimeError, match="does not match the pinned file"):
        dataset.pull(
            Library.default(),
            PosterLibrary.default(),
            "modelscope",
            transport=transport,
        )


def test_a_config_without_shards_is_an_error() -> None:
    with pytest.raises(RuntimeError, match="no poster shards"):
        dataset._shards({"paper/train-00000-of-00001.parquet": "x"}, "poster")


@pytest.mark.parametrize("hub", ["huggingface", "modelscope"])
def test_each_hub_is_read_from_its_own_repository(
    isolated_home, tmp_path, monkeypatch, hub
) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"
    export(papers, posters, out)
    monkeypatch.setattr(
        dataset, "MANIFEST_SHA256", hashlib.sha256((out / "manifest.json").read_bytes()).hexdigest()
    )  # fmt: skip
    transport, seen = _serve(out)

    dataset.pull(Library.default(), PosterLibrary.default(), hub, transport=transport)

    # The two hubs publish under different owners, so a pull must not reuse
    # one hub's repository name on the other.
    assert seen and all(f"/{dataset.REPOS[hub]}/" in str(r.url) for r in seen)


def test_the_token_goes_the_way_each_hub_reads_it(monkeypatch) -> None:
    monkeypatch.setenv("HF_TOKEN", "hf-x")
    assert dataset._token("huggingface") == {"Authorization": "Bearer hf-x"}
    monkeypatch.delenv("HF_TOKEN")
    monkeypatch.setenv("MODELSCOPE_API_TOKEN", "ms-x")
    # ModelScope's API reads the session cookie, not a bearer header.
    assert dataset._token("modelscope") == {"Cookie": "m_session_id=ms-x"}
    monkeypatch.delenv("MODELSCOPE_API_TOKEN")
    monkeypatch.delenv("MODELSCOPE_TOKEN", raising=False)
    assert dataset._token("modelscope") == {}


def test_the_command_pulls_into_both_libraries(
    isolated_home, tmp_path, monkeypatch, capsys
) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"
    export(papers, posters, out, test=_benchmark(tmp_path))

    def local(name, digest, hub, transport_):
        return out / name

    monkeypatch.setattr(dataset, "_dataset_file", local)
    assert main(["--json", "library", "pull", "--hub", "huggingface"]) == 0
    data = json.loads(capsys.readouterr().out)["data"]
    assert data["hub"] == "huggingface" and data["figures"] == 4
    assert data["posters"] == 1 and data["dataset"] == dataset.REPOS["huggingface"]
    assert len(Library.default()) == 4 and len(PosterLibrary.default()) == 1
    # The report says where the benchmark went, so a run can be pointed there.
    assert data["test"] == 2 and data["devset"] == str(dataset.devset_dir())
    assert main(["library", "pull"]) == 0
    assert (
        f"2 benchmark items are in {dataset.devset_dir()}." in capsys.readouterr().out
    )


def _benchmark(tmp_path: Path) -> Path:
    """A folder shaped like PaperBanana-Bench's test split."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    folder = tmp_path / "benchmark"
    folder.mkdir()
    rows = [
        {
            "id": f"test_{n}", "split": "test", "category": "agent_reasoning",
            "content": "# Method", "visual_intent": f"Figure {n}",
            "image": {"bytes": PNG, "path": f"images/{n}.png"},
            "path_to_gt_image": f"images/{n}.png", "source_pdf": "paper.pdf",
            "diagram_page_num": 4, "method_section_title": "3 Method",
            "width": 961, "height": 570, "rounded_ratio": "16:9",
        }
        for n in (0, 1)
    ]  # fmt: skip
    pq.write_table(pa.Table.from_pylist(rows), folder / "test-00000-of-00001.parquet")
    return folder


def test_export_ships_the_benchmark_test_split_beside_the_libraries(tmp_path) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"

    counts = export(papers, posters, out, test=_benchmark(tmp_path))

    assert counts == {"figures": 4, "posters": 1, "test": 2}
    rows = _rows(out / "test")
    assert sorted(rows) == ["test_0", "test_1"]
    # The picture keeps its bytes and the row keeps the benchmark's fields.
    assert rows["test_0"]["image"]["bytes"] == PNG
    assert rows["test_0"]["split"] == "test"
    assert rows["test_0"]["visual_intent"] == "Figure 0"
    assert rows["test_0"]["diagram_page_num"] == 4
    card = (out / "README.md").read_text(encoding="utf-8")
    assert "- config_name: test" in card
    assert "| `test`: PaperBanana-Bench's test split | 2 |" in card
    # The manifest lists the benchmark's shards, so a pull can check them.
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert any(p.startswith("test/") for p in manifest["files"])


def test_pull_writes_each_benchmark_row_as_a_run_s_input(
    isolated_home, tmp_path, monkeypatch
) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"
    export(papers, posters, out, test=_benchmark(tmp_path))
    monkeypatch.setattr(
        dataset, "MANIFEST_SHA256", hashlib.sha256((out / "manifest.json").read_bytes()).hexdigest()
    )  # fmt: skip
    transport, _ = _serve(out)

    counts = dataset.pull(
        Library.default(), PosterLibrary.default(), "modelscope", transport=transport
    )

    assert counts == {"figures": 4, "posters": 1, "test": 2}
    item = dataset.devset_dir() / "test_0"
    assert sorted(p.name for p in item.iterdir()) == [
        "figure.png", "meta.json", "paper.md",
    ]  # fmt: skip
    # The method section is the input, named for its paper; figo reads the
    # folder as that idea.
    assert (item / "paper.md").read_text(encoding="utf-8") == "# Method"
    assert classify_input(item).kind == "idea"
    # The paper's own figure keeps its bytes, to compare a run with.
    assert (item / "figure.png").read_bytes() == PNG
    meta = json.loads((item / "meta.json").read_text(encoding="utf-8"))
    assert meta["visual_intent"] == "Figure 0" and meta["category"] == "agent_reasoning"
    assert "content" not in meta and "image" not in meta


def test_a_pull_without_a_benchmark_writes_no_devset(
    isolated_home, tmp_path, monkeypatch
) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"
    export(papers, posters, out)
    monkeypatch.setattr(
        dataset, "MANIFEST_SHA256", hashlib.sha256((out / "manifest.json").read_bytes()).hexdigest()
    )  # fmt: skip
    transport, _ = _serve(out)

    counts = dataset.pull(
        Library.default(), PosterLibrary.default(), "modelscope", transport=transport
    )

    assert "test" not in counts
    assert not dataset.devset_dir().exists()


@pytest.mark.parametrize(
    ("field", "value"),
    [("id", "../outside"), ("id", ""), ("source_pdf", "..\\up.pdf")],
)
def test_a_benchmark_name_that_leaves_its_folder_is_refused(
    tmp_path, field, value
) -> None:
    row = {
        "id": "test_0", "content": "# Method", "image": {"bytes": PNG, "path": ""},
        "path_to_gt_image": "images/0.png", "source_pdf": "paper.pdf",
    }  # fmt: skip
    row[field] = value
    with pytest.raises(ValueError, match="is not a file name"):
        dataset.write_benchmark([row], tmp_path / "devset")
    assert not (tmp_path / "outside").exists()


def test_export_without_a_benchmark_writes_no_test_config(tmp_path) -> None:
    papers, posters = _libraries(tmp_path)
    out = tmp_path / "dataset"

    counts = export(papers, posters, out)

    assert "test" not in counts
    assert not (out / "test").exists()
    assert "config_name: test" not in (out / "README.md").read_text(encoding="utf-8")
