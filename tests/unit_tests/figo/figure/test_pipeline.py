"""The pipeline end to end through the CLI, with the scripted planner: no model, no network."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.cli.main import main
from figo.pack import Pack
from tests.unit_tests.helpers import DEMO_DIR, TOY_PAPER

SCRIPT = DEMO_DIR / "script.json"
DEMO = json.loads(SCRIPT.read_text(encoding="utf-8"))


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


def _cli(capsys, *args: str | Path) -> tuple[int, dict]:
    """Run figo as pi does (``--json``); returns the exit code and the data."""
    status = main(["--log-level", "WARNING", "--json", *map(str, args)])
    return status, json.loads(capsys.readouterr().out)["data"]


@pytest.mark.parametrize("folder", ["plain", "科研 项目"])
def test_a_figure_goes_from_idea_to_delivery(
    tmp_path: Path, capsys, folder: str
) -> None:
    # Non-ASCII paths with spaces are the norm on the user's machine.
    root = tmp_path / folder / "pack"
    status, out = _cli(
        capsys,
        "new",
        TOY_PAPER,
        "--pack",
        root,
        "--planner",
        "scripted",
        "--script",
        SCRIPT,
    )
    assert status == 0 and out["status"] == "passed"
    pack = Pack.open(root)
    assert [s["phase"] for s in pack.meta["sessions"]] == ["spec", "draw"]
    # The first draft was sent back once; the fixed one passed.
    assert pack.meta["result"]["gate_refusals"] == 1
    assert pack.meta["result"]["agent_finish"]["status"] == "success"
    assert (root / "exports" / "figure.pdf").is_file() and (
        root / "exports" / "figure.png"
    ).is_file()
    # The draw.io export, with its nodes and the connectors that join them.
    drawio = (root / "exports" / "figure.drawio").read_text(encoding="utf-8")
    assert 'id="node-critic"' in drawio and 'edge="1"' in drawio
    assert "exports/figure.drawio" in pack.meta["result"]["exports"]
    assert isinstance(pack.meta["result"]["drawio_warnings"], list)
    report = pack.report_path.read_text(encoding="utf-8")
    assert "**Passed.**" in report and "| Coverage | pass |" in report
    run_ids = [session["run_id"] for session in pack.meta["sessions"]]
    assert [run_id.rsplit("-", 1)[-1] for run_id in run_ids] == ["spec", "draw"]
    draw_run = pack.runs_dir / run_ids[1]
    record = json.loads((draw_run / "result.json").read_text(encoding="utf-8"))
    assert record["verdict"]["passed"] is True and record["revisions"]["created"] >= 2
    prompt = (draw_run / "system_prompt.md").read_text(encoding="utf-8")
    assert "node-critic" in prompt and "{{" not in prompt


def test_stop_after_spec_then_resume_with_the_users_edits(
    tmp_path: Path, capsys
) -> None:
    root = tmp_path / "pack"
    status, out = _cli(
        capsys,
        "new",
        TOY_PAPER,
        "--pack",
        root,
        "--stop-after-spec",
        "--planner",
        "scripted",
        "--script",
        SCRIPT,
    )
    assert status == 0 and out["status"] == "spec_ready"
    pack = Pack.open(root)
    assert pack.meta["spec"]["by"] == "agent" and not pack.source_path.exists()
    # The user reviews the spec and edits it; resuming freezes the edited spec.
    spec = json.loads(pack.spec_path.read_text(encoding="utf-8"))
    spec["title"] = "TinyLoop, reviewed"
    pack.spec_path.write_text(json.dumps(spec), encoding="utf-8")
    status, out = _cli(
        capsys, "resume", root, "--planner", "scripted", "--script", SCRIPT
    )
    assert status == 0 and out["status"] == "passed"
    pack = Pack.open(root)
    assert pack.meta["spec"]["by"] == "user"
    assert [s["phase"] for s in pack.meta["sessions"]] == ["spec", "draw"]
    # A delivered pack is not run again.
    with pytest.raises(SystemExit) as exited:
        main(["resume", str(root), "--planner", "scripted", "--script", str(SCRIPT)])
    assert exited.value.code == 2


def test_a_failing_figure_waits_for_the_users_decision(tmp_path: Path, capsys) -> None:
    flawed = [
        {
            "tool": "write_text_file",
            "args": {"path": "figure.svg", "content_file": "v1.svg"},
        }
    ]
    flawed += [{"tool": "finish", "args": {"status": "success", "summary": "done"}}] * 4
    script = _script(tmp_path, spec=DEMO["spec"], draw=flawed)
    root, target = tmp_path / "pack", tmp_path / "paper" / "fig" / "method.pdf"
    status, out = _cli(
        capsys,
        "new",
        TOY_PAPER,
        "--pack",
        root,
        "--copy-to",
        target,
        "--planner",
        "scripted",
        "--script",
        script,
    )
    assert status == 1 and out["status"] == "needs_decision"
    pack = Pack.open(root)
    assert pack.meta["result"]["gate_refusals"] == 3
    # Only a figure that passed is copied unasked.
    assert not target.exists()
    assert "Needs your decision" in pack.report_path.read_text(encoding="utf-8")
    status, out = _cli(
        capsys, "decide", root, "accept", "--note", "good enough for a draft"
    )
    assert status == 0 and out["status"] == "accepted"
    assert target.is_file() and out["copied_to"] == str(target.resolve())
    report = Pack.open(root).report_path.read_text(encoding="utf-8")
    assert "**accepted**: good enough for a draft" in report


def test_a_figure_that_passes_is_copied_into_the_paper_project(
    tmp_path: Path, capsys
) -> None:
    target = tmp_path / "paper" / "figures" / "method.svg"
    status, out = _cli(
        capsys,
        "new",
        TOY_PAPER,
        "--pack",
        tmp_path / "pack",
        "--copy-to",
        target,
        "--planner",
        "scripted",
        "--script",
        SCRIPT,
    )
    assert status == 0 and out["copied_to"] == str(target.resolve())
    assert target.read_text(encoding="utf-8").startswith("<svg")


def test_a_spec_the_user_gives_skips_the_spec_session(tmp_path: Path, capsys) -> None:
    root = tmp_path / "pack"
    status, _ = _cli(
        capsys,
        "new",
        TOY_PAPER,
        "--pack",
        root,
        "--spec",
        DEMO_DIR / "spec.json",
        "--planner",
        "scripted",
        "--script",
        SCRIPT,
    )
    assert status == 0
    pack = Pack.open(root)
    assert pack.meta["spec"]["by"] == "user"
    assert [s["phase"] for s in pack.meta["sessions"]] == ["draw"]


def test_a_spec_session_without_a_spec_stops_the_run(tmp_path: Path, capsys) -> None:
    script = _script(tmp_path, spec=[{"tool": "paper_outline"}])
    root = tmp_path / "pack"
    status, out = _cli(
        capsys,
        "new",
        TOY_PAPER,
        "--pack",
        root,
        "--planner",
        "scripted",
        "--script",
        script,
    )
    assert (
        status == 1
        and out["status"] == "new"
        and "without a frozen spec" in out["error"]
    )
    status, out = _cli(
        capsys, "resume", root, "--planner", "scripted", "--script", SCRIPT
    )
    assert status == 0 and out["status"] == "passed"


def test_check_judges_the_current_figure(tmp_path: Path, capsys) -> None:
    root = tmp_path / "pack"
    _cli(
        capsys,
        "new",
        TOY_PAPER,
        "--pack",
        root,
        "--planner",
        "scripted",
        "--script",
        SCRIPT,
    )
    status, out = _cli(capsys, "check", root)
    assert status == 0 and out["passed"] is True
    # A hand edit that breaks the figure is judged as a new revision.
    pack = Pack.open(root)
    pack.write_source(
        pack.read_source().replace('ph-label="Critic"', 'ph-label="Judge"')
    )
    status, out = _cli(capsys, "check", root)
    assert status == 1 and out["classes"]["coverage"]["passed"] is False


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
            "--planner",
            "scripted",
            "--script",
            str(SCRIPT),
        ],
        ["decide", str(tmp_path / "nowhere"), "accept"],
    ):
        with pytest.raises(SystemExit) as exited:
            main(args)
        assert exited.value.code == 2, args


def test_the_aspect_ratio_comes_from_config_and_must_be_drawable(
    tmp_path: Path, capsys, isolated_home: Path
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
    status, _ = _cli(
        capsys, "new", TOY_PAPER, "--pack", root, "--stop-after-spec",
        "--planner", "scripted", "--script", SCRIPT,
    )  # fmt: skip
    assert Pack.open(root).options.aspect_ratio == pytest.approx(21 / 9)


def test_a_resume_with_nothing_left_to_ask_asks_nobody(tmp_path: Path, capsys) -> None:
    from figo.cli.groups.figure import _agent
    from figo.cli.main import build_parser
    from figo.figure.intent import DefaultAsker
    from figo.planner.pi import BridgeAsker

    root = tmp_path / "pack"
    status, _ = _cli(
        capsys, "new", TOY_PAPER, "--pack", root, "--no-ask",
        "--planner", "scripted", "--script", SCRIPT,
    )  # fmt: skip
    assert status == 0
    pack = Pack.open(root)
    # The spec and the blueprint are settled: a resume under pi asks nothing.
    args = build_parser().parse_args(["resume", str(root)])
    assert args.planner == "pi" and not args.no_ask
    assert isinstance(_agent(args, pack).asker, DefaultAsker)
    # An edited spec voids the blueprint, which the user must choose again in pi.
    pack.spec_path.write_text(
        pack.spec_path.read_text(encoding="utf-8") + "\n", encoding="utf-8"
    )
    assert isinstance(_agent(args, pack).asker, BridgeAsker)
    # A scripted replay has nobody to ask.
    replay = build_parser().parse_args(["resume", str(root), "--planner", "scripted"])
    assert _agent(replay, pack).asker is None
