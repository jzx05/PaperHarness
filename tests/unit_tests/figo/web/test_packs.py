"""What ``figo web`` reads from packs: projects, candidates, runs, files."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.web import packs
from figo.web.packs import NotFound


def _write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A packs folder with one project of one figure, as figo writes them."""
    project = tmp_path / "packs" / "paper" / "proj"
    _write(project / "project.json", {"figures": [{"id": "fig-method", "title": "3 Method"}],
                                      "current": "fig-method"})  # fmt: skip
    fig = project / "figures" / "fig-method"
    _write(fig / "pack.json", {
        "blueprint": {"chosen": "c2", "candidates": [
            {"name": "c1", "model": "gemini", "image": "blueprint/candidates/c1.png",
             "prompt": "blueprint/candidates/c1.txt", "error": None,
             "screening": {"extra": ["Memory"]}},
            {"name": "c2", "model": "gpt", "image": "blueprint/blueprint.png",
             "prompt": "blueprint/candidates/c2.txt", "error": None},
        ]},
        "sessions": [{"phase": "spec", "run_id": "20261207-235534-spec",
                      "cost_usd": 1.5, "gate_passed": True}],
        "result": {"status": "blueprint_ready"},
    })  # fmt: skip
    (fig / "blueprint" / "candidates").mkdir(parents=True)
    (fig / "blueprint" / "candidates" / "c1.png").write_bytes(b"png1")
    (fig / "blueprint" / "blueprint.png").write_bytes(b"png2")
    _write(fig / "exemplars" / "exemplars.json", [
        {"direction": 1, "ids": ["a/1", "a/2"], "structure": "stage_panels",
         "images": ["set-1-1.png", "set-1-2.png"], "reference": "set-1-2.png"},
    ])  # fmt: skip
    run = fig / ".figo" / "runs" / "20261207-235534-spec"
    _write(run / "result.json", {"phase": "spec", "elapsed_s": 987.8,
                                 "verdict": {"passed": True}, "tool_calls": 2})  # fmt: skip
    _write(run / "system_prompt.md", "You write the spec.")
    _write(run / "user_prompt.md", "The paper is in extracted/.")
    _write(run / "tools.json", [{"name": "paper_outline"}, {"name": "submit_spec"}])
    _write(run / "trace.jsonl",
           '{"time": 1.0, "tool": "paper_outline", "arguments": {}, "error": null, "elapsed_s": 0.1}\n'
           '{"time": 2.0, "tool": "submit_spec", "arguments": {"path": "figure_spec.json"}, '
           '"error": "missing title", "elapsed_s": 0.2}\n')  # fmt: skip
    _write(fig / "notes" / "说明.md", "非 ASCII 的笔记")
    return tmp_path / "packs"


def test_projects_list_their_figures_with_state(root: Path) -> None:
    (project,) = packs.projects(root)
    assert project["id"] == "proj"
    (figure,) = project["figures"]
    assert figure["id"] == "proj/fig-method" and figure["title"] == "3 Method"
    assert figure["state"] == "blueprint_ready" and figure["chosen"] == "c2"
    assert figure["cost"] == 1.5


def test_a_figure_with_sessions_but_no_result_has_started(root: Path) -> None:
    meta = root / "paper" / "proj" / "figures" / "fig-method" / "pack.json"
    data = json.loads(meta.read_text(encoding="utf-8"))
    data.pop("result")
    _write(meta, data)
    assert packs.projects(root)[0]["figures"][0]["state"] == "started"


def test_candidates_and_references(root: Path) -> None:
    fig = packs.figure_dir(root, "proj/fig-method")
    found = packs.candidates(fig)
    assert [c["name"] for c in found["candidates"]] == ["c1", "c2"]
    assert found["candidates"][1]["chosen"] and found["candidates"][1]["image"] == (
        "blueprint/blueprint.png"
    )
    assert found["candidates"][0]["screening"] == {"extra": ["Memory"]}
    (direction,) = found["references"]
    assert direction["images"] == ["exemplars/set-1-1.png", "exemplars/set-1-2.png"]
    assert direction["reference"] == "exemplars/set-1-2.png"


def test_runs_and_one_run(root: Path) -> None:
    fig = packs.figure_dir(root, "proj/fig-method")
    (run,) = packs.runs(fig)
    assert run["id"] == "20261207-235534-spec" and run["phase"] == "spec"
    assert run["passed"] and run["elapsed_s"] == 987.8
    one = packs.run(fig, run["id"])
    assert one["system_prompt"] == "You write the spec."
    assert one["tools"] == ["paper_outline", "submit_spec"]
    assert [c["tool"] for c in one["calls"]] == ["paper_outline", "submit_spec"]
    assert one["calls"][1]["error"] == "missing title"
    with pytest.raises(NotFound):
        packs.run(fig, "../../..")


def test_the_tree_holds_non_ascii_names_and_skips_runs(root: Path) -> None:
    fig = packs.figure_dir(root, "proj/fig-method")
    tree = packs.tree(fig)
    assert "notes/说明.md" in tree and "pack.json" in tree
    assert not any(path.startswith(".figo/runs") for path in tree)
    assert packs.safe_file(fig, "notes/说明.md").read_text(encoding="utf-8") == (
        "非 ASCII 的笔记"
    )


def test_paths_outside_the_pack_are_refused(root: Path, tmp_path: Path) -> None:
    fig = packs.figure_dir(root, "proj/fig-method")
    secret = tmp_path / "secret.txt"
    secret.write_text("key", encoding="utf-8")
    (fig / "link.txt").symlink_to(secret)
    for bad in ("../../../../secret.txt", str(secret), "link.txt", "notes", ""):
        with pytest.raises(NotFound):
            packs.safe_file(fig, bad)


def test_a_figure_id_that_escapes_is_refused(root: Path) -> None:
    for bad in ("../x", "proj/../../x", "proj/nope", "/etc"):
        with pytest.raises(NotFound):
            packs.figure_dir(root, bad)


def test_the_report_is_read_or_empty(root: Path) -> None:
    fig = packs.figure_dir(root, "proj/fig-method")
    assert packs.report(fig) == ""
    _write(fig / "report.md", "# The blueprint")
    assert packs.report(fig) == "# The blueprint"


def test_a_pack_path_names_its_figure(root: Path, tmp_path: Path) -> None:
    fig = root / "paper" / "proj" / "figures" / "fig-method"
    assert packs.figure_id(root, str(fig)) == "proj/fig-method"
    assert packs.figure_id(root, str(fig) + "/") == "proj/fig-method"
    edit = root / "edit" / "e1"
    _write(edit / "edit.json", {})
    assert packs.figure_id(root, str(edit)) == "edit/e1"
    assert packs.figure_id(root, str(fig / ".." / ".." / ".." / "proj")) is None
    bare = root / "paper" / "proj" / "figures" / "fig-new"
    bare.mkdir(parents=True)
    assert packs.figure_id(root, str(bare)) is None  # pack.json not written yet
    assert packs.figure_id(root, "") is None


def _touch(path: Path, mtime: float) -> None:
    import os

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"png")
    os.utime(path, (mtime, mtime))


def test_each_stage_lists_its_pictures(root: Path) -> None:
    project = root / "paper" / "proj"
    fig = project / "figures" / "fig-method"
    (fig / "extracted").symlink_to(Path("..") / ".." / "extracted")
    for n in (2, 1):
        _touch(project / "extracted" / "pages" / f"p{n}.png", 100 + n)
    _touch(fig / "notes" / "web" / "b.png", 300)
    _touch(fig / "notes" / "web" / "a.jpg", 200)
    _write(fig / "notes" / "brief.md", "# Brief\n\n- Show the loop.")
    _touch(fig / "exemplars" / "set-1-2.png", 1)
    _touch(fig / "exemplars" / "set-1-1.png", 1)
    _write(fig / "exemplars" / "exemplars.json",
           [{"direction": 1, "reference": "set-1-2.png"}, {"direction": 2, "reference": None}])  # fmt: skip
    _touch(fig / "blueprint" / "candidates" / "c1.png", 400)
    _touch(fig / "blueprint" / "candidates" / "c2.png", 500)
    _touch(fig / "blueprint" / "blueprint.png", 600)

    def names(stage: str) -> list[str]:
        found = packs.stage_assets(fig, stage)["images"]
        assert all(Path(p).is_absolute() for p in found)
        return [Path(p).name for p in found]

    assert names("prepare") == ["p1.png", "p2.png"]
    assert names("spec") == ["a.jpg", "b.png"]  # oldest first: the newest is last
    assert packs.stage_assets(fig, "spec")["text"] == "# Brief\n\n- Show the loop."
    assert names("style") == ["set-1-1.png", "set-1-2.png"]
    assert names("references") == ["set-1-2.png"]
    assert names("blueprint") == ["c1.png", "c2.png"]
    assert names("deliver") == ["blueprint.png"]
    assert packs.stage_assets(fig, "nonsense") == {"images": [], "text": None}


def test_an_idea_shows_its_first_lines(root: Path) -> None:
    project = root / "paper" / "proj"
    fig = project / "figures" / "fig-method"
    _write(
        project / "input" / "科研 idea.md",
        "# TinyLoop\n\nA planner and a critic." + "x" * 2000,
    )
    found = packs.stage_assets(fig, "prepare")
    assert found["images"] == []
    assert found["text"].startswith("# TinyLoop\n\nA planner and a critic.")
    assert len(found["text"]) <= 600


def _edit_pack(root: Path, name: str = "e1", **meta: object) -> Path:
    pack = root / "edit" / name
    _write(pack / "edit.json", {
        "task": "edit", "source": "/tmp/figure.jpg",
        "versions": [{"image": "versions/v0.png"}, {"image": "versions/v1.png", "summary": "green"}],
        "rounds": [{"folder": "rounds/1", "request": "把 RMS 框改绿", "status": "kept"}],
        **meta,
    })  # fmt: skip
    return pack


def _poster_pack(root: Path, name: str = "p1", **meta: object) -> Path:
    pack = root / "poster" / name
    _write(pack / "pack.json", {
        "kind": "poster", "source": {"kind": "pdf"},
        "sessions": [{"phase": "brief", "cost_usd": 0.5}],
        "fill": {"passed": True, "rounds": 5},
        **meta,
    })  # fmt: skip
    _write(pack / "header.json", {"title": "A Poster"})
    return pack


def test_projects_list_edit_and_poster_packs(root: Path) -> None:
    _edit_pack(root)
    _poster_pack(root)
    groups = {group["id"]: group for group in packs.projects(root)}
    assert set(groups) == {"proj", "edit", "poster"}
    (edit,) = groups["edit"]["figures"]
    assert edit["id"] == "edit/e1" and edit["kind"] == "edit"
    assert edit["title"] == "把 RMS 框改绿" and edit["state"] == "edited"
    (poster,) = groups["poster"]["figures"]
    assert poster["id"] == "poster/p1" and poster["kind"] == "poster"
    assert poster["title"] == "A Poster" and poster["state"] == "passed"
    assert poster["cost"] == 0.5


def test_a_failed_edit_round_and_an_unfinished_poster_have_their_states(
    root: Path,
) -> None:
    _edit_pack(
        root, "bad", rounds=[{"folder": "rounds/1", "request": "x", "status": "failed"}]
    )
    _poster_pack(root, "mid", fill=None, template={"layout": "portrait-full"})
    groups = {group["id"]: group for group in packs.projects(root)}
    assert groups["edit"]["figures"][0]["state"] == "failed"
    assert groups["poster"]["figures"][0]["state"] == "filling"


def test_edit_and_poster_ids_resolve_to_their_packs(root: Path) -> None:
    edit = _edit_pack(root)
    poster = _poster_pack(root)
    assert packs.figure_dir(root, "edit/e1") == edit.resolve()
    assert packs.figure_dir(root, "poster/p1") == poster.resolve()
    assert packs.figure_id(root, str(edit)) == "edit/e1"
    assert packs.figure_id(root, str(poster)) == "poster/p1"
    for bad in ("edit/nope", "poster/nope", "edit/../edit/e1"):
        with pytest.raises(NotFound):
            packs.figure_dir(root, bad)
    # A poster pack's name under edit/ is not an edit pack.
    (root / "edit" / "p1").mkdir(parents=True)
    with pytest.raises(NotFound):
        packs.figure_dir(root, "edit/p1")


def test_edit_stages_show_their_pictures(root: Path) -> None:
    edit = _edit_pack(root)
    _touch(edit / "versions" / "v0.png", 100)
    _touch(edit / "versions" / "v1.png", 600)
    _touch(edit / "rounds" / "1" / "regions.png", 200)
    _touch(edit / "rounds" / "1" / "1.png", 300)
    _touch(edit / "rounds" / "1" / "1-raw.png", 310)
    svg = edit / "svg" / "v1"
    _touch(svg / "blueprint" / "blueprint.png", 10)
    _touch(svg / ".figo" / "revisions" / "r000" / "render.png", 20)
    _touch(svg / ".figo" / "revisions" / "r002" / "render.png", 30)
    _touch(svg / "exports" / "figure.png", 40)

    def names(stage: str) -> list[str]:
        found = packs.stage_assets(edit, stage)["images"]
        assert all(Path(p).is_absolute() for p in found)
        return [Path(p).name for p in found]

    assert names("edit") == ["v0.png", "regions.png", "1.png", "v1.png"]
    assert names("reconstruct") == [
        "blueprint.png", "render.png", "render.png", "figure.png",
    ]  # fmt: skip
    assert packs.stage_assets(edit, "nonsense") == {"images": [], "text": None}


def test_poster_stages_show_their_pictures(root: Path) -> None:
    poster = _poster_pack(root)
    _write(poster / "notes" / "brief.md", "# Poster brief")
    _touch(poster / "style" / "hero_band" / "1.jpg", 10)
    _touch(poster / "style" / "hero_band" / "2.jpg", 11)
    _touch(poster / "previews" / "1" / "c1.png", 20)
    _touch(poster / "previews" / "1" / "c2.png", 21)
    _touch(poster / "revisions" / "001" / "poster.png", 30)
    _touch(poster / "revisions" / "005" / "poster.png", 40)

    assert packs.stage_assets(poster, "brief") == {
        "images": [],
        "text": "# Poster brief",
    }

    def names(stage: str) -> list[str]:
        return [Path(p).name for p in packs.stage_assets(poster, stage)["images"]]

    assert names("style") == ["1.jpg", "2.jpg"]
    assert names("template") == ["c1.png", "c2.png"]
    assert names("fill") == ["poster.png", "poster.png"]


def test_poster_sessions_are_runs(root: Path) -> None:
    poster = _poster_pack(root)
    session = poster / "sessions" / "20261216-163528-brief"
    _write(session / "result.json", {
        "elapsed_s": 315.8, "tool_calls": {"read_paper": 2, "finish": 1},
        "passed": True, "agent_error": None,
    })  # fmt: skip
    _write(session / "system_prompt.md", "You brief.")
    _write(
        session / "trace.jsonl", '{"tool": "finish", "arguments": {}, "error": null}\n'
    )
    (run,) = packs.runs(poster)
    assert run["id"] == "20261216-163528-brief" and run["phase"] == "brief"
    assert run["passed"] and run["tool_calls"] == 3
    one = packs.run(poster, run["id"])
    assert one["system_prompt"] == "You brief."
    assert [c["tool"] for c in one["calls"]] == ["finish"]


def test_edit_and_poster_candidates_are_their_versions_and_previews(root: Path) -> None:
    edit = _edit_pack(root)
    poster = _poster_pack(root)
    found = packs.candidates(edit)
    assert found["kind"] == "edit"
    assert [c["name"] for c in found["candidates"]] == ["v0", "v1"]
    assert found["chosen"] == "v1" and found["candidates"][1]["chosen"]
    _write(poster / "previews" / "1" / "previews.json",
           [{"name": "c1", "image": "previews/1/c1.png", "label": "a"},
            {"name": "c2", "image": "previews/1/c2.png", "label": "b"}])  # fmt: skip
    _write(poster / "pack.json", {**_json_file(poster / "pack.json"),
                                  "template": {"preview": "previews/1/c2.png"}})  # fmt: skip
    shown = packs.candidates(poster)
    assert shown["kind"] == "poster" and shown["chosen"] == "c2"
    assert [c["image"] for c in shown["candidates"]] == [
        "previews/1/c1.png",
        "previews/1/c2.png",
    ]


def _json_file(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
