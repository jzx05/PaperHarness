"""``figo library export``: the Hugging Face dataset ships every figure and
poster the user kept, each record naming the license it came under."""

from __future__ import annotations

import json

from figo.cli.main import main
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
        "ccf-a-2026/open-fig01": {"dataset": "paperdata", "license": "CC BY 4.0"},
        "ccf-a-2026/arxiv-fig01": {
            "dataset": "paperdata",
            "license": "arXiv nonexclusive-distrib 1.0",
            "arxiv": "https://arxiv.org/abs/2605.1",
        },
        "ccf-a-2026/unknown-fig01": {"dataset": "paperdata", "license": ""},
    }
    for exemplar_id, origin in figures.items():
        papers.add(
            Exemplar(exemplar_id, "A paper", "Figure 1: the caption",
                     text="The method.", topics=["agent_reasoning"],
                     origin=origin, review="keep", analysis="Two rows."),
            PNG,
        )  # fmt: skip
    papers.add(Exemplar("ccf-a-2026/dropped", "B", "c", review="drop"), PNG)
    papers.save()
    posters = PosterLibrary(tmp_path / "library" / "poster")
    posters.add(
        Poster("ccf-a-2026/iclr-1", "A paper", "The abstract.", "landscape",
               2000, 1000, origin={"image": "https://iclr.cc/p.png"}, review="keep"),
        _png(400, 200),
    )  # fmt: skip
    posters.save()
    return papers, posters


def _rows(path) -> dict[str, dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return {row["id"]: row for row in map(json.loads, lines)}


def test_a_figure_takes_its_dataset_s_license_or_its_paper_s() -> None:
    assert figure_license({"dataset": "dwzhu/PaperBananaBench"}) == "Apache-2.0"
    assert figure_license({"license": "CC BY-NC-ND 4.0"}) == "CC-BY-NC-ND-4.0"
    assert figure_license({"dataset": "paperdata", "license": ""}) == ""


def test_export_ships_every_kept_figure_and_poster(tmp_path) -> None:
    papers, posters = _libraries(tmp_path)
    devset = tmp_path / "devset"
    (devset / "figurebench" / "gt").mkdir(parents=True)
    (devset / "figurebench" / "gt" / "1.png").write_bytes(PNG)
    (devset / "paper2poster" / "papers").mkdir(parents=True)
    (devset / "paper2poster" / "papers" / "big.pdf").write_bytes(b"%PDF")
    (devset / "paper2poster" / "manifest.json").write_text("{}", encoding="utf-8")
    out = tmp_path / "dataset"

    counts = export(papers, posters, devset, out)

    assert counts == {"figures": 4, "posters": 1, "devset_files": 2}
    rows = _rows(out / "paper" / "records.jsonl")
    # Only kept figures go out, each with its picture, text, and license.
    assert "ccf-a-2026/dropped" not in rows
    for row in rows.values():
        assert (out / "paper" / row["image"]).read_bytes() == PNG
        assert row["caption"] and row["text"] and row["analysis"] == "Two rows."
    assert rows["figurebench-dev/2403.1"]["license"] == "CC-BY-4.0"
    assert rows["ccf-a-2026/open-fig01"]["license"] == "CC-BY-4.0"
    assert rows["ccf-a-2026/arxiv-fig01"]["license"] == "arXiv-nonexclusive-distrib-1.0"
    poster = _rows(out / "poster" / "records.jsonl")["ccf-a-2026/iclr-1"]
    assert (out / "poster" / poster["image"]).is_file()
    assert poster["abstract"] == "The abstract."
    # The dev set as committed: fetch.py's downloads stay out.
    assert (out / "devset" / "figurebench" / "gt" / "1.png").is_file()
    assert (out / "devset" / "paper2poster" / "manifest.json").is_file()
    assert not (out / "devset" / "paper2poster" / "papers").exists()
    card = (out / "README.md").read_text(encoding="utf-8")
    assert "| Method figures | 4 |" in card
    assert "| unknown | 1 |" in card


def test_the_command_writes_the_dataset_and_names_the_upload(
    isolated_home, tmp_path, monkeypatch, capsys
) -> None:
    _libraries(isolated_home)
    monkeypatch.chdir(tmp_path)  # no devset/ here
    assert main(["--json", "library", "export", str(tmp_path / "out")]) == 0
    data = json.loads(capsys.readouterr().out)["data"]
    assert data["figures"] == 4 and data["posters"] == 1
    assert (tmp_path / "out" / "README.md").is_file()
