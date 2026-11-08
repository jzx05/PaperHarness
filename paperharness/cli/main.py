"""``paperharness`` command line.

Subcommands:

* ``tasks``  list task plugins.
* ``init``   create a workspace (optionally attaching a paper).
* ``run``    run an agent session (generate, edit, or interactive editing).
* ``check``  render and check the current source, recording manual edits.
* ``mcp``    serve a workspace's tools over stdio for any MCP client.

Task plugins add their own options; the task comes from ``--task`` or, for an
existing workspace, from its metadata.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from paperharness.canvas.checks import CheckReport
from paperharness.canvas.render import RENDERERS, make_renderer
from paperharness.canvas.workspace import Workspace
from paperharness.memory import MemoryManager
from paperharness.planner.base import build_planner
from paperharness.planner.registry import available_planners, parse_planner_options
from paperharness.session.runner import prepare_workspace, run_session, stored_options
from paperharness.tasks.registry import enumerate_tasks, get_task_spec, get_toolkit
from paperharness.tasks.spec import RunConfig, TaskSpec
from paperharness.tools.profile import PROFILES, get_profile
from paperharness.utils.config import default_run_tag, get_runs_dir
from paperharness.utils.logging import get_logger, setup_logging

logger = get_logger("cli")


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point of the ``paperharness`` command."""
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
        parser.exit(2, f"paperharness: error: {exc}\n")
    return 0


def _early_task(arguments: list[str]) -> TaskSpec | None:
    """Resolve the task before full parsing so its options can be registered."""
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
    return get_task_spec(name) if name else None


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
    run.add_argument("--profile", choices=list(PROFILES), default="inspect")
    run.add_argument("--renderer", choices=["auto", *RENDERERS], default="auto")
    run.add_argument("--instruction", help="edit instruction; implies edit mode")
    run.add_argument(
        "--edit-target",
        action="append",
        default=[],
        help="object ID the edit should touch (repeatable)",
    )
    run.add_argument(
        "--interactive",
        action="store_true",
        help="read further instructions from stdin after each round",
    )
    run.add_argument("--max-turns", type=int, default=80)
    run.add_argument("--timeout-s", type=int, default=1800)
    run.add_argument("--budget-usd", type=float, help="Claude Agent SDK spending cap")
    run.add_argument(
        "--allow-bash", action="store_true", help="give Claude Code the Bash tool"
    )
    run.add_argument(
        "--run-dir", type=Path, help="defaults to runs/<task>-<mode>-<timestamp>"
    )
    run.add_argument("--memory-dir", type=Path)
    run.add_argument(
        "--memory-access", choices=["none", "read_only", "inbox_write"], default="none"
    )
    run.set_defaults(handler=_cmd_run)

    check = commands.add_parser("check", help="render and check the current source")
    _workspace_args(check, spec, create=False)
    check.add_argument("--renderer", choices=["auto", *RENDERERS], default="auto")
    check.set_defaults(handler=_cmd_check)

    mcp = commands.add_parser("mcp", help="serve workspace tools over stdio (MCP)")
    _workspace_args(mcp, spec, create=False)
    mcp.add_argument("--profile", choices=list(PROFILES), default="inspect")
    mcp.add_argument("--renderer", choices=["auto", *RENDERERS], default="auto")
    mcp.set_defaults(handler=_cmd_mcp)
    return parser


def _workspace_args(
    parser: argparse.ArgumentParser, spec: TaskSpec | None, *, create: bool = True
) -> None:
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
    mode = "edit" if args.instruction else "generate"
    if mode == "generate" and paper is None and not options.get("brief"):
        raise ValueError("generation needs --paper or a task brief")
    run_tag = default_run_tag(spec.name, mode)
    run_dir = (args.run_dir or get_runs_dir() / run_tag).resolve()
    setup_logging(args.log_level, run_dir / "run.log")
    memory = MemoryManager(
        args.memory_dir.resolve() if args.memory_dir else None,
        access=args.memory_access if args.memory_dir else "none",
        run_tag=run_tag,
    )
    config = RunConfig(
        task=spec.name,
        mode=mode,
        run_tag=run_tag,
        run_dir=run_dir,
        profile=get_profile(args.profile),
        options=options,
        instruction=args.instruction,
        edit_targets=tuple(args.edit_target),
        paper=paper,
        memory=memory,
    )
    extra_dirs = [p for p in (spec.guides_dir, *memory.read_roots()) if p is not None]
    planner = build_planner(
        args.planner,
        cwd=workspace.root,
        run_dir=run_dir,
        extra_dirs=tuple(extra_dirs),
        model=args.model,
        timeout_s=args.timeout_s,
        max_budget_usd=args.budget_usd,
        effort=args.effort,
        allow_bash=args.allow_bash,
        direct_writes=config.profile.direct_writes,
        script=args.script,
        run_tag=run_tag,
        options=parse_planner_options(args.planner_option),
    )
    with make_renderer(args.renderer) as renderer:
        record = run_session(
            spec=spec,
            workspace=workspace,
            config=config,
            planner=planner,
            renderer=renderer,
            max_turns=args.max_turns,
            model=args.model,
            next_instruction=_stdin_instructions if args.interactive else None,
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
    return 0 if verdict.get("passed") else 1


def _stdin_instructions() -> str | None:
    try:
        line = input("\nNext instruction (empty line or 'exit' to stop)> ").strip()
    except EOFError:
        return None
    return None if line.lower() in ("", "exit", "quit") else line


def _toolkit_for(
    args: argparse.Namespace, spec: TaskSpec, profile: str, renderer: Any
) -> Any:
    workspace = Workspace.open(args.workspace)
    options = spec.parse_options(args, stored_options(args.workspace))
    _, paper = prepare_workspace(spec, args.workspace, options=options, paper_file=None)
    config = RunConfig(
        task=spec.name,
        mode="edit",
        run_tag=default_run_tag(spec.name, args.command),
        run_dir=get_runs_dir() / "adhoc",
        profile=get_profile(profile),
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
        # Opening the toolkit records the current source if it changed (manual edits).
        toolkit = _toolkit_for(args, spec, "inspect", renderer)
        try:
            revision = toolkit.history.get(-1)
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
        "error": error,
        "report": report.to_dict(limit=40) if report else None,
        "files": [str(directory / name) for name in revision.files],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if report is not None and report.passed and not error else 1


def _cmd_mcp(args: argparse.Namespace, spec: TaskSpec | None) -> int:
    from paperharness.planner.mcp_server import serve_stdio

    spec = _require_spec(spec)
    with make_renderer(args.renderer) as renderer:
        toolkit = _toolkit_for(args, spec, args.profile, renderer)
        try:
            asyncio.run(serve_stdio(toolkit))
        finally:
            toolkit.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
