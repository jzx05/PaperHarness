"""The exemplar library: import, labels, search, and the figure task's use of it."""

from __future__ import annotations

import hashlib
import io
import json
from typing import Any

import httpx
import pytest

from paperharness.figure.blueprint import make_candidates
from paperharness.figure.exemplars import ExemplarTools, exemplar_inputs
from paperharness.figure.spec import load_spec
from paperharness.imagegen import ImageSettings
from paperharness.library import sources
from paperharness.library.search import search
from paperharness.library.store import Exemplar, Library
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
    dataset, revision, name, _ = sources.PAPERBANANA_REF
    monkeypatch.setattr(sources, "PAPERBANANA_REF",
                        (dataset, revision, name, hashlib.sha256(data).hexdigest()))  # fmt: skip
    requests: list[str] = []

    def hub(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        return httpx.Response(200, content=data)

    library = Library(tmp_path / "library")
    added = sources.import_paperbanana_ref(library, transport=httpx.MockTransport(hub))
    assert added == 1 and requests[0].endswith(f"{revision}/{name}")
    exemplar = library.get("paperbanana-ref/ref_1")
    assert exemplar.topics == ["vision_perception"] and exemplar.paper == "Some Paper"
    assert library.image_path(exemplar.id).read_bytes()[:4] == b"\x89PNG"

    def consult(prompt: str, files: dict[str, bytes]) -> str:
        assert list(files) == ["figures.jpg"] and "Caption" not in prompt
        return 'Labels: {"0": {"topics": ["science_applications"], "structure": "linear_pipeline"}}'

    assert sources.label(library, consult) == 1
    labeled = Library(library.root).get(exemplar.id)
    # The structure is read; the topic the source gave stays.
    assert (
        labeled.topics == ["vision_perception"]
        and labeled.structure == "linear_pipeline"
    )
    assert sources.label(library, consult) == 0  # labeled ones are skipped


def test_chosen_exemplars_go_to_the_image_model_with_their_text(
    make_pack, tmp_path, fake_image_model
) -> None:
    library = _library(tmp_path)
    pack = make_pack(DEMO_SPEC)
    tools = ExemplarTools(pack, library, own_paper="Paper a/agent")
    found = tools.find_exemplars("detection pipeline")
    assert found.images and "a/agent" not in json.dumps(found.data)
    assert tools.use_exemplars(
        [{"id": f"a/{n}", "borrow": "x y z"} for n in ("a", "b", "c", "d")]
    ).is_error  # type: ignore[list-item]
    from paperharness.figure.exemplars import Choice

    tools.use_exemplars([Choice(id="a/agent", borrow="a loop")])
    kept = tools.use_exemplars([Choice(id="a/segmenter", borrow="three panels")])
    assert not kept.is_error and exemplar_inputs(pack).ids == ("a/segmenter",)
    # The pack keeps what is sent, so it shows it even once the library changes.
    assert sorted(p.name for p in pack.exemplars_dir.iterdir()) == [
        "exemplar-1.png",
        "exemplars.json",
    ]
    library.image_path("a/segmenter").unlink()

    settings = ImageSettings.from_config(
        {"image": {"directions": 1, "models": [{"base_url": "https://x/v1", "model": "m", "api_key": "k"}]}},
        environ={},
    )  # fmt: skip
    records = make_candidates(pack, load_spec(pack.spec_path), settings)
    call: dict[str, Any] = fake_image_model[-1]
    assert [name for name, _ in call["references"]] == ["exemplar-1.png"]
    assert "Related figure 1 (lends: three panels)" in call["prompt"]
    assert "never copy their" in call["prompt"]
    assert records[0]["exemplars"] == ["a/segmenter"]


def test_without_a_library_the_spec_session_has_no_exemplar_tools(make_pack) -> None:
    from paperharness.figure.spec_toolkit import SpecToolkit

    pack = make_pack()
    toolkit = SpecToolkit(
        pack=pack, paper=pack.paper(), library=Library(pack.root / "none")
    )
    assert "find_exemplars" not in toolkit.tool_names()


pytest.importorskip("pyarrow")


def test_the_search_tool_publishes_its_choices(make_pack, tmp_path) -> None:
    from paperharness.tools.base import iter_tools

    tools = ExemplarTools(make_pack(), _library(tmp_path), own_paper="")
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
    # Importing again keeps the verdict and the label, and measures the figure.
    again = Library(library.root)
    again.add(Exemplar("a/agent", "Paper a/agent", "new caption"), PNG)
    assert again.get("a/agent").review == "drop"
    assert again.get("a/agent").structure == "method_shaped"
    assert again.get("a/agent").quality["short_side"] > 0
    # With nothing kept, the spec session offers no exemplar tools.
    from paperharness.figure.spec_toolkit import SpecToolkit

    unreviewed = Library(tmp_path / "fresh")
    unreviewed.add(Exemplar("c/x", "Paper C", "x"), PNG)
    pack = make_pack()
    names = SpecToolkit(pack=pack, paper=pack.paper(), library=unreviewed).tool_names()
    assert "find_exemplars" not in names


def test_blurry_and_small_figures_are_flagged(tmp_path) -> None:
    from PIL import Image, ImageDraw, ImageFilter

    from paperharness.library.quality import flags, measure

    crisp = Image.new("RGB", (800, 500), "white")
    ImageDraw.Draw(crisp).rectangle([100, 100, 700, 400], outline="black", width=3)
    crisp.save(tmp_path / "crisp.png")
    crisp.filter(ImageFilter.GaussianBlur(4)).save(tmp_path / "blurry.png")
    crisp.resize((200, 125)).save(tmp_path / "small.png")
    assert flags(measure(tmp_path / "crisp.png")) == []
    assert flags(measure(tmp_path / "blurry.png")) == ["blurry"]
    assert "small" in flags(measure(tmp_path / "small.png"))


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
    monkeypatch.setattr(sources, "FIGUREBENCH_DEV",
                        sources.FIGUREBENCH_DEV._replace(sha256=hashlib.sha256(data).hexdigest()))  # fmt: skip
    images = tmp_path / "images"
    (images / "2301.00001").mkdir(parents=True)
    (images / "2301.00001" / "2301.00001_overview.png").write_bytes(PNG)
    library = Library(tmp_path / "library")
    hub = httpx.MockTransport(lambda request: httpx.Response(200, content=data))
    # The second figure was never downloaded, so only the first comes in.
    assert sources.import_figurebench_dev(library, images, transport=hub) == 1
    exemplar = library.get("figurebench-dev/2301.00001")
    assert exemplar.caption == "Overview of X: an encoder and a decoder."
    assert "We propose X." in exemplar.text and "\\caption" not in exemplar.text
    assert exemplar.paper == "arXiv:2301.00001" and exemplar.review == ""
