"""``paperharness`` command line.

Subcommands:

* ``tasks``  list task plugins.
* ``init``   create a workspace (optionally attaching a paper).
* ``run``    run an agent session that generates the figure or poster.
* ``check``  render and check the current source, recording it if it changed.
* ``export`` print a revision to a one-page PDF of the canvas size.
* ``mcp``    serve a workspace's tools over stdio for any MCP client.

Task plugins add their own options; the task comes from ``--task`` or, for an
existing workspace, from its metadata.

Commands that render own their renderer: each opens one with
``make_renderer`` for the length of the command and passes it to the toolkit,
which only borrows it. Exit codes report the environment's judgement, never
the agent's claim: ``run`` returns 0 only when the final verdict passes,
``check`` only when the checked revision has no error findings and no parse or
render error, and ``export`` only when the PDF is one page of the canvas size.
Usage errors exit with 2.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from paperharness.canvas.checks import CheckReport
from paperharness.canvas.render import RENDERERS, make_renderer
from paperharness.canvas.workspace import Workspace
from paperharness.planner.base import build_planner
from paperharness.planner.registry import available_planners, parse_planner_options
from paperharness.session.runner import prepare_workspace, run_session, stored_options
from paperharness.tasks.registry import enumerate_tasks, get_task_spec, get_toolkit
from paperharness.tasks.spec import RunConfig, TaskSpec
from paperharness.utils.config import default_run_tag, get_runs_dir
from paperharness.utils.logging import get_logger, setup_logging

logger = get_logger("cli")


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point of the ``paperharness`` command."""
    _utf8_console()
    arguments = list(sys.argv[1:] if argv is None else argv)
    spec = _early_task(arguments)
    parser = _build_parser(spec)
    args = parser.parse_args(arguments)
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    setup_logging(args.log_level)
    try:
        return int(args.handler(args, spec) or 0)
    except (ValueError, FileNotFoundError, FileExistsError) as exc:
        # Expected user errors (bad option values, a missing task, workspace, or
        # file) print one line and exit 2 like argparse errors; anything else
        # keeps its traceback.
        parser.exit(2, f"paperharness: error: {exc}\n")
    return 0


def _utf8_console() -> None:
    """Write UTF-8 to stdout and stderr.

    On Windows, redirected streams default to the ANSI code page (GBK on
    Chinese systems), which garbles paths like ``科研项目`` in pipes and fails
    on characters outside the code page.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def _early_task(arguments: list[str]) -> TaskSpec | None:
    """Resolve the task before full parsing so its options can be registered.

    Task options live on the subcommand parsers, so the task must be known
    first: from ``--task``, else from the metadata of an existing workspace.
    ``None`` leaves the error to the full parser, whose ``--task`` choices
    report an unknown name, or to the commands that need a task.
    """
    early = argparse.ArgumentParser(add_help=False)
    early.add_argument("--task")
    early.add_argument("--workspace", type=Path)
    known, _ = early.parse_known_args(arguments)
    name = known.task
    if (
        name is None
        and known.workspace is not None
        and Workspace.is_workspace(known.workspace)
    ):
        name = Workspace.open(known.workspace).task
    return get_task_spec(name) if name in enumerate_tasks() else None


def _build_parser(spec: TaskSpec | None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="paperharness", description=__doc__.splitlines()[0]
    )
    parser.add_argument("--log-level", default="INFO")
    commands = parser.add_subparsers(dest="command")

    tasks = commands.add_parser("tasks", help="list task plugins")
    tasks.set_defaults(handler=_cmd_tasks)

    init = commands.add_parser("init", help="create a workspace")
    _workspace_args(init, spec)
    init.set_defaults(handler=_cmd_init)

    run = commands.add_parser("run", help="run an agent session on a workspace")
    _workspace_args(run, spec)
    run.add_argument("--planner", choices=list(available_planners()), required=True)
    run.add_argument(
        "--planner-option",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="backend-specific setting (repeatable), e.g. dsh_home=/path",
    )
    run.add_argument(
        "--max-tool-calls",
        type=int,
        help="tool-call budget enforced by the harness for every agent",
    )
    run.add_argument(
        "--script", type=Path, help="tool-call script for --planner scripted"
    )
    run.add_argument("--model", help="model name passed to the agent SDK")
    run.add_argument("--effort", help="reasoning effort passed to the agent SDK")
    run.add_argument("--renderer", choices=["auto", *RENDERERS], default="auto")
    run.add_argument("--max-turns", type=int, default=80)
    run.add_argument("--timeout-s", type=int, default=1800)
    run.add_argument("--budget-usd", type=float, help="Claude Agent SDK spending cap")
    run.add_argument(
        "--allow-bash", action="store_true", help="give Claude Code the Bash tool"
    )
    run.add_argument("--run-dir", type=Path, help="defaults to runs/<task>-<timestamp>")
    run.set_defaults(handler=_cmd_run)

    check = commands.add_parser("check", help="render and check the current source")
    _workspace_args(check, spec, create=False)
    check.add_argument("--renderer", choices=["auto", *RENDERERS], default="auto")
    check.set_defaults(handler=_cmd_check)

    export = commands.add_parser(
        "export", help="print a revision to a PDF of the canvas size"
    )
    _workspace_args(export, spec, create=False)
    export.add_argument(
        "--revision", type=int, default=-1, help="revision index (default: latest)"
    )
    export.add_argument("--out", type=Path, help="also copy the PDF to this path")
    export.add_argument("--renderer", choices=["auto", *RENDERERS], default="auto")
    export.set_defaults(handler=_cmd_export)

    mcp = commands.add_parser("mcp", help="serve workspace tools over stdio (MCP)")
    _workspace_args(mcp, spec, create=False)
    mcp.add_argument("--renderer", choices=["auto", *RENDERERS], default="auto")
    mcp.set_defaults(handler=_cmd_mcp)
    return parser


def _workspace_args(
    parser: argparse.ArgumentParser, spec: TaskSpec | None, *, create: bool = True
) -> None:
    """Add ``--task``, ``--workspace``, and the task's own options.

    ``create`` marks commands that may create the workspace or attach a paper;
    only they accept ``--paper``.
    """
    tasks = enumerate_tasks()
    parser.add_argument(
        "--task",
        choices=tasks,
        help="task plugin (read from the workspace when omitted)",
    )
    parser.add_argument("--workspace", type=Path, required=True)
    if create:
        parser.add_argument(
            "--paper", type=Path, help="paper file (.md, .tex, .txt, .pdf)"
        )
    if spec is not None:
        spec.add_cli_args(parser)


def _require_spec(spec: TaskSpec | None) -> TaskSpec:
    if spec is None:
        raise ValueError(
            "pass --task (or --workspace pointing at an existing workspace)"
        )
    return spec


def _cmd_tasks(args: argparse.Namespace, spec: TaskSpec | None) -> int:
    for name in enumerate_tasks():
        task = get_task_spec(name)
        print(f"{name:10s} {task.source_name:14s} {task.description}")
    return 0


def _cmd_init(args: argparse.Namespace, spec: TaskSpec | None) -> int:
    spec = _require_spec(spec)
    options = spec.parse_options(args, stored_options(args.workspace))
    workspace, paper = prepare_workspace(
        spec, args.workspace, options=options, paper_file=args.paper
    )
    print(f"workspace: {workspace.root}\nsource:    {workspace.source_path}")
    if paper is not None:
        print(f"paper:     {paper.title} ({len(paper.sections)} sections)")
    return 0


def _cmd_run(args: argparse.Namespace, spec: TaskSpec | None) -> int:
    spec = _require_spec(spec)
    options = spec.parse_options(args, stored_options(args.workspace))
    workspace, paper = prepare_workspace(
        spec, args.workspace, options=options, paper_file=args.paper
    )
    # Without a paper, the brief is the only description of what to draw.
    if paper is None and not options.get("brief"):
        raise ValueError("generation needs --paper or a task brief")
    run_tag = default_run_tag(spec.name)
    run_dir = (args.run_dir or get_runs_dir() / run_tag).resolve()
    # Reconfigure logging now that the run directory is known, adding run.log.
    setup_logging(args.log_level, run_dir / "run.log")
    config = RunConfig(
        task=spec.name,
        run_tag=run_tag,
        run_dir=run_dir,
        options=options,
        paper=paper,
    )
    # The guides live outside the workspace; planners that support extra
    # directories (Claude Code's ``add_dirs``) open them to the agent's own file
    # tools.
    extra_dirs = (spec.guides_dir,) if spec.guides_dir is not None else ()
    planner = build_planner(
        args.planner,
        cwd=workspace.root,
        run_dir=run_dir,
        extra_dirs=extra_dirs,
        model=args.model,
        timeout_s=args.timeout_s,
        max_budget_usd=args.budget_usd,
        effort=args.effort,
        allow_bash=args.allow_bash,
        script=args.script,
        run_tag=run_tag,
        options=parse_planner_options(args.planner_option),
    )
    # run_session builds the toolkit on this renderer and closes the toolkit
    # when the session ends; the renderer itself is closed here.
    with make_renderer(args.renderer) as renderer:
        record = run_session(
            spec=spec,
            workspace=workspace,
            config=config,
            planner=planner,
            renderer=renderer,
            max_turns=args.max_turns,
            model=args.model,
            tool_budget=args.max_tool_calls,
        )
    verdict = record.verdict or {}
    print(json.dumps({
        "run_dir": str(run_dir),
        "agent_finish": (record.agent_finish or {}).get("status"),
        "verdict_passed": verdict.get("passed"),
        "verdict_counts": verdict.get("counts"),
        "final_revision": record.revisions.get("final"),
        "agent_error": record.agent_error,
    }, indent=2, ensure_ascii=False))  # fmt: skip
    # Success is the environment's verdict on the final source, not the
    # agent's finish status.
    return 0 if verdict.get("passed") else 1


def _toolkit_for(args: argparse.Namespace, spec: TaskSpec, renderer: Any) -> Any:
    """Toolkit for ``check``, ``export``, and ``mcp``, outside any agent session.

    Options come from the workspace (flags may override them) and the paper
    from its normalized copy; no trace is written. Constructing the toolkit
    records the current source as a ``baseline`` revision when it differs from
    the latest revision or there is none yet.
    """
    workspace = Workspace.open(args.workspace)
    options = spec.parse_options(args, stored_options(args.workspace))
    _, paper = prepare_workspace(spec, args.workspace, options=options, paper_file=None)
    config = RunConfig(
        task=spec.name,
        run_tag=default_run_tag(spec.name),
        run_dir=get_runs_dir() / "adhoc",
        options=options,
        paper=paper,
    )
    return get_toolkit(
        spec.name,
        workspace=workspace,
        config=config,
        renderer=renderer,
        trace_path=None,
    )


def _cmd_check(args: argparse.Namespace, spec: TaskSpec | None) -> int:
    spec = _require_spec(spec)
    with make_renderer(args.renderer) as renderer:
        # Opening the toolkit records the current source as a baseline if it changed.
        toolkit = _toolkit_for(args, spec, renderer)
        try:
            revision = toolkit.history.get(-1)
            # Reuse the latest revision unless it lacks a report, or lacks a
            # render this renderer could produce (verdict-only captures skip
            # rasterizing).
            needs_render = (
                "render.png" not in revision.files and renderer.name != "null"
            )
            if "report.json" not in revision.files or needs_render:
                revision, _, _ = toolkit.capture("manual_check", rasterize=True)
        finally:
            toolkit.close()
    history = toolkit.history
    report = None
    if "report.json" in revision.files:
        report = CheckReport.from_dict(history.read_json(revision.index, "report.json"))
    error = revision.summary.get("error")
    directory = history.directory(revision.index)
    summary: dict[str, Any] = {
        "revision": revision.index,
        "action": revision.action,
        "renderer": revision.summary.get("renderer"),
        "browser": revision.summary.get("browser"),
        "error": error,
        "report": report.to_dict(limit=40) if report else None,
        "files": [str(directory / name) for name in revision.files],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if report is not None and report.passed and not error else 1


def _cmd_export(args: argparse.Namespace, spec: TaskSpec | None) -> int:
    spec = _require_spec(spec)
    with make_renderer(args.renderer) as renderer:
        # Opening the toolkit records the current source as a baseline if it changed.
        toolkit = _toolkit_for(args, spec, renderer)
        try:
            revision, output = toolkit.print_pdf(args.revision)
        finally:
            toolkit.close()
    summary: dict[str, Any] = {"revision": revision.index, "error": output.error}
    if output.pdf is not None:
        pdf = toolkit.history.path(revision.index, "print.pdf")
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pdf, args.out)
        summary.update({
            "pdf": str(pdf),
            "copied_to": str(args.out) if args.out else None,
            "pages": len(output.pages),
            "page_size_pt": list(output.pages[0]) if output.pages else None,
            "canvas_px": list(output.canvas) if output.canvas else None,
            "fits_canvas": output.fits_canvas(),
        })  # fmt: skip
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if output.pdf is not None and output.fits_canvas() else 1


def _cmd_mcp(args: argparse.Namespace, spec: TaskSpec | None) -> int:
    from paperharness.planner.mcp_server import serve_stdio

    spec = _require_spec(spec)
    with make_renderer(args.renderer) as renderer:
        toolkit = _toolkit_for(args, spec, renderer)
        try:
            # Stdout carries the MCP protocol, so this command prints nothing;
            # logs go to stderr.
            asyncio.run(serve_stdio(toolkit))
        finally:
            toolkit.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
