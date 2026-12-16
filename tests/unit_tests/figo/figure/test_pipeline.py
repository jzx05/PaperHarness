"""The pipeline end to end through the CLI, with a replayed script: no model, no network."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.cli.groups import figure as figure_cli
from figo.cli.main import main
from figo.figure.pack import Pack
from tests.unit_tests.helpers import DEMO_DIR, TOY_PAPER

SCRIPT = DEMO_DIR / "script.json"
DEMO = json.loads(SCRIPT.read_text(encoding="utf-8"))
#: The asker decision, before the replay fixture quiets it for the runs.
ASKER = figure_cli._asker


def _script(tmp_path: Path, **phases: list[dict]) -> Path:
    """A script whose ``content_file`` paths point into the demo directory."""
    for steps in phases.values():
        for step in steps:
            if "content_file" in step.get("args", {}):
                step["args"]["content_file"] = str(
                    DEMO_DIR / step["args"]["content_file"]
                )
    path = tmp_path / "script.json"
    path.write_text(json.dumps(phases), encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def replay(quiet_asker):
    """Every run here is a replayed figure task: no model, no dialogs."""


@pytest.fixture
def cli(capsys, offline):
    """Run figo as pi does (``--json``) with ``script`` replayed; the exit code
    and the data come back."""

    def run(script: Path | None, *args: str | Path) -> tuple[int, dict]:
        if script is not None:
            offline(script)
        status = main(["--log-level", "WARNING", "--json", *map(str, args)])
        return status, json.loads(capsys.readouterr().out)["data"]

    return run


@pytest.mark.parametrize("folder", ["plain", "科研 项目"])
def test_a_figure_goes_from_idea_to_delivery(tmp_path: Path, cli, folder: str) -> None:
    # Non-ASCII paths with spaces are the norm on the user's machine.
    root = tmp_path / folder / "pack"
    status, out = cli(
        SCRIPT,
        "new",
        TOY_PAPER,
        "--pack",
        root,
    )
    assert status == 0 and out["status"] == "blueprint_ready"
    pack = Pack.open(root)
    assert [s["phase"] for s in pack.meta["sessions"]] == ["spec"]
    assert pack.meta["result"]["status"] == "blueprint_ready"
    assert pack.blueprint_path.is_file()
    report = pack.report_path.read_text(encoding="utf-8")
    assert "**Blueprint ready.**" in report and "`/figo-edit" in report


def test_stop_after_spec_then_resume_with_the_users_edits(tmp_path: Path, cli) -> None:
    root = tmp_path / "pack"
    status, out = cli(
        SCRIPT,
        "new",
        TOY_PAPER,
        "--pack",
        root,
        "--stop-after-spec",
    )
    assert status == 0 and out["status"] == "spec_ready"
    pack = Pack.open(root)
    assert pack.meta["spec"]["by"] == "agent" and not pack.source_path.exists()
    # The user reviews the spec and edits it; resuming freezes the edited spec.
    spec = json.loads(pack.spec_path.read_text(encoding="utf-8"))
    spec["title"] = "TinyLoop, reviewed"
    pack.spec_path.write_text(json.dumps(spec), encoding="utf-8")
    status, out = cli(
        SCRIPT,
        "resume",
        root,
    )
    assert status == 0 and out["status"] == "blueprint_ready"
    pack = Pack.open(root)
    assert pack.meta["spec"]["by"] == "user"
    assert [s["phase"] for s in pack.meta["sessions"]] == ["spec"]
    # A finished pack is not run again.
    with pytest.raises(SystemExit) as exited:
        main(["resume", str(root)])
    assert exited.value.code == 2


def test_stop_after_candidates_then_pick_without_drawing_again(
    tmp_path: Path, cli, monkeypatch
) -> None:
    from figo.figure import pipeline

    root = tmp_path / "pack"
    status, out = cli(
        SCRIPT, "new", TOY_PAPER, "--pack", root, "--no-ask", "--stop-after-candidates",
    )  # fmt: skip
    assert status == 0 and out["status"] == "spec_ready"
    pack = Pack.open(root)
    drawn = [c["name"] for c in pack.blueprint["candidates"] if c.get("image")]
    assert drawn and pack.chosen is None and not pack.blueprint_path.exists()

    # The pick comes later; the candidates are not drawn again for it.
    def redraw(*args, **kwargs):
        raise AssertionError("the candidates were drawn again")

    monkeypatch.setattr(pipeline, "make_candidates", redraw)
    status, out = cli(None, "resume", root)
    assert status == 0 and out["status"] == "blueprint_ready"
    pack = Pack.open(root)
    assert pack.chosen in drawn and pack.blueprint_path.is_file()


def test_a_spec_the_user_gives_skips_the_spec_session(tmp_path: Path, cli) -> None:
    root = tmp_path / "pack"
    status, _ = cli(
        SCRIPT,
        "new",
        TOY_PAPER,
        "--pack",
        root,
        "--spec",
        DEMO_DIR / "spec.json",
    )
    assert status == 0
    pack = Pack.open(root)
    assert pack.meta["spec"]["by"] == "user"
    assert pack.meta["result"]["status"] == "blueprint_ready"
    assert [s["phase"] for s in pack.meta["sessions"]] == []


def test_a_project_adds_a_second_figure_without_extracting_again(
    tmp_path: Path, cli
) -> None:
    status, out = cli(
        SCRIPT,
        "new",
        TOY_PAPER,
        "--spec",
        DEMO_DIR / "spec.json",
        "--stop-after-spec",
    )
    assert status == 0 and out["status"] == "spec_ready"
    first = Pack.open(Path(out["pack"]))
    project = first.project
    assert project is not None
    extracted = project.extracted_dir / "paper.md"
    before = extracted.read_text(encoding="utf-8")
    status, out = cli(
        SCRIPT,
        "new",
        project.root,
        "--figure",
        "training loop",
        "--spec",
        DEMO_DIR / "spec.json",
        "--stop-after-spec",
    )
    assert status == 0 and out["status"] == "spec_ready"
    second = Pack.open(Path(out["pack"]))
    from figo.figure.pack import Project

    current = Project.open(project.root)
    assert second.root.name == "fig-training-loop"
    assert second.extracted_dir.resolve() == current.extracted_dir.resolve()
    assert extracted.read_text(encoding="utf-8") == before
    assert current.current is not None
    assert current.current["id"] == "fig-training-loop"
    assert [item["id"] for item in current.figures] == [
        "fig-method",
        "fig-training-loop",
    ]


def test_a_spec_session_without_a_spec_stops_the_run(tmp_path: Path, cli) -> None:
    script = _script(tmp_path, spec=[{"tool": "paper_outline"}])
    root = tmp_path / "pack"
    status, out = cli(
        script,
        "new",
        TOY_PAPER,
        "--pack",
        root,
    )
    assert (
        status == 1
        and out["status"] == "new"
        and "without a frozen spec" in out["error"]
    )
    status, out = cli(
        SCRIPT,
        "resume",
        root,
    )
    assert status == 0 and out["status"] == "blueprint_ready"


def test_usage_errors_exit_with_2(tmp_path: Path, capsys) -> None:
    for args in (
        ["new", str(TOY_PAPER), "--aspect", "9:1"],
        ["new", str(TOY_PAPER), "--copy-to", "figure.docx"],
        ["new", str(TOY_PAPER), "--mask", "5:0.9,0.1,0.2,0.3"],
        [
            "new",
            str(TOY_PAPER),
            "--mask",
            "1:0,0,1,1",
        ],
        ["decide", str(tmp_path / "nowhere"), "accept"],
    ):
        with pytest.raises(SystemExit) as exited:
            main(args)
        assert exited.value.code == 2, args


def test_the_aspect_ratio_comes_from_config_and_must_be_drawable(
    tmp_path: Path, cli, capsys, isolated_home: Path
) -> None:
    (isolated_home / "config.toml").write_text(
        """[image]
aspect = "21:9"
[[image.models]]
api = "gemini"
base_url = "https://g/v1beta"
model = "nano"
api_key = "k"
""",
        encoding="utf-8",
    )
    with pytest.raises(SystemExit):
        main(["new", str(TOY_PAPER), "--aspect", "3:1", "--pack", str(tmp_path / "a")])
    assert "the aspect ratio 3 is not one the image models draw" in (
        capsys.readouterr().err
    )
    root = tmp_path / "pack"
    _status, _ = cli(
        SCRIPT, "new", TOY_PAPER, "--pack", root, "--stop-after-spec",
    )  # fmt: skip
    assert Pack.open(root).options.aspect_ratio == pytest.approx(21 / 9)


def test_a_resume_with_nothing_left_to_ask_asks_nobody(tmp_path: Path, cli) -> None:
    from figo.ask import DefaultAsker
    from figo.cli.main import build_parser
    from figo.planner.pi import BridgeAsker

    root = tmp_path / "pack"
    status, _ = cli(
        SCRIPT, "new", TOY_PAPER, "--pack", root, "--no-ask",
    )  # fmt: skip
    assert status == 0
    pack = Pack.open(root)
    # The spec and the blueprint are settled: a resume under pi asks nothing.
    args = build_parser().parse_args(["resume", str(root)])
    assert not args.no_ask
    assert isinstance(ASKER(args, args.no_ask or pack.settled), DefaultAsker)
    # An edited spec voids the blueprint, which the user must choose again in pi.
    pack.spec_path.write_text(
        pack.spec_path.read_text(encoding="utf-8") + "\n", encoding="utf-8"
    )
    assert isinstance(ASKER(args, False), BridgeAsker)


def test_the_plan_names_the_stages_and_what_a_resumed_pack_has(
    monkeypatch, make_pack
) -> None:
    from figo.figure import pipeline
    from figo.imagegen import ImageModel, ImageSettings

    images = ImageSettings(models=[ImageModel(api="gemini", model="m", base_url="-")])
    monkeypatch.setattr(pipeline, "_needs_style", lambda pack, directions: False)
    pack = make_pack()
    assert pipeline._stages(pack, images, False, False) == (
        ["prepare", "spec", "style", "blueprint", "deliver"],
        [],
    )
    assert pipeline._stages(pack, images, True, False)[0] == ["prepare", "spec"]
    assert pipeline._stages(pack, images, False, False, True)[0] == [
        "prepare", "spec", "style", "blueprint",
    ]  # fmt: skip
    # A frozen spec, a library with nothing to choose from: only the blueprint is left.
    specced = make_pack(
        json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
    )
    assert pipeline._stages(specced, images, False, False)[1] == ["spec", "style"]
    specced.update(blueprint={"candidates": [], "chosen": "c1"})
    assert pipeline._stages(specced, images, False, False)[1] == [
        "spec",
        "style",
        "blueprint",
    ]
