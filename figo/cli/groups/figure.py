"""``figo new`` and ``figo resume``: run a pack to delivery.

pi runs these as ``/figo-paper`` (figo then speaks the bridge protocol, see
:mod:`figo.planner.pi`); a terminal runs them only as an offline replay
(``--planner scripted``). Exit codes report the environment's judgement,
never the agent's claim: 0 when the figure passed the gate (or the run stopped
after the spec as asked), 1 otherwise.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from figo.canvas.render import Renderer, open_renderer
from figo.cli import args as types
from figo.cli.catalog import Action
from figo.cli.output import fields, show
from figo.figure import pipeline
from figo.figure.intent import Asker, DefaultAsker
from figo.figure.pipeline import AgentOptions
from figo.figure.style import MAX_REFERENCES, builtin_styles
from figo.fonts import DEFAULT_FONT, FONT_SETS
from figo.imagegen import ImageSettings
from figo.pack import Pack
from figo.planner.registry import PLANNERS
from figo.utils.config import load_config
from figo.utils.logging import setup_logging

HELP: dict[str, str] = {}
ACTIONS: tuple[Action, ...] = ()


def register(commands: Any) -> None:
    new = commands.add_parser(
        "new", help="draw a method figure for a paper (PDF, arXiv, LaTeX) or an idea"
    )
    new.add_argument(
        "input",
        # A string, not a Path: an arXiv ID is not a file, and ``classify_input``
        # decides which it is (a path that exists always wins).
        help="a paper PDF, an arXiv ID or URL (2605.11987), a LaTeX project "
        "(a folder, .zip, .tar.gz, or .tex), or an idea as .md or .txt",
    )
    group = new.add_argument_group("figure")
    sketch = group.add_mutually_exclusive_group()
    sketch.add_argument(
        "--sketch", type=Path, help="your preliminary drawing (PNG or JPEG)"
    )
    sketch.add_argument(
        "--sketch-figure",
        metavar="NAME",
        help="use this figure of the paper as the sketch, e.g. 'Fig. 2'",
    )
    group.add_argument(
        "--spec", type=Path, help="a figure_spec.json you wrote; skips the spec session"
    )
    group.add_argument(
        "--width-cm",
        type=types.positive,
        default=17.5,
        help="printed width (default 17.5)",
    )
    group.add_argument(
        "--aspect",
        type=types.aspect,
        help="width/height, e.g. 16:9; one of [image] aspects in config.toml "
        "(default: [image] aspect, else you are asked)",
    )
    group.add_argument("--style", default="", help="one line about the wanted style")
    group.add_argument(
        "--ref",
        action="append",
        default=[],
        metavar="FILE",
        help="a style reference image (PNG, JPEG, or paper.pdf#PAGE); repeat for "
        f"more, at most {MAX_REFERENCES} are used",
    )
    group.add_argument(
        "--style-preset",
        choices=list(builtin_styles()),
        help="a built-in style, used without references and favorites",
    )
    group.add_argument(
        "--copy-to",
        type=types.copy_target,
        help="copy the figure here once it passes or you accept it (.pdf, .png, or .svg)",
    )
    group.add_argument(
        "--font",
        choices=list(FONT_SETS),
        help=f"font set for formulas (default: {DEFAULT_FONT})",
    )
    run = new.add_argument_group("run")
    run.add_argument(
        "--mask",
        type=types.mask,
        metavar="PAGE:L,T,R,B",
        help="evaluation: hide this region of the paper (fractions of the page)",
    )
    run.add_argument(
        "--pack",
        type=Path,
        help="pack directory (default: a new one under <home>/packs)",
    )
    _run_options(run)
    new.set_defaults(handler=_new)

    resume = commands.add_parser("resume", help="continue a pack that stopped")
    resume.add_argument("pack", type=Path)
    _run_options(resume)
    resume.set_defaults(handler=_resume)


def _run_options(parser: Any) -> None:
    """Options of commands that run agent sessions."""
    parser.add_argument(
        "--stop-after-spec",
        action="store_true",
        help="stop once the spec is frozen, to review it",
    )
    parser.add_argument(
        "--stop-after-style",
        action="store_true",
        help="stop once every layout direction has its set of exemplars and style",
    )
    parser.add_argument(
        "--planner",
        choices=list(PLANNERS),
        default="pi",
        help="pi (started by the pi extension's /figo-paper) or scripted (offline replay)",
    )
    parser.add_argument(
        "--script", type=Path, help="tool-call script for --planner scripted"
    )
    parser.add_argument(
        "--allow-bash",
        action="store_true",
        help="give the agent a shell; the harness cannot guard it",
    )
    parser.add_argument(
        "--memory",
        type=Path,
        help="read memories from this frozen folder, and learn nothing (an "
        "evaluation); by default runs read <home>/memory and a passed run learns into it",
    )
    parser.add_argument(
        "--no-ask",
        action="store_true",
        help="answer the clarifying questions with their defaults instead of asking",
    )


def under_pi(args: argparse.Namespace) -> bool:
    """Whether the pi extension started this run (``--planner pi``)."""
    return getattr(args, "planner", None) == "pi"


def _agent(args: argparse.Namespace, pack: Pack | None = None) -> AgentOptions:
    """The agent options; ``pack`` is the pack a resumed run continues."""
    # A resumed run with no question left asks nothing.
    no_ask = args.no_ask or (pack is not None and pack.settled)
    return AgentOptions(
        planner=args.planner,
        allow_bash=args.allow_bash,
        script=args.script.resolve() if args.script else None,
        asker=_asker(args, no_ask),
        memory=args.memory.resolve() if args.memory else None,
    )


def _asker(args: argparse.Namespace, no_ask: bool) -> Asker | None:
    """Who answers the spec session's questions and picks the blueprint.

    Under pi, the user, in pi's dialogs. A scripted replay has nobody to ask:
    its script holds whatever the spec needs, and the best-screened candidate
    becomes the blueprint.
    """
    if not under_pi(args):
        return None
    from figo.planner.pi import BridgeAsker

    return DefaultAsker() if no_ask else BridgeAsker()


def _new(args: argparse.Namespace) -> int:
    config = load_config()  # a broken config.toml fails now, not after a paid session
    images = ImageSettings.from_config(config)
    options = pipeline.figure_options(
        config,
        aspect=args.aspect,
        font=args.font,
        style_preset=args.style_preset,
        width_cm=args.width_cm,
        style=args.style,
        copy_to=str(args.copy_to) if args.copy_to else None,
    )
    agent = _agent(args)
    with open_renderer() as renderer:
        pack = pipeline.create_pack(
            args.input,
            options=options,
            sketch=args.sketch,
            sketch_figure=args.sketch_figure,
            spec=args.spec,
            mask=args.mask,
            root=args.pack,
            references=args.ref,
        )
        return _run(args, pack, agent, renderer, images)


def _resume(args: argparse.Namespace) -> int:
    images = ImageSettings.from_config(load_config())
    pack = Pack.open(args.pack)
    agent = _agent(args, pack)
    with open_renderer() as renderer:
        return _run(args, pack, agent, renderer, images)


def _run(
    args: argparse.Namespace,
    pack: Pack,
    agent: AgentOptions,
    renderer: Renderer,
    images: ImageSettings,
) -> int:
    # From here on the pack keeps its own log, appended across commands.
    setup_logging(args.log_level, pack.state_dir / "figo.log")
    # Under pi, the run's events and outcome go to the extension.
    bridge = None
    if under_pi(args):
        from figo.planner.pi import connect

        bridge = connect()
        # The extension shows where the pack stands and names the pi session it
        # runs in; a later `/figo-paper <pack>` goes back to that session.
        reply = bridge.request(
            "pack", {"pack": str(pack.root), "progress": pipeline.progress(pack)}
        )
        if session := (reply or {}).get("session_file"):
            pack.update(pi_session=session)
    try:
        status = pipeline.run(
            pack,
            agent,
            renderer=renderer,
            stop_after_spec=args.stop_after_spec,
            stop_after_style=args.stop_after_style,
            images=images,
            events=bridge.event if bridge else None,
        )
    except KeyboardInterrupt:
        # The pack keeps what it reached (answers, spec, revisions), so the
        # next step is a command to paste, not a traceback.
        summary = {"pack": str(pack.root), "status": pack.status, "interrupted": True,
                   "next": f'`/figo-paper "{pack.root}"` continues from here'}  # fmt: skip
        show(fields(summary), summary)
        return 130
    summary = _summary(pack, status)
    if bridge is not None:
        bridge.notify("summary", summary)
    show(fields(summary), summary)
    return 0 if status in ("passed", "spec_ready") else 1


def _summary(pack: Pack, status: str) -> dict[str, Any]:
    """Where a run ended and what to do next."""
    summary: dict[str, Any] = {"pack": str(pack.root), "status": status}
    if status == "new":
        summary["error"] = (
            f"the spec session ended without a frozen spec; see {pack.runs_dir}. "
            f'`/figo-paper "{pack.root}"` tries again.'
        )
    elif status == "spec_ready":
        summary["next"] = (
            f"review {pack.spec_path.name} (edit it if needed), then run "
            f'`/figo-paper "{pack.root}"`'
        )
    else:
        result = pack.result
        verdict = result["verdict"]
        summary.update(
            report=str(pack.report_path),
            figure=str(pack.source_path),
            exports=[str(pack.root / name) for name in result["exports"]],
            gate={"passed": verdict["passed"], "counts": verdict.get("counts")},
            agent_finish=(result["agent_finish"] or {}).get("status"),
            blueprint=pack.chosen,
            copied_to=result["copied_to"],
        )
        if status == "needs_decision":
            summary["next"] = (
                f'read the report, then `/figo-pack decide "{pack.root}" accept` (or reject)'
            )
    return summary
