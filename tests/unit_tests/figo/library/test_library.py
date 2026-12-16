"""The exemplar library: import, labels, search, and the figure task's use of it."""

from __future__ import annotations

import hashlib
import io
import json
from collections.abc import Mapping

import httpx
import pytest

from figo.figure.style_tools import ExemplarTools
from figo.library import importers
from figo.library.search import search
from figo.library.store import Exemplar, Library, Review
from tests.unit_tests.helpers import DEMO_DIR

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
PNG = (DEMO_DIR / "blueprint.png").read_bytes()


def _library(root) -> Library:
    library = Library(root)
    figures = [
        ("a/detector", "Object detection pipeline with a region proposal network", ["vision_perception"], "linear_pipeline"),
        ("a/segmenter", "Segmentation panels: encoder, decoder, and mask head", ["vision_perception"], "stage_panels"),
        ("a/agent", "An agent loop: planner, tools, and environment feedback", ["agent_reasoning"], "method_shaped"),
        ("a/diffusion", "Diffusion denoising pipeline with a U-Net", ["generative_learning"], "linear_pipeline"),
    ]  # fmt: skip
    for exemplar_id, caption, topics, structure in figures:
        library.add(
            Exemplar(exemplar_id, f"Paper {exemplar_id}", caption, topics=topics,
                     structure=structure, review="keep"),
            PNG,
        )  # fmt: skip
    library.save()
    return library


def test_search_ranks_by_text_prefers_the_topic_and_the_structure(tmp_path) -> None:
    library = Library(_library(tmp_path).root)  # read back from the index
    assert [e.id for e in search(library, "agent planner tools", limit=1)] == [
        "a/agent"
    ]
    # Too few in the topic: the search widens instead of returning one figure.
    assert len(search(library, "pipeline", topic="vision_perception")) == 4
    found = search(library, "pipeline encoder", structure="stage_panels", limit=1)
    assert found[0].id == "a/segmenter"
    excluded = search(library, "agent", exclude_papers=["paper A/agent.pdf"])
    assert "a/agent" not in [e.id for e in excluded]


def test_the_reference_split_imports_pinned_and_labels_are_read(
    tmp_path, monkeypatch
) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    rows = [{
        "id": "ref_1", "category": "vision_perception", "content": "# 3 Method\nWe segment.",
        "visual_intent": "Figure 1: pipeline", "image": {"bytes": PNG, "path": "x.png"},
        "source_pdf": "Some Paper.pdf", "method_section_title": "3 Method",
    }]  # fmt: skip
    buffer = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows), buffer)
    data = buffer.getvalue()
    pinned = importers.PAPERBANANA_REF._replace(sha256=hashlib.sha256(data).hexdigest())
    monkeypatch.setattr(importers, "PAPERBANANA_REF", pinned)
    requests: list[str] = []

    def hub(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        return httpx.Response(200, content=data)

    library = Library(tmp_path / "library")
    added = importers.import_paperbanana_ref(
        library, transport=httpx.MockTransport(hub)
    )
    assert added == 1 and requests[0].endswith(f"{pinned.revision}/{pinned.name}")
    exemplar = library.get("paperbanana-ref/ref_1")
    assert exemplar.topics == ["vision_perception"] and exemplar.paper == "Some Paper"
    assert library.image_path(exemplar.id).read_bytes()[:4] == b"\x89PNG"

    def consult(
        prompt: str, files: Mapping[str, bytes], *, title: str | None = None
    ) -> str:
        assert list(files) == ["figures.jpg"] and "Caption" not in prompt
        return 'Labels: {"0": {"topics": ["science_applications"], "structure": "linear_pipeline"}}'

    assert importers.label(library, consult) == 1
    labeled = Library(library.root).get(exemplar.id)
    # The structure is read; the topic the source gave stays.
    assert (
        labeled.topics == ["vision_perception"]
        and labeled.structure == "linear_pipeline"
    )
    assert importers.label(library, consult) == 0  # labeled ones are skipped


pytest.importorskip("pyarrow")


def test_the_search_tool_publishes_its_choices(make_pack, tmp_path) -> None:
    from figo.tools.base import iter_tools

    tools = ExemplarTools(make_pack(), _library(tmp_path), own_paper="", directions=1)
    schema = next(
        t for t in iter_tools(tools) if t.name == "find_exemplars"
    ).input_schema
    published = json.dumps(schema)
    # The ids are in the schema, not in a placeholder the agent never sees filled.
    assert "pipeline_with_inset" in published and "vision_perception" in published
    assert "{{" not in published


def test_only_figures_a_person_kept_are_used(make_pack, tmp_path) -> None:
    library = _library(tmp_path)
    library.add(Exemplar("b/blurry", "Paper B", "agent planner tools"), PNG)
    library.get("a/agent").review = "drop"
    library.save()
    found = [e.id for e in search(Library(library.root), "agent planner tools")]
    assert "b/blurry" not in found and "a/agent" not in found
    # Importing again keeps the verdict and the label.
    again = Library(library.root)
    again.add(Exemplar("a/agent", "Paper a/agent", "new caption"), PNG)
    assert again.get("a/agent").review == "drop"
    assert again.get("a/agent").structure == "method_shaped"


def test_figurebench_dev_reads_caption_and_text_from_the_latex(
    tmp_path, monkeypatch
) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    latex = (
        "Please determine whether the image is the key method figure\n\nIntroduction\n"
        "We propose X.\n\\begin{figure}[t]\\includegraphics{figs/overview.pdf}"
        "\\caption{Overview of X: an encoder and a decoder.\\label{fig:x}}\\end{figure}"
        "\nThe encoder maps inputs."
    )
    rows = [
        {"messages": [{"role": "system", "content": "s"}, {"role": "user", "content": latex},
                      {"role": "assistant", "content": "yes"}],
         "images": [f"images/{n}/{n}_overview.png"]}
        for n in ("2301.00001", "2301.00002")
    ]  # fmt: skip
    buffer = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows), buffer)
    data = buffer.getvalue()
    monkeypatch.setattr(importers, "FIGUREBENCH_DEV",
                        importers.FIGUREBENCH_DEV._replace(sha256=hashlib.sha256(data).hexdigest()))  # fmt: skip
    images = tmp_path / "images"
    (images / "2301.00001").mkdir(parents=True)
    (images / "2301.00001" / "2301.00001_overview.png").write_bytes(PNG)
    library = Library(tmp_path / "library")
    hub = httpx.MockTransport(lambda request: httpx.Response(200, content=data))
    # The second figure was never downloaded, so only the first comes in.
    assert importers.import_figurebench_dev(library, images, transport=hub) == 1
    exemplar = library.get("figurebench-dev/2301.00001")
    assert exemplar.caption == "Overview of X: an encoder and a decoder."
    assert "We propose X." in exemplar.text and "\\caption" not in exemplar.text
    assert exemplar.paper == "arXiv:2301.00001" and exemplar.review == ""
    # Older papers stay out when a first month is given.
    assert importers.import_figurebench_dev(Library(tmp_path / "recent"), images,
                                          since="2401", transport=hub) == 0  # fmt: skip


def test_a_paperdata_folder_comes_in_kept_with_its_paper(tmp_path) -> None:
    folder = tmp_path / "ccf"
    (folder / "figures").mkdir(parents=True)
    (folder / "figures" / "2601.00001v2-fig03.png").write_bytes(PNG)
    paper = {"arxiv_id": "2601.00001v2", "title": "Paper X", "venue": "CVPR 2026",
             "arxiv_url": "https://arxiv.org/abs/2601.00001v2", "license": "CC BY 4.0",
             "method": "M" * 5000}  # fmt: skip
    figure = {"id": "cvpr2026/2601.00001v2/fig03", "number": 3, "caption": "Overview of X.",
              "image": "figures/2601.00001v2-fig03.png", "topic": "unknown",
              "distinctions": ["Oral"]}  # fmt: skip
    lost = {**figure, "id": "cvpr2026/2601.00001v2/fig04", "number": 4,
            "image": "figures/2601.00001v2-fig04.png"}  # fmt: skip
    manifest = {"papers": [paper], "figures": [figure, lost]}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    library = Library(tmp_path / "library")
    # The second figure has no image, so only the first comes in.
    assert importers.import_paperdata(library, folder) == 1
    exemplar = Library(library.root).get("figo-ref/2601.00001v2-fig03")
    assert exemplar.review == "keep" and exemplar.paper == "Paper X"
    assert exemplar.caption == "Overview of X."
    assert len(exemplar.text) == importers.TEXT_CHARS
    # "unknown" is not a topic: labeling fills it in later.
    assert exemplar.topics == [] and exemplar.origin["distinctions"] == ["Oral"]
    assert library.image_path(exemplar.id).is_file()


def test_a_selection_brings_in_only_the_picked_figures_of_a_conference_export(
    tmp_path,
) -> None:
    folder = tmp_path / "posters"
    (folder / "figures").mkdir(parents=True)
    for name in ("iclr-1-fig01", "iclr-1-fig02"):
        (folder / "figures" / f"{name}.png").write_bytes(PNG)
    paper = {"paper_id": "iclr-1", "title": "Paper Y", "venue": "ICLR 2026",
             "arxiv_id": None, "arxiv_url": None, "distinctions": ["Poster"],
             "paper_pdf_url": "https://proceedings.example/y.pdf"}  # fmt: skip
    figures = [
        {"id": f"iclr2026/iclr-1/fig0{n}", "paper_id": "iclr-1", "number": str(n),
         "caption": f"Figure {n}.", "image": f"figures/iclr-1-fig0{n}.png",
         "topic": "vision_perception", "method": f"Method text {n}."}
        for n in (1, 2)
    ]  # fmt: skip
    manifest = {"papers": [paper], "figures": figures}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    selection = tmp_path / "selection.json"
    selection.write_text(
        json.dumps({"kept": ["iclr2026/iclr-1/fig02"]}), encoding="utf-8"
    )
    library = Library(tmp_path / "library")

    assert importers.import_paperdata(library, folder, selection=selection) == 1

    exemplar = Library(library.root).get("figo-ref/iclr-1-fig02")
    assert exemplar.review == "keep" and exemplar.text == "Method text 2."
    assert exemplar.topics == ["vision_perception"]
    assert exemplar.origin["proceedings"] == "https://proceedings.example/y.pdf"
    assert exemplar.origin["arxiv"] == "" and exemplar.origin["distinctions"] == [
        "Poster"
    ]
    assert [e.id for e in Library(library.root).all()] == [exemplar.id]
    selection.write_text(
        json.dumps({"kept": ["iclr2026/iclr-9/fig01"]}), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="iclr-9"):
        importers.import_paperdata(library, folder, selection=selection)


def test_figures_live_under_their_topic_and_move_with_it(tmp_path) -> None:
    library = Library(tmp_path / "lib")
    library.add(Exemplar("src/a", "Paper A", "caption"), PNG)
    library.add(
        Exemplar("src/b", "Paper B", "caption", topics=["agent_reasoning"]), PNG
    )
    library.save()
    root = library.root
    assert (root / "unlabeled/src/a.png").is_file()
    assert (root / "agent_reasoning/src/b.png").is_file()
    # A topic read later moves the file at the next save.
    library.get("src/a").topics = ["vision_perception"]
    library.save()
    assert not (root / "unlabeled/src/a.png").exists()
    assert Library(root).image_path("src/a") == root / "vision_perception/src/a.png"
    assert Library(root).image_path("src/a").is_file()
    # Removing deletes the file and the record.
    assert library.remove(["src/b", "src/ghost"]) == 1
    library.save()
    assert not (root / "agent_reasoning/src/b.png").exists()
    assert [e.id for e in Library(root).all()] == ["src/a"]


def test_kept_figures_are_analyzed_once_and_the_analysis_is_searched(tmp_path) -> None:
    from figo.figure.prompts import SKILLS_DIR
    from figo.skills import load_skills, section

    library = _library(tmp_path)
    library.get("a/agent").review = "drop"
    library.save()
    (reader,) = [s for s in load_skills(SKILLS_DIR) if s.name == "read-exemplar"]
    instructions = section(reader, "Read")
    asked = []

    def consult(
        prompt: str, files: Mapping[str, bytes], *, title: str | None = None
    ) -> str:
        asked.append(prompt)
        assert list(files) == ["figure.jpg"] and files["figure.jpg"][:2] == b"\xff\xd8"
        return "**Palette**: pale lavender cards with soft shadows."

    # Kept figures only (three of four), each once.
    assert importers.analyze(library, consult, instructions) == 3
    assert "**Composition**" in asked[0] and "Pick" not in asked[0]
    assert importers.analyze(library, consult, instructions) == 0
    reread = Library(library.root)
    assert reread.get("a/detector").analysis.startswith("**Palette**")
    # A query may ask for the look: the analysis is matched.
    reread.get("a/diffusion").analysis = "Stages as glossy teal cylinders."
    assert search(reread, "glossy teal cylinders", limit=1)[0].id == "a/diffusion"


def test_prune_deletes_only_the_unkept_figures_of_its_source(
    isolated_home, capsys
) -> None:
    from figo.cli.main import main

    png = (DEMO_DIR / "blueprint.png").read_bytes()
    library = Library.default()
    reviews: list[tuple[str, Review]] = [
        ("figurebench-dev/kept", "keep"),
        ("figurebench-dev/dropped", "drop"),
        ("figurebench-dev/unreviewed", ""),
        ("figo-ref/dropped", "drop"),  # another source: untouched
    ]
    for exemplar_id, review in reviews:
        library.add(Exemplar(exemplar_id, "P", "c", review=review), png)
    library.save()
    dropped_file = library.image_path("figurebench-dev/dropped")

    assert main(["--json", "library", "prune", "figurebench-dev"]) == 0
    data = json.loads(capsys.readouterr().out)["data"]
    assert data == {"removed": 2, "source": "figurebench-dev"}
    left = Library.default()
    assert sorted(e.id for e in left.all()) == [
        "figo-ref/dropped",
        "figurebench-dev/kept",
    ]
    # The figure's file goes with its record.
    assert not dropped_file.exists()

    assert main(["--json", "library", "list"]) == 0
    listed = json.loads(capsys.readouterr().out)["data"]
    assert listed["figures"] == 2
    assert listed["sources"] == {"figo-ref": 1, "figurebench-dev": 1}


def test_an_import_that_needs_a_folder_says_so(isolated_home, capsys) -> None:
    from figo.cli.main import main

    # A usage error exits 2 before anything is read, and names the fix.
    with pytest.raises(SystemExit) as exited:
        main(["library", "import", "figurebench-dev"])
    assert exited.value.code == 2
    assert "figurebench-dev needs --images" in capsys.readouterr().err
