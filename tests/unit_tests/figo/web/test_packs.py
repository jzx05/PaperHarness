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
    assert packs.figure_id(root, str(edit)) is None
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
