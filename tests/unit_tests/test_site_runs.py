"""Scripts that copy one real run's results into the showcase site."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest
from PIL import Image

SITE = Path(__file__).resolve().parents[2] / "examples" / "scripts" / "site"

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50">
<defs><style>@font-face{font-family:'PH Termes';src:url('assets/fonts/texgyretermes-regular.ttf') format('truetype')}</style></defs>
<g id="node-a" ph-role="node"><rect x="1" y="1" width="20" height="10"/><text>A</text></g>
<g id="illus-dog" ph-role="element"><image href="assets/blueprint/dog.png" x="80" y="1" width="10" height="10"/></g>
<g id="node-b" ph-role="node"><rect x="50" y="1" width="20" height="10"/><text>B</text></g>
</svg>"""


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, SITE / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _extract(pack: Path, out: Path, slug: str = "dog", title: str = "A Dog Paper"):
    return _load("extract_rebuild").extract_rebuild(pack, out, slug, title)


def _pack(root: Path, *, passed: bool = True) -> Path:
    """A reconstruction pack: figure.svg, its fonts, the original, the gate's scene."""
    (root / "assets" / "fonts").mkdir(parents=True)
    (root / "assets" / "fonts" / "texgyretermes-regular.ttf").write_bytes(b"ttf")
    (root / "assets" / "blueprint").mkdir()
    (root / "assets" / "blueprint" / "dog.png").write_bytes(b"png")
    (root / "assets" / "blueprint" / "unused.png").write_bytes(b"png")
    (root / "blueprint").mkdir()
    Image.new("RGB", (400, 200), "white").save(root / "blueprint" / "blueprint.png")
    (root / "figure.svg").write_text(SVG, encoding="utf-8")
    counts = {"error": 0 if passed else 2, "warning": 0, "info": 0}
    result = {
        "status": "passed" if passed else "needs_decision",
        "revision": 21,
        "verdict": {
            "passed": passed,
            "counts": counts,
            "classes": {"coverage": {"passed": passed, "errors": counts["error"]}},
        },
        "exports": ["exports/figure.pdf", "exports/figure.drawio"],
    }
    (root / "pack.json").write_text(json.dumps({"result": result}), encoding="utf-8")
    scene = {
        "canvas": [100.0, 50.0],
        "objects": [
            {"id": "node-a", "role": "node", "texts": ["A"], "bbox": [1, 1, 20, 10]},
            {"id": "node-b", "role": "node", "texts": ["B"], "bbox": [50, 1, 20, 10]},
        ],
    }
    revision = root / ".figo" / "revisions" / "r021"
    revision.mkdir(parents=True)
    (revision / "scene.json").write_text(json.dumps(scene), encoding="utf-8")
    return root


def test_a_passed_reconstruction_is_copied_with_its_parts_and_verdict(
    tmp_path: Path,
) -> None:
    out = tmp_path / "site"
    data = _extract(_pack(tmp_path / "pack"), out)

    assert [p["id"] for p in data["parts"]] == ["node-a", "node-b"]
    assert data["parts"][0] == {
        "id": "node-a",
        "role": "node",
        "texts": ["A"],
        "bbox": [1, 1, 20, 10],
    }
    assert data["verdict"] == {
        "passed": True,
        "revision": 21,
        "errors": 0,
        "warnings": 0,
        "classes": ["coverage"],
    }
    assert data["canvas"] == [100.0, 50.0]
    assert data["title"] == "A Dog Paper"
    written = json.loads(
        (out / "data" / "rebuild" / "dog.json").read_text(encoding="utf-8")
    )
    assert written == data


def test_the_svg_points_its_fonts_at_the_site_and_the_files_are_copied(
    tmp_path: Path,
) -> None:
    out = tmp_path / "site"
    _extract(_pack(tmp_path / "pack"), out)

    svg = (out / "img" / "rebuild" / "dog" / "figure.svg").read_text(encoding="utf-8")
    assert "url('fonts/texgyretermes-regular.ttf')" in svg
    assert "assets/fonts" not in svg
    assert (out / "fonts" / "texgyretermes-regular.ttf").read_bytes() == b"ttf"
    # Other files are resolved against the page too, so they move with the example.
    assert 'href="img/rebuild/dog/assets/blueprint/dog.png"' in svg
    assert (out / "img/rebuild/dog/assets/blueprint/dog.png").read_bytes() == b"png"
    assert not (out / "img/rebuild/dog/assets/blueprint/unused.png").exists()
    with Image.open(out / "img" / "rebuild" / "dog" / "original.jpg") as original:
        assert original.format == "JPEG" and original.width == 400


def test_a_reconstruction_that_did_not_pass_the_gate_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="did not pass"):
        _extract(_pack(tmp_path / "pack", passed=False), tmp_path / "site")


def test_a_part_text_split_round_its_subscripts_is_joined(tmp_path: Path) -> None:
    pack = _pack(tmp_path / "pack")
    scene_path = pack / ".figo" / "revisions" / "r021" / "scene.json"
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    scene["objects"][0]["texts"] = ["d / 2,t / 1", "τ(x, d / 1 / , d / 2 / )"]
    scene_path.write_text(json.dumps(scene), encoding="utf-8")

    data = _extract(pack, tmp_path / "site")

    assert data["parts"][0]["texts"] == ["d2,t1", "τ(x, d1, d2)"]


def test_the_index_lists_each_example_once_in_the_order_added(tmp_path: Path) -> None:
    out = tmp_path / "site"
    pack = _pack(tmp_path / "pack")
    _extract(pack, out, "dog", "A Dog Paper")
    _extract(pack, out, "cat", "A Cat Paper")
    _extract(pack, out, "dog", "A Dog Paper, revised")

    index = json.loads((out / "data" / "rebuild" / "index.json").read_text("utf-8"))
    assert index == [
        {"slug": "dog", "title": "A Dog Paper, revised", "parts": 2},
        {"slug": "cat", "title": "A Cat Paper", "parts": 2},
    ]


def test_a_slug_that_is_not_a_plain_name_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="slug"):
        _extract(_pack(tmp_path / "pack"), tmp_path / "site", "../escape", "x")


def _poster_pack(root: Path, *, passed: bool = True, pages: int = 1) -> Path:
    """A poster pack: a printed poster.pdf, its template choice, header, fill verdict."""
    import pymupdf

    root.mkdir(parents=True)
    doc = pymupdf.open()
    for _ in range(pages):
        page = doc.new_page(width=300, height=420)
        page.insert_text((40, 60), "Poster title")
    doc.save(root / "poster.pdf")
    meta = {
        "kind": "poster",
        "template": {
            "layout": "portrait-full",
            "style": "framed",
            "theme": "mono",
            "direction": "hero_band",
        },
        "fill": {"passed": passed, "rounds": 5, "findings": []},
        "sessions": [
            {"phase": "brief", "elapsed_s": 300.0},
            {"phase": "fill", "elapsed_s": 340.0},
        ],
    }
    (root / "pack.json").write_text(json.dumps(meta), encoding="utf-8")
    header = {"title": "A Poster Paper", "authors": "Ann<sup>1</sup>, Bo<sup>2</sup>"}
    (root / "header.json").write_text(json.dumps(header), encoding="utf-8")
    return root


def _extract_poster(pack: Path, out: Path):
    return _load("extract_poster").extract_poster(pack, out)


def test_a_passed_poster_is_rendered_and_described(tmp_path: Path) -> None:
    out = tmp_path / "site"
    data = _extract_poster(_poster_pack(tmp_path / "pack"), out)

    assert data["title"] == "A Poster Paper"
    assert data["authors"] == "Ann, Bo"  # markup dropped
    assert data["orientation"] == "portrait"
    assert data["layout"] == "full"
    assert data["style"] == "framed"
    assert data["theme"] == "mono"
    assert data["rounds"] == 5
    assert data["minutes"] == 11  # 640 s of sessions, rounded
    assert data["image"] == "img/poster/poster.jpg"
    with Image.open(out / data["image"]) as image:
        assert image.format == "JPEG" and image.width == 1800
        assert image.height == round(1800 * 420 / 300)
    assert (out / "img" / "poster" / "poster.pdf").read_bytes()[:4] == b"%PDF"
    written = json.loads((out / "data" / "poster.json").read_text(encoding="utf-8"))
    assert written == data


def test_a_poster_whose_gate_did_not_pass_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="did not pass"):
        _extract_poster(_poster_pack(tmp_path / "pack", passed=False), tmp_path / "s")


def test_a_poster_printed_on_more_than_one_page_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="2 pages"):
        _extract_poster(_poster_pack(tmp_path / "pack", pages=2), tmp_path / "s")


def _edit_pack(root: Path, *, kept: bool = True) -> Path:
    """An edit pack: v0, and (when kept) a v1 from round 2 with its plan."""
    (root / "versions").mkdir(parents=True)
    Image.new("RGB", (2000, 900), "white").save(root / "versions" / "v0.png")
    versions: list[dict[str, object]] = [{"image": "versions/v0.png"}]
    if kept:
        Image.new("RGB", (2000, 900), "green").save(root / "versions" / "v1.png")
        versions.append(
            {"image": "versions/v1.png", "summary": "Make both boxes green.",
             "round": "rounds/2", "passed": True}
        )  # fmt: skip
    (root / "rounds" / "2").mkdir(parents=True)
    plan = {
        "request": "把两个框改成绿色",
        "summary": "Make both boxes green.",
        "changes": [
            {"id": "c1", "target": "Upper box", "region": [10, 20, 30, 40]},
            {"id": "c2", "target": "Lower box", "region": [10, 80, 30, 40]},
        ],
    }
    (root / "rounds" / "2" / "plan.json").write_text(json.dumps(plan), "utf-8")
    attempts = [{"attempt": 1, "model": "an-image-model", "seconds": 19.4}]
    (root / "rounds" / "2" / "round.json").write_text(
        json.dumps({"attempts": attempts}), "utf-8"
    )
    rounds = [
        {"folder": "rounds/1", "request": "把两个框改成绿色", "status": "failed"},
        {
            "folder": "rounds/2",
            "request": "把两个框改成绿色",
            "status": "kept" if kept else "failed",
        },
    ]
    meta = {"task": "edit", "versions": versions, "rounds": rounds}
    (root / "edit.json").write_text(json.dumps(meta, ensure_ascii=False), "utf-8")
    return root


def test_a_kept_edit_round_is_copied_as_before_and_after(tmp_path: Path) -> None:
    out = tmp_path / "site"
    data = _load("extract_edit").extract_edit(_edit_pack(tmp_path / "pack"), out)

    assert data["request"] == "把两个框改成绿色"  # the user's own words
    assert data["summary"] == "Make both boxes green."
    assert data["changes"] == [
        {"id": "c1", "target": "Upper box", "region": [10, 20, 30, 40]},
        {"id": "c2", "target": "Lower box", "region": [10, 80, 30, 40]},
    ]
    assert data["model"] == "an-image-model"
    assert data["rounds"] == 2  # the run took two rounds to pass
    assert data["size"] == [2000, 900]  # region coordinates are in this size
    for name in ("before", "after"):
        with Image.open(out / data[name]) as image:
            assert image.format == "JPEG" and image.width == 1600
    written = json.loads((out / "data" / "edit.json").read_text(encoding="utf-8"))
    assert written == data


def test_an_edit_with_no_kept_round_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no kept round"):
        _load("extract_edit").extract_edit(
            _edit_pack(tmp_path / "pack", kept=False), tmp_path / "site"
        )


def _session(path: Path) -> Path:
    """A pi session log as /figo-paper writes it: notes from figo, questions, a summary."""
    rows = [
        {"type": "session", "timestamp": "2026-12-15T15:28:13.000Z"},
        {"type": "custom", "customType": "figo-task", "timestamp": "2026-12-15T15:28:14.000Z",
         "data": {"root": "/home/someone/packs/paper/x/figures/fig-method", "running": True}},
        {"type": "custom_message", "customType": "figo-phase", "timestamp": "2026-12-15T15:30:00.000Z",
         "content": "## Task\n\n- Idea: 4 Method\n"},
        {"type": "message", "timestamp": "2026-12-15T15:34:00.000Z",
         "message": {"role": "assistant", "content": [
             {"type": "text", "text": "I'll ask which contribution should lead."},
             {"type": "toolCall", "name": "ask_user", "arguments": {"question_id": "q-focus"}}]}},
        {"type": "custom", "customType": "figo-note", "timestamp": "2026-12-15T15:34:30.000Z",
         "data": {"title": "↳ The complete efficiency story.", "tone": "quiet"}},
        {"type": "custom", "customType": "figo-note", "timestamp": "2026-12-15T15:35:00.000Z",
         "data": {"title": "↳ auto: 21:9 (2.33) (Which canvas shape?)", "tone": "quiet"}},
        {"type": "custom", "customType": "figo-note", "timestamp": "2026-12-15T15:40:58.000Z",
         "data": {"title": "spec session ended", "tone": "info",
                  "facts": [["gate", "passed"], ["agent", "did not finish"]]}},
        {"type": "custom", "customType": "figo-note", "timestamp": "2026-12-15T15:45:47.000Z",
         "data": {"title": "Candidates", "lines": ["✓ c2 drawn", "✓ c1 drawn"]}},
        {"type": "custom", "customType": "figo-note", "timestamp": "2026-12-15T15:45:47.100Z",
         "data": {"title": "Blueprint: c1",
                  "images": ["/home/someone/packs/paper/x/blueprint/candidates/c1.png"]}},
        {"type": "custom", "customType": "figo-note", "timestamp": "2026-12-15T15:45:47.200Z",
         "data": {"title": "Blueprint ready", "kind": "summary", "tone": "success",
                  "facts": [["time", "14m16s"], ["file", "/home/someone/packs/x.png"]]}},
    ]  # fmt: skip
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return path


def _questions(path: Path) -> Path:
    questions = {
        "questions": [
            {
                "id": "q-focus",
                "question": "What should the overview make obvious first?",
                "options": ["The branches.", "The complete efficiency story."],
            }
        ]
    }
    path.write_text(json.dumps(questions), encoding="utf-8")
    return path


def test_a_session_becomes_a_replay_of_what_the_terminal_showed(tmp_path: Path) -> None:
    replay = _load("extract_session").extract_session(
        _session(tmp_path / "s.jsonl"),
        _questions(tmp_path / "q.json"),
        command="/figo-paper 2509.17186",
        out=tmp_path / "site",
    )

    kinds = [line["kind"] for line in replay["lines"]]
    assert (
        kinds[0] == "command" and replay["lines"][0]["text"] == "/figo-paper 2509.17186"
    )
    question = next(line for line in replay["lines"] if line["kind"] == "question")
    assert question["text"] == "What should the overview make obvious first?"
    assert question["options"] == ["The branches.", "The complete efficiency story."]
    assert question["answer"] == "The complete efficiency story."
    auto = [line for line in replay["lines"] if line["kind"] == "answer"]
    assert auto[-1]["text"] == "21:9 (2.33)" and auto[-1]["auto"] is True
    shown = [{k: v for k, v in line.items() if k != "at"} for line in replay["lines"]]
    assert {"kind": "fact", "text": "gate passed"} in shown
    assert {"kind": "item", "text": "✓ c2 drawn"} in shown
    assert shown[-1] == {"kind": "done", "text": "Blueprint ready · 14m16s"}
    assert replay["lines"][-1]["at"] == 1054
    # Times are seconds from the start, so the replay keeps the run's real pace.
    assert replay["lines"][0]["at"] == 0
    assert replay["duration"] == 1054  # 15:28:13 to 15:45:47
    # No local path ever reaches the site.
    assert "/home/" not in json.dumps(replay)
