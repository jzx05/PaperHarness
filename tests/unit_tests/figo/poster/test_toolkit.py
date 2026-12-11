"""The poster fill phase as a session: tools, path policy, gate, scripted run."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

TEMPLATE = """<!doctype html><html><head><style>
@page { size: 300px 700px; margin: 0 }
body { margin: 0 } p { margin: 0; line-height: 46.4px; font-size: 32px }
.card { box-sizing: border-box; height: 300px; padding: 20px; margin-bottom: 20px;
        display: flex; flex-direction: column }
.fill img { display: block; height: 200px; width: 200px }
</style></head><body>
<div data-measure-role="poster"><div data-measure-role="column">
<div class="card" data-measure-role="card" data-section="a">{{CARD:a}}</div>
<div class="card" data-measure-role="card" data-section="b">{{CARD:b}}</div>
</div></div></body></html>"""
SPEC = {"sections": [
    {"id": "a", "words": [1, 40], "claims": [{"id": "gain", "text": "A 42% gain",
                                              "numbers": ["42%"]}]},
    {"id": "b", "words": [0, 40], "claims": []},
]}  # fmt: skip
PICTURE = '<p class="fill"><img src="figures/x.png" alt=""></p>'


def _run(tmp_path: Path) -> Path:
    from PIL import Image

    run = tmp_path / "run"
    (run / "cards").mkdir(parents=True)
    (run / "figures").mkdir()
    buffer = io.BytesIO()
    Image.new("RGB", (200, 220), "gray").save(buffer, "PNG")
    (run / "figures" / "x.png").write_bytes(buffer.getvalue())
    (run / "template.html").write_text(TEMPLATE, encoding="utf-8")
    (run / "poster_spec.json").write_text(json.dumps(SPEC), encoding="utf-8")
    (run / "cards" / "a.html").write_text("<p>Start.</p>", encoding="utf-8")
    (run / "cards" / "b.html").write_text(PICTURE + "<p>Done.</p>", encoding="utf-8")
    (run / "header.json").write_text("{}", encoding="utf-8")
    # A pack past its brief and template steps: the next step is the fill.
    meta = {"kind": "poster", "project": ".", "spec": {"by": "agent"},
            "template": {"layout": "test"}}  # fmt: skip
    (run / "pack.json").write_text(json.dumps(meta), encoding="utf-8")
    return run


def test_the_agent_writes_only_cards(renderer, tmp_path: Path) -> None:
    from figo.poster.fill.toolkit import PosterToolkit
    from figo.poster.pack import PosterPack

    run = _run(tmp_path)
    toolkit = PosterToolkit(PosterPack.open(run), renderer)
    assert toolkit.guard_edit(run / "cards" / "a.html") is None
    for path in ("template.html", "poster_spec.json", "levers.json", "revisions/x"):
        assert "outside allowed" in (toolkit.guard_edit(run / path) or "")
    assert toolkit.guard_read(run / "poster_spec.json") is None


def test_a_lever_out_of_range_is_refused(renderer, tmp_path: Path) -> None:
    from figo.poster.fill.toolkit import PosterToolkit
    from figo.poster.pack import PosterPack

    toolkit = PosterToolkit(PosterPack.open(_run(tmp_path)), renderer)
    result = toolkit.execute_tool(
        "set_lever", {"target": "a", "lever": "gap", "value": 90.0}
    )
    assert result.data["error"]["code"] == "bad_lever"
    assert "within 0.0–60.0" in result.data["error"]["message"]


def test_the_text_size_is_one_lever_for_the_whole_poster(renderer, tmp_path) -> None:
    from figo.poster.compile import compose
    from figo.poster.fill.toolkit import PosterToolkit
    from figo.poster.pack import PosterPack

    run = PosterPack.open(_run(tmp_path))
    toolkit = PosterToolkit(run, renderer)
    refused = toolkit.execute_tool(
        "set_lever", {"target": "a", "lever": "font_scale", "value": 1.1}
    )
    assert "no lever 'font_scale'" in refused.data["error"]["message"]

    before = run.state()
    toolkit.execute_tool(
        "set_lever", {"target": "poster", "lever": "font_scale", "value": 1.05}
    )
    after = run.state()
    assert all(before[card] != after[card] for card in run.cards)
    page, _ = compose(run.template, run.fragments(), run.levers(), run.figures)
    assert ".figo-body { font-size: 1.05em; }" in page


def test_a_fill_passes_once_the_spec_is_met(renderer, tmp_path: Path, offline) -> None:
    from figo.poster.fill.session import fill_session
    from figo.poster.pack import PosterPack

    run = _run(tmp_path)
    unmarked = PICTURE + "<p>A 42% gain.</p>"
    marked = PICTURE + '<p data-spec-id="gain">A 42% gain.</p>'
    script = tmp_path / "script.json"
    script.write_text(json.dumps({"poster-fill": [
        {"tool": "render", "args": {"whole_poster": True}},
        {"tool": "write_text_file", "args": {"path": "cards/a.html", "content": unmarked}},
        {"tool": "finish", "args": {"status": "success", "summary": "filled"}},
        {"tool": "write_text_file", "args": {"path": "cards/a.html", "content": marked}},
        {"tool": "finish", "args": {"status": "success", "summary": "filled"}},
    ]}), encoding="utf-8")  # fmt: skip

    offline(script)
    outcome = fill_session(PosterPack.open(run), renderer)

    assert outcome["passed"], outcome["findings"]
    assert outcome["gate_refusals"] == 1
    assert outcome["rounds"] == 3  # render, and one per write
    assert outcome["agent_finish"]["status"] == "success"
    first = json.loads((run / "history.json").read_text())[0]
    assert first["side"] == {"a": -1, "b": 0}


def test_the_prompt_names_the_cards_and_the_skills(tmp_path: Path) -> None:
    from figo.poster.fill.prompts import prompts
    from figo.poster.pack import PosterPack

    system, user = prompts(PosterPack.open(_run(tmp_path)))
    assert "(a, b)" in system and "x.png" in system
    assert "poster-fill" in system and "poster-writing" in system
    assert str(tmp_path / "run") in user


@pytest.fixture(autouse=True)
def _pil() -> None:
    pytest.importorskip("PIL")


def test_writes_of_one_response_are_measured_once(renderer, tmp_path: Path) -> None:
    from figo.poster.fill.toolkit import PosterToolkit
    from figo.poster.pack import PosterPack

    run = _run(tmp_path)
    toolkit = PosterToolkit(PosterPack.open(run), renderer)
    # pi runs a response's writes, then each write's hook: both files are new by
    # the time the first hook measures.
    (run / "cards" / "a.html").write_text(PICTURE + "<p>One.</p>", encoding="utf-8")
    (run / "cards" / "b.html").write_text(PICTURE + "<p>Two.</p>", encoding="utf-8")
    first = toolkit.after_edit(run / "cards" / "a.html")
    second = toolkit.after_edit(run / "cards" / "b.html")
    assert toolkit.rounds == 1
    assert first == second


def test_the_faithfulness_review_sends_unsupported_text_back_once_per_state(
    renderer, tmp_path: Path
) -> None:
    from figo.poster.fill.review import cards_text
    from figo.poster.fill.toolkit import PosterToolkit
    from figo.poster.pack import PosterPack

    root = _run(tmp_path)
    (root / "paper.md").write_text("# Paper\n\nA 42% gain.\n", encoding="utf-8")
    asked: list[dict[str, bytes]] = []

    def consult(prompt: str, files: dict[str, bytes], *, title=None) -> str:
        asked.append(dict(files))
        return '- b: "Done." -- not in the paper' if len(asked) == 1 else "NONE"

    run = PosterPack.open(root)
    toolkit = PosterToolkit(run, renderer, consult=consult)
    first = toolkit.critique()
    assert first is not None and '- b: "Done."' in first
    assert b"A 42% gain" in asked[0]["paper.md"]
    assert asked[0]["cards.md"].decode() == cards_text(run.fragments())
    assert toolkit.critique() is None and len(asked) == 1  # same state: not asked again

    (root / "cards" / "b.html").write_text(PICTURE + "<p>Gain.</p>", encoding="utf-8")
    assert toolkit.critique() is None and len(asked) == 2
    assert [r["unsupported"] for r in toolkit.faithfulness.rounds()] == [
        ['b: "Done." -- not in the paper'],
        [],
    ]


def test_card_text_is_what_a_reader_sees() -> None:
    from figo.poster.fill.review import cards_text

    text = cards_text({"r": '<ul><li><b>Fast</b> &amp; small</li><li>2&times;</li></ul>'
                            "<table><tr><td>A</td><td>1</td></tr></table>"})  # fmt: skip
    assert text == "## r\n\nFast & small\n2×\nA | 1 |\n"
