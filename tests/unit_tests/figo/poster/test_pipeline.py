"""``figo poster new``: from a paper PDF through the brief, the template the
user picks, and the fill, to a printed poster, with every agent replayed."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pymupdf = pytest.importorskip("pymupdf")
pytest.importorskip("playwright")

from figo.cli.main import main  # noqa: E402
from figo.poster import templates  # noqa: E402
from figo.poster.pack import PLACEHOLDER, PosterPack  # noqa: E402

QUESTIONS = {"questions": [{
    "id": "q-canvas", "question": "Which canvas?", "why": "It picks the layouts.",
    "options": ["Portrait A0", "Landscape"], "recommended": 0,
}]}  # fmt: skip
BRIEF = "# Poster\n\nThe rule is fast.\n\n## Assumptions\n\n- None\n"
HEADER = {
    "title": "Screening Is Fast", "authors": "A. Author<sup>1</sup>",
    "affiliations": "<sup>1</sup>Somewhere", "venue": "TestConf", "year": "2026",
    "paper_url": "https://example.org/paper", "method_figure": "fig1.png",
    "method_caption": "The rule screens predictors.",
}  # fmt: skip


def _paper(folder: Path) -> Path:
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 60), "Screening Is Fast", fontsize=16)
    page.insert_text(
        (72, 90), "The rule speeds up the lasso path 78.8 times.", fontsize=10
    )
    page.draw_rect(
        pymupdf.Rect(100, 120, 500, 220), color=(0, 0, 1), fill=(0.8, 0.8, 1)
    )
    page.insert_text((72, 250), "Figure 1: The rule screens predictors.", fontsize=10)
    page.draw_rect(
        pymupdf.Rect(150, 280, 450, 380), color=(1, 0, 0), fill=(1, 0.8, 0.8)
    )
    page.insert_text((72, 410), "Figure 2: Time against predictors.", fontsize=10)
    path = folder / "paper.pdf"
    doc.save(path)
    return path


def _spec(*, numbers: list[str]) -> dict:
    cards = templates.cards("portrait-half")
    return {"orientation": "portrait", "sections": [
        {"id": card, "claims": [{"id": f"{card}-1", "text": "The rule is fast.",
                                  "numbers": numbers if card == "key-result" else []}],
         "figures": ["fig2.png"] if card == "key-result" else []}
        for card in cards
    ]}  # fmt: skip


def _write(path: str, data: object) -> dict:
    content = data if isinstance(data, str) else json.dumps(data)
    return {"tool": "write_text_file", "args": {"path": path, "content": content}}


def test_a_paper_becomes_a_poster_pack_whose_spec_the_brief_freezes(
    tmp_path: Path, offline, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = tmp_path / "script.json"
    script.write_text(json.dumps({"poster-brief": [
        _write("notes/questions.json", QUESTIONS),
        {"tool": "ask_user", "args": {"question_id": "q-canvas"}},
        _write("notes/brief.md", BRIEF),
        {"tool": "confirm_brief"},
        _write("header.json", HEADER),
        # A number the paper does not print is refused; the copy as printed passes.
        _write("poster_spec.json", _spec(numbers=["78.80"])),
        {"tool": "submit_spec"},
        _write("poster_spec.json", _spec(numbers=["78.8"])),
        {"tool": "submit_spec"},
        _write("header.json", {**HEADER, "title": "Changed"}),
        {"tool": "finish", "args": {"status": "success", "summary": "planned"}},
    ]}), encoding="utf-8")  # fmt: skip
    bridge = offline(script)
    # The template step and the fill have their own test; this one stops before.
    import figo.poster.pipeline as pipeline

    def stop(*args, **kwargs):
        raise ValueError("stop after the brief")

    monkeypatch.setattr(pipeline, "choose_template", stop)
    with pytest.raises(SystemExit):  # figo reports the error and exits
        main(["poster", "new", str(_paper(tmp_path))])

    (root,) = [
        Path(params["pack"]) for method, params in bridge.requests if method == "pack"
    ]
    pack = PosterPack.open(root)
    assert root.parent.name == "poster"
    assert (pack.input_dir / "paper.pdf").is_file() and pack.project_root is None
    assert sorted(p.name for p in pack.figures.glob("*.png")) == [
        "fig1.png",
        "fig2.png",
    ]
    assert (pack.extracted_dir / "paper.md").is_file()
    # The poster reads text and figures only: no page images.
    assert not (pack.extracted_dir / "pages").exists()
    assert pack.status == "spec_ready" and pack.spec_intact()
    # The header was frozen with the spec; the later write was refused.
    assert json.loads(pack.header_path.read_text())["title"] == HEADER["title"]
    (session,) = pack.root.glob("sessions/*-brief/transcript.jsonl")
    steps = [json.loads(line) for line in session.read_text().splitlines()]
    submits = [s["error"] for s in steps if s["tool"] == "submit_spec"]
    assert submits == ["invalid_spec", None]
    assert steps[-2]["error"] is not None  # the frozen header


def test_the_user_picks_a_template_and_the_fill_prints_the_poster(
    tmp_path: Path, offline, renderer
) -> None:
    from figo.ask import DefaultAsker
    from figo.poster import pipeline
    from figo.poster.pipeline import ANOTHER, create_pack

    pack = create_pack(_paper(tmp_path))
    pack.spec_path.write_text(json.dumps(_spec(numbers=["78.8"])), encoding="utf-8")
    pack.header_path.write_text(json.dumps(HEADER), encoding="utf-8")
    pack.freeze_spec(by="agent")

    asked = []

    class Asker(DefaultAsker):
        def ask(self, question, *, accepted):
            asked.append(question)
            if len(asked) == 1:  # the first set: ask for another
                from figo.ask import Answer

                return Answer(question.id, ANOTHER, option=len(question.options) - 1)
            return super().ask(question, accepted=accepted)

    script = tmp_path / "script.json"
    script.write_text(json.dumps({"poster-fill": [
        {"tool": "render", "args": {"whole_poster": True}},
        {"tool": "finish", "args": {"status": "success", "summary": "as is"}},
    ]}), encoding="utf-8")  # fmt: skip
    offline(script)

    status = pipeline.run(pack, asker=Asker(), renderer=renderer)

    assert [q.id for q in asked] == ["q-template-1", "q-template-2"]
    assert all(len(q.images) == len(q.options) - 1 for q in asked)
    assert all(Path(image).is_file() for q in asked for image in q.images)
    chosen = pack.meta["template"]
    assert templates.LAYOUTS[chosen["layout"]] == "portrait" and chosen["round"] == 2
    # Each card got its word range from its measured area, and the spec was
    # frozen again with it.
    spec = json.loads(pack.spec_path.read_text())
    assert all(len(section["words"]) == 2 for section in spec["sections"])
    assert pack.spec_intact() and pack.meta["spec"]["by"] == "harness"
    assert not PLACEHOLDER.findall(pack.template)
    assert 'src="figures/fig1.png"' in pack.template
    assert 'src="figures/qr-paper.png"' in pack.template
    assert (pack.root / "paper.md").is_file()
    # One render, and the gate's verdict on a poster of bare claims.
    assert status == "needs_decision" == pack.status
    assert pack.pdf.is_file()
    summary = pipeline.summary(pack, status)
    assert summary["gate"] == {"passed": False}
    assert Path(summary["poster"]).is_file()
    assert summary["exports"] == [str(pack.pdf)]


def _poster_library() -> None:
    """Three portrait directions, two posters each, in the temp home's library."""
    import io

    from PIL import Image

    from figo.library.posters import Poster, PosterLibrary

    buffer = io.BytesIO()
    Image.new("RGB", (250, 500), "white").save(buffer, format="PNG")
    png = buffer.getvalue()
    library = PosterLibrary.default()
    for layout in ("hero_band", "columns", "rows"):
        for number in (1, 2):
            library.add(
                Poster(
                    f"{layout}-{number}",
                    f"Paper {layout} {number}",
                    "We study a method.",
                    "portrait",
                    1000,
                    2000,
                    layout=layout,
                    columns=2,
                    topics=["generative_learning"],
                    review="keep",
                    analysis="**Page structure**: two columns under one title bar.",
                ),
                png,
            )
    library.save()


def _style_set(direction: str) -> dict:
    ids = [f"{direction}-1", f"{direction}-2"]
    return {
        "direction": direction,
        "ids": ids,
        "contract": {
            "palette": [{"hex": "#8f2437", "role": "title bar", "evidence": ids}],
            "chrome": {"value": "elevated", "evidence": ids},
            "titlebar": {"value": "band", "evidence": ids},
            "density": {"value": "balanced", "evidence": ids},
            "figures": "One wide method figure under its card.",
        },
    }


def test_the_look_comes_from_the_poster_library_and_guides_the_template(
    tmp_path: Path, offline, renderer
) -> None:
    from figo.ask import Answer
    from figo.poster import pipeline
    from figo.poster.pipeline import create_pack
    from figo.poster.style import contract

    _poster_library()
    pack = create_pack(_paper(tmp_path))
    pack.spec_path.write_text(json.dumps(_spec(numbers=["78.8"])), encoding="utf-8")
    pack.header_path.write_text(json.dumps(HEADER), encoding="utf-8")
    pack.freeze_spec(by="agent")
    script = tmp_path / "script.json"
    script.write_text(json.dumps({
        "poster-style": [
            {"tool": "find_posters", "args": {"query": "screening", "layout": "hero_band"}},
            {"tool": "induce_style", "args": {"sets": [
                _style_set(direction) for direction in ("hero_band", "columns", "rows")
            ]}},
            {"tool": "finish", "args": {"status": "success", "summary": "look kept"}},
        ],
        "poster-fill": [
            {"tool": "render", "args": {"whole_poster": True}},
            {"tool": "finish", "args": {"status": "success", "summary": "as is"}},
        ],
    }), encoding="utf-8")  # fmt: skip
    offline(script)

    class Asker:
        def __init__(self) -> None:
            self.questions = []

        def ask(self, question, *, accepted):
            self.questions.append(question)
            return Answer(
                question.id,
                question.options[question.recommended],
                option=question.recommended,
            )

    asker = Asker()
    status = pipeline.run(pack, asker=asker, renderer=renderer)

    # One pick per direction, then the template.
    assert [q.id for q in asker.questions] == [
        "q-reference-columns",
        "q-reference-hero-band",
        "q-reference-rows",
        "q-template-1",
    ]
    assert all(len(q.images) == 2 for q in asker.questions[:3])
    records = contract.load_style(pack)
    assert [record["direction"] for record in records] == [
        "columns",
        "hero_band",
        "rows",
    ]
    assert all(record["reference"] in record["images"] for record in records)
    # The look picked the parts: elevated cards, the burgundy theme.
    chosen = pack.meta["template"]
    assert chosen["direction"] in ("hero_band", "columns", "rows")
    assert chosen["style"] == "elevated" and chosen["theme"] == "burgundy"
    # No logo zone in the titlebar to match the band: the fallback says so.
    assert chosen["titlebar"] in ("pv6", "pv7") and chosen["note"] == "no library match"
    shown = json.loads((pack.previews_dir / "1" / "previews.json").read_text())
    assert all("look" in preview["label"] for preview in shown)
    # Only the fonts the page names were copied into the pack.
    assert sorted(p.name for p in (pack.root / "assets" / "fonts").iterdir()) == [
        "texgyretermes-bold.ttf",
        "texgyretermes-regular.ttf",
    ]
    # The fill was told the look and may read the reference poster.
    (prompt,) = pack.root.glob("sessions/*-fill/system_prompt.md")
    text = prompt.read_text(encoding="utf-8")
    assert "The look was induced from 2 real posters" in text
    assert "Reference poster" in text
    assert status == pack.status == "needs_decision"


def test_a_second_poster_of_the_same_pdf_reuses_its_project(tmp_path: Path) -> None:
    from figo.poster.pipeline import create_pack

    stages: list[str] = []

    def events(kind: str, data: dict) -> None:
        if kind == "stage":
            stages.append(data["stage"])

    pdf = _paper(tmp_path)  # one file; two runs of the same paper
    first = create_pack(pdf, events=events)
    assert stages[:3] == [
        "downloading the paper",
        "extracting the paper",
        "cropping the paper's figures",
    ]
    stages.clear()
    second = create_pack(pdf, events=events)
    # The second poster links the first poster's extraction: nothing is re-extracted.
    assert second.project_root == first.root
    assert stages == ["reusing the extracted paper", "cropping the paper's figures"]
    assert first.root != second.root
    assert (second.root / "extracted").resolve() == (first.root / "extracted").resolve()


def test_only_the_latest_revision_keeps_its_picture(tmp_path: Path) -> None:
    from figo.poster.pack import PosterPack

    pack = PosterPack.create(tmp_path / "pack", source={"kind": "pdf"})
    pack.cards_dir.mkdir()
    pack.save_revision(1, {"a": "<p>One.</p>"}, b"first", {"a": {}})
    pack.save_revision(2, {"a": "<p>Two.</p>"}, b"second", {"a": {}})
    # Cards and numbers stay for every round; only the newest page is drawn.
    assert (pack.revision(1) / "cards" / "a.html").is_file()
    assert (pack.revision(1) / "measure.json").is_file()
    assert not (pack.revision(1) / "poster.png").exists()
    assert (pack.revision(2) / "poster.png").read_bytes() == b"second"


def test_progress_lists_sessions_even_before_the_first(tmp_path: Path) -> None:
    from figo.poster.pipeline import progress

    pack = PosterPack.create(tmp_path / "poster", source={"kind": "pdf"})
    shown = progress(pack)
    assert shown["status"] == "new" and shown["sessions"] == []
    assert shown["next"] == "the brief session"
    pack.update(sessions=[{"phase": "brief", "elapsed_s": 12.0, "cost_usd": 0.1}])
    assert progress(pack)["sessions"] == [
        {"phase": "brief", "elapsed_s": 12.0, "cost_usd": 0.1, "gate_passed": None}
    ]
