"""Adding your own figures and posters from one folder (``figo library add``)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from figo.library import contribute
from figo.library.dataset import figure_license
from figo.library.posters import PosterLibrary
from figo.library.store import Library

EXAMPLE = Path(__file__).resolve().parents[4] / "examples" / "library-contribution"


def _folder(tmp_path: Path) -> Path:
    folder = tmp_path / "mine"
    shutil.copytree(EXAMPLE, folder)
    return folder


def _manifest(folder: Path) -> dict:
    return json.loads((folder / contribute.MANIFEST).read_text(encoding="utf-8"))


def _write(folder: Path, data: dict) -> None:
    (folder / contribute.MANIFEST).write_text(json.dumps(data), encoding="utf-8")


def test_the_example_folder_adds_a_figure_and_a_poster_kept(tmp_path) -> None:
    papers = Library(tmp_path / "paper")
    posters = PosterLibrary(tmp_path / "poster")
    counts = contribute.add(contribute.read(EXAMPLE), papers, posters)
    assert counts == {"figures": 1, "posters": 1}

    exemplar = Library(papers.root).get("toy-example/toy-pipeline")
    assert exemplar.review == "keep" and exemplar.structure == "linear_pipeline"
    assert exemplar.topics == ["agent_reasoning"]
    # The export reads the license from the origin, so it is counted there.
    assert figure_license(exemplar.origin) == "CC-BY-4.0"
    assert papers.image_path(exemplar.id).is_file()

    poster = PosterLibrary(posters.root).get("toy-example/toy-poster")
    assert poster.orientation == "portrait" and (poster.width, poster.height) == (
        850,
        1200,
    )
    assert (
        poster.layout == "columns" and poster.columns == 2 and poster.review == "keep"
    )
    assert posters.image_path(poster.id).is_file()


def test_labels_left_out_are_read_later(tmp_path) -> None:
    folder = _folder(tmp_path)
    data = _manifest(folder)
    for record in (data["figures"][0], data["posters"][0]):
        for key in ("topics", "structure", "layout", "columns"):
            record.pop(key, None)
    _write(folder, data)
    papers, posters = Library(tmp_path / "paper"), PosterLibrary(tmp_path / "poster")
    contribute.add(contribute.read(folder), papers, posters)
    # Unlabeled figures wait in their own folders for `figo library label`.
    assert (
        papers.image_path("toy-example/toy-pipeline").parent.parent.name == "unlabeled"
    )
    assert PosterLibrary(posters.root).get("toy-example/toy-poster").layout == ""


def test_a_broken_folder_names_every_problem_and_writes_nothing(tmp_path) -> None:
    folder = _folder(tmp_path)
    data = _manifest(folder)
    data["source"] = "figo-ref"  # figo's own source
    figure = data["figures"][0]
    del figure["license"]
    figure["caption"] = ""
    figure["structure"] = "spiral"
    figure["topics"] = ["robotics"]
    poster = data["posters"][0]
    poster["image"] = "posters/missing.jpg"
    data["figures"].append({**data["figures"][0], "image": "../outside.png"})
    _write(folder, data)
    with pytest.raises(ValueError, match="problems") as failed:
        contribute.read(folder)
    message = str(failed.value)
    for expected in ("figo-ref is figo's own", "license is required", "caption is required",
                     "structure 'spiral'", "unknown topics ['robotics']",
                     "no picture at posters/missing.jpg", "inside the folder"):  # fmt: skip
        assert expected in message, expected
    assert not (tmp_path / "paper").exists()


def test_small_pictures_and_repeated_names_are_refused(tmp_path) -> None:
    from PIL import Image

    folder = _folder(tmp_path)
    Image.new("RGB", (300, 120), "white").save(folder / "figures" / "tiny.png")
    data = _manifest(folder)
    data["figures"].append({**data["figures"][0], "image": "figures/tiny.png"})
    _write(folder, data)
    with pytest.raises(ValueError, match="problems") as failed:
        contribute.read(folder)
    assert "300 px wide" in str(failed.value)
    assert "name repeats 'toy-pipeline'" in str(failed.value)


def test_adding_again_keeps_what_was_read_since(tmp_path) -> None:
    papers, posters = Library(tmp_path / "paper"), PosterLibrary(tmp_path / "poster")
    contribute.add(contribute.read(EXAMPLE), papers, posters)
    papers.get("toy-example/toy-pipeline").analysis = "Three pale boxes in a row."
    papers.save()
    contribute.add(contribute.read(EXAMPLE), Library(papers.root), posters)
    assert Library(papers.root).get("toy-example/toy-pipeline").analysis == (
        "Three pale boxes in a row."
    )
    assert len(Library(papers.root)) == 1


def test_the_command_adds_the_folder_into_the_home_libraries(capsys) -> None:
    from figo.cli.main import main
    from figo.library.posters import poster_dir
    from figo.library.store import paper_dir

    assert main(["--json", "library", "add", str(EXAMPLE)]) == 0
    reply = json.loads(capsys.readouterr().out)
    assert reply["data"] == {"source": "toy-example", "figures": 1, "posters": 1}
    assert "figo library label" in reply["markdown"]
    assert Library(paper_dir()).get("toy-example/toy-pipeline")
    assert PosterLibrary(poster_dir()).get("toy-example/toy-poster")


def test_the_guide_lists_the_labels_the_code_accepts() -> None:
    """docs/library-contributing.md tells a contributor which ids to write;
    a renamed or added label must show up there."""
    from figo.library.taxonomy import POSTER_LAYOUTS, STRUCTURES, TOPICS

    guide = (EXAMPLE.parents[1] / "docs" / "library-contributing.md").read_text(
        encoding="utf-8"
    )
    for label in (*STRUCTURES, *POSTER_LAYOUTS, *TOPICS):
        assert f"`{label}`" in guide, label
    assert f"{contribute.MIN_FIGURE_WIDTH} px" in guide
    assert f"{contribute.MIN_POSTER_SIDE} px" in guide
    for reserved in contribute.RESERVED:
        assert f"`{reserved}`" in guide, reserved
