"""The spec session's toolkit: submitting and freezing the spec, and choosing the sketch."""

from __future__ import annotations

import json
from pathlib import Path

import httpx

from figo.figure.pack import FigureOptions
from figo.figure.pipeline import create_pack
from figo.figure.prompts import spec_prompts
from figo.figure.spec_tools import SpecTools
from figo.imagegen import ImageSettings
from figo.tools.toolkit import MAX_GATE_REFUSALS
from tests.unit_tests.figo.figure.test_web_tools import PNG
from tests.unit_tests.helpers import make_pdf, spec_data


def _toolkit(pack) -> SpecTools:
    return SpecTools(pack=pack, paper=pack.paper())


def _write(toolkit: SpecTools, data: dict | str) -> dict:
    content = data if isinstance(data, str) else json.dumps(data)
    toolkit.execute_tool(
        "write_text_file", {"path": "figure_spec.json", "content": content}
    )
    return toolkit.execute_tool("submit_spec", {}).data


def test_a_valid_spec_is_frozen_and_becomes_read_only(make_pack) -> None:
    pack = make_pack()
    toolkit = _toolkit(pack)
    assert "use_paper_figure" not in toolkit.tool_names()
    assert _write(toolkit, "{oops")["error"]["code"] == "invalid_spec"
    problems = _write(toolkit, spec_data(title=""))["error"]["message"]
    assert problems.startswith("title:")
    assert not pack.spec_frozen
    accepted = _write(toolkit, spec_data())
    assert accepted["frozen"] is True and accepted["components"] == 2
    assert pack.spec_frozen and pack.meta["spec"]["by"] == "agent"
    # Frozen: neither the file tools nor another submission can change it.
    denied = toolkit.execute_tool(
        "write_text_file", {"path": "figure_spec.json", "content": "{}"}
    )
    assert denied.data["error"]["code"] == "permission_denied"
    assert (
        toolkit.execute_tool("submit_spec", {}).data["error"]["code"] == "spec_frozen"
    )
    assert "read-only" in toolkit.guard_edit(pack.spec_path)


def test_the_session_may_not_end_without_a_spec(make_pack) -> None:
    toolkit = _toolkit(make_pack())
    for _ in range(MAX_GATE_REFUSALS):
        refused = toolkit.execute_tool(
            "finish", {"status": "success", "summary": "done"}
        )
        assert refused.data["error"]["code"] == "finish_refused"
    assert toolkit.before_stop() is None  # the refusals are spent
    assert toolkit.verdict().passed is False


def test_the_spec_must_agree_with_the_inputs(make_pack) -> None:
    pack = make_pack(aspect_ratio=2.0)
    toolkit = _toolkit(pack)
    assert "the user asked for 2" in _write(toolkit, spec_data())["error"]["message"]
    # There is no sketch, so the spec may not describe one.
    sketched = spec_data(aspect_ratio=2.0, sketch="Fig. 1")
    assert "there is no sketch" in _write(toolkit, sketched)["error"]["message"]
    assert _write(toolkit, spec_data(aspect_ratio=2.0))["frozen"] is True


def test_the_aspect_ratio_is_one_the_image_models_draw(make_pack) -> None:
    pack = make_pack()
    images = ImageSettings(aspects=("16:9", "21:9"))
    toolkit = SpecTools(pack=pack, paper=pack.paper(), images=images)
    refused = _write(toolkit, spec_data())["error"]["message"]
    assert "not one the image models draw" in refused and "21:9" in refused
    assert _write(toolkit, spec_data(aspect_ratio=2.333))["frozen"] is True
    system, _ = spec_prompts(pack, pack.paper(), may_ask=True, images=images)
    assert "16:9 (1.78), 21:9 (2.33)" in system


def test_a_paper_figure_is_cropped_as_the_sketch(tmp_path: Path) -> None:
    pdf = make_pdf(
        tmp_path / "paper.pdf", ["# Method\n\nThe encoder.", "Figure 2: overview."]
    )
    pack = create_pack(
        pdf,
        options=FigureOptions(),
        sketch_figure="Fig. 2",
        root=tmp_path / "pack",
    )
    toolkit = _toolkit(pack)
    assert "use_paper_figure" in toolkit.tool_names()
    assert (
        "use_paper_figure"
        in _write(toolkit, spec_data(sketch="Fig. 2"))["error"]["message"]
    )
    assert toolkit.verdict().findings[0]["check"] == "sketch"
    bad = toolkit.execute_tool(
        "use_paper_figure", {"page": 9, "box": [0, 0, 1, 1], "figure": "Fig. 2"}
    )
    assert bad.data["error"]["code"] == "bad_box"
    cropped = toolkit.execute_tool(
        "use_paper_figure",
        {"page": 2, "box": [0.1, 0.05, 0.9, 0.3], "figure": "Fig. 2"},
    )
    assert cropped.images and pack.sketch_path.is_file()
    assert pack.sketch == {
        "kind": "paper_figure",
        "hint": "Fig. 2",
        "figure": "Fig. 2",
        "page": 2,
        "box": [0.1, 0.05, 0.9, 0.3],
    }
    # With a sketch, the spec must say where it comes from.
    assert (
        "where the sketch comes from"
        in _write(toolkit, spec_data())["error"]["message"]
    )
    assert _write(toolkit, spec_data(sketch="Fig. 2 on page 2"))["frozen"] is True
    assert toolkit.verdict().passed
    late = toolkit.execute_tool(
        "use_paper_figure", {"page": 1, "box": [0, 0, 1, 1], "figure": "x"}
    )
    assert late.data["error"]["code"] == "spec_frozen"


def test_a_thin_prompt_an_excluded_look_or_unnamed_text_is_returned(
    make_pack,
) -> None:
    """The image model enlarges what a short prompt leaves vague, obeys a look
    the image rules exclude, and draws every quoted label."""
    pack = make_pack()
    toolkit = _toolkit(pack)
    thin = _write(
        toolkit, spec_data(image_prompts=["An Encoder box feeds a Decoder box " * 3])
    )
    assert (
        "image prompt 1 has 21 words for 2 components; write at least 80"
        in (thin["error"]["message"])
    )
    good = spec_data()["image_prompts"][0]
    looks = _write(
        toolkit,
        spec_data(
            image_prompts=[
                good + " The modules sit in a tinted band with a curved arrow back."
            ]
        ),
    )["error"]["message"]
    assert "a tinted region ('tinted')" in looks and "a curved arrow" in looks
    texts = _write(
        toolkit,
        spec_data(image_prompts=[good + " The arrow is labelled 'latent bottleneck'."]),
    )["error"]["message"]
    assert "'latent bottleneck'" in texts
    # A label the spec names, or a lone symbol, is fine.
    named = good + " The arrow is labelled 'Decoder' and the input 'x'."
    assert _write(toolkit, spec_data(image_prompts=[named]))["frozen"] is True


def test_the_spec_session_gets_a_shell_for_web_research(make_pack, monkeypatch) -> None:
    """Only the spec session looks things up on the web by default."""
    from figo.figure import pipeline

    calls: list[dict] = []
    monkeypatch.setattr(pipeline, "build_planner", lambda **kw: calls.append(kw))
    pack = make_pack()
    options = pipeline.AgentOptions()
    for phase in ("spec", "style", "draw"):
        options.planner_for(pack, pack.root, phase)
    assert [c["allow_bash"] for c in calls] == [True, False, False]
    assert [c["allow_web"] for c in calls] == [True, True, False]
    system, _ = spec_prompts(pack, pack.paper(), may_ask=True)
    assert "web-research" in pipeline.with_skills(system, "spec")


def test_the_spec_session_registers_the_web_tools(make_pack) -> None:
    toolkit = _toolkit(make_pack())
    assert {"web_search", "web_fetch"} <= set(toolkit.tool_names())


def _web(request: httpx.Request) -> httpx.Response:
    """Any page or figure the spec session opens: a small PNG."""
    return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})


def test_a_spec_without_research_is_frozen_with_a_note(make_pack) -> None:
    """Research is asked for, not required: the result says it was skipped."""
    pack = make_pack()
    accepted = _write(_toolkit(pack), spec_data())
    assert accepted["frozen"] is True and "web-research" in accepted["research"]


def test_an_opened_and_cited_figure_of_another_paper_needs_no_note(make_pack) -> None:
    pack = make_pack()
    toolkit = SpecTools(pack=pack, paper=pack.paper(), web=httpx.MockTransport(_web))
    other = "https://arxiv.org/html/2407.01812v1/fig1.png"
    _note(toolkit, f"1. EDP — {other} — how the robot is drawn\n")
    toolkit.execute_tool("web_fetch", {"url": other})
    accepted = _write(toolkit, spec_data())
    assert accepted["frozen"] is True and "research" not in accepted


def test_the_papers_own_page_or_an_unopened_one_still_gets_the_note(make_pack) -> None:
    pack = make_pack()
    toolkit = SpecTools(pack=pack, paper=pack.paper(), web=httpx.MockTransport(_web))
    title = "-".join(pack.paper().title.lower().split())
    own = f"https://example.org/{title}.png"
    toolkit.execute_tool("web_fetch", {"url": own})
    unopened = "https://arxiv.org/html/2407.01812v1/fig1.png"
    _note(toolkit, f"1. This paper — {own} — its figure\n2. EDP — {unopened} — robot\n")
    assert "research" in _write(toolkit, spec_data())


def test_a_recorded_fruitless_search_needs_no_note(make_pack) -> None:
    pack = make_pack()
    toolkit = _toolkit(pack)
    _note(toolkit, "## Searched\n\n- tiny loop figure: nothing related (offline)\n")
    assert "research" not in _write(toolkit, spec_data())


def _note(toolkit: SpecTools, text: str) -> None:
    toolkit.execute_tool(
        "write_text_file", {"path": "notes/sources.md", "content": text}
    )
