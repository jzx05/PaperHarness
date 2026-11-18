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
                     structure=structure),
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
