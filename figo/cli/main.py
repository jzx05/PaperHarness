"""``figo`` command line.

Subcommands:

* ``new``       create a pack from a paper (PDF, arXiv ID, LaTeX) or an idea and run it to delivery.
* ``resume``    continue a pack that stopped: after the spec, or interrupted.
* ``decide``    accept or reject a delivered figure.
* ``check``     judge the pack's current ``figure.svg`` with the full gate.
* ``library``   fill and list the exemplar library.
* ``eval``      judge figures against a PaperBanana-Bench original (``evaluations/``).

Commands that render own their renderer: each opens one with
``open_renderer`` before any work starts, so a missing browser fails before a
paid agent session, and lends it to the toolkits. Exit codes report the
environment's judgement, never the agent's claim: ``new`` and ``resume``
return 0 when the figure passed the gate (or the run stopped after the spec as
asked) and 1 otherwise; ``check`` returns 0 only when the gate passes. Usage
errors exit with 2.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from figo.canvas.render import Renderer, open_renderer
from figo.figure import pipeline
from figo.figure.intent import Asker, DefaultAsker
from figo.figure.pipeline import AgentOptions
from figo.figure.spec import load_spec
from figo.figure.style import (
    MAX_REFERENCES,
    add_favorite,
    builtin_styles,
)
from figo.fonts import DEFAULT_FONT, FONT_SETS
from figo.imagegen import ImageSettings, parse_ratio
from figo.pack import DELIVERABLES, Pack
from figo.planner.registry import PLANNERS
from figo.sources.paper import Mask
from figo.utils.config import load_config
from figo.utils.logging import get_logger, setup_logging

logger = get_logger("cli")


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point of the ``figo`` command."""
    _utf8_console()
    parser = _build_parser()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    setup_logging(args.log_level)
    if _under_pi(args) and sys.stdin.isatty():
        # The extension starts figo with pipes; a terminal on stdin means a
        # person typed the command, and the bridge would wait on them forever.
        parser.error(
            f"{args.command} runs inside pi: type `/paper ...` there, or replay "
            "offline with --planner scripted --script FILE"
        )
    if _under_pi(args):
        # Claim stdout for the protocol before anything else writes there.
        from figo.planner.pi import connect

        connect()
    try:
        return int(args.handler(args) or 0)
    except (ValueError, OSError, RuntimeError) as exc:
        # Expected failures (bad inputs, a missing file or browser, an invalid
        # spec) print one line and exit 2 like argparse errors; the traceback
        # goes to the debug log.
        logger.debug("command failed", exc_info=True)
        parser.exit(2, f"figo: error: {exc}\n")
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


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="figo", description=__doc__.splitlines()[0])
    parser.add_argument("--log-level", default="INFO")
    commands = parser.add_subparsers(dest="command")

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
        "--width-cm", type=_positive, default=17.5, help="printed width (default 17.5)"
    )
    group.add_argument(
        "--aspect",
        type=_aspect,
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
        type=_copy_target,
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
        type=_mask,
        metavar="PAGE:L,T,R,B",
        help="evaluation: hide this region of the paper (fractions of the page)",
    )
    run.add_argument(
        "--pack",
        type=Path,
        help="pack directory (default: a new one under <home>/packs)",
    )
    _run_args(run)
    new.set_defaults(handler=_cmd_new)

    resume = commands.add_parser("resume", help="continue a pack that stopped")
    resume.add_argument("pack", type=Path)
    _run_args(resume)
    resume.set_defaults(handler=_cmd_resume)

    decide = commands.add_parser("decide", help="accept or reject a delivered figure")
    decide.add_argument("pack", type=Path)
    decide.add_argument("choice", choices=("accept", "reject"))
    decide.add_argument("--note", default="", help="why, for the report")
    decide.add_argument(
        "--copy-to",
        type=_copy_target,
        help="where to copy an accepted figure (default: the pack's --copy-to)",
    )
    decide.set_defaults(handler=_cmd_decide)

    favorite = commands.add_parser(
        "favorite", help="keep a pack's image in your favorites (style references)"
    )
    favorite.add_argument("pack", type=Path)
    favorite.add_argument(
        "candidate",
        nargs="?",
        help="a blueprint candidate such as c1 (default: the blueprint, else the figure)",
    )
    favorite.set_defaults(handler=_cmd_favorite)

    check = commands.add_parser(
        "check", help="judge the pack's current figure.svg with the gate"
    )
    check.add_argument("pack", type=Path)
    check.set_defaults(handler=_cmd_check)

    library = commands.add_parser(
        "library", help="the exemplar library: other papers' method figures"
    )
    actions = library.add_subparsers(dest="action", required=True)
    imported = actions.add_parser(
        "import",
        help="add a source: paperbanana-ref (PaperBanana-Bench's reference split), "
        "or figurebench-dev (FigureBench's development split, images downloaded first)",
    )
    imported.add_argument("source", choices=["paperbanana-ref", "figurebench-dev"])
    imported.add_argument(
        "--images",
        type=Path,
        help="figurebench-dev: the folder of its downloaded images",
    )
    imported.add_argument(
        "--since",
        default="",
        type=_arxiv_month,
        metavar="YYMM",
        help="figurebench-dev: keep papers from this arXiv month on, e.g. 2401",
    )
    labeled = actions.add_parser(
        "label", help="read each figure's topics and structure with the judge's model"
    )
    labeled.add_argument(
        "--relabel", action="store_true", help="label every figure again"
    )
    labeled.add_argument(
        "--model", help="a judge in [[eval.judges]] (default: the first)"
    )
    actions.add_parser(
        "list", help="count the figures by source, topic, structure, and review"
    )
    analyzed = actions.add_parser(
        "analyze",
        help="read how each kept figure is drawn, once, with the judge's model",
    )
    analyzed.add_argument("--id", action="append", help="only this figure (repeatable)")
    analyzed.add_argument("--redo", action="store_true", help="read figures again")
    analyzed.add_argument(
        "--model", help="a judge in [[eval.judges]] (default: the first)"
    )
    pruned = actions.add_parser(
        "prune",
        help="delete a source's figures that were not kept (dropped or unreviewed)",
    )
    pruned.add_argument("source", help="e.g. paperbanana-ref")
    library.set_defaults(handler=_cmd_library)

    memory = commands.add_parser(
        "memory",
        help="verified repair recipes: extract them from packs, verify, publish",
    )
    memory.add_argument(
        "--dir", type=Path, help="the memory folder (default: <home>/memory)"
    )
    steps = memory.add_subparsers(dest="action", required=True)
    steps.add_parser("list", help="every memory with its status and evidence")
    extracted = steps.add_parser(
        "extract", help="store the repairs in packs' revisions as evidence"
    )
    extracted.add_argument("packs", nargs="+", type=Path)
    verified = steps.add_parser(
        "verify", help="replay the evidence with today's checks (browser)"
    )
    verified.add_argument("ids", nargs="*", help="memories to verify (default: all)")
    published = steps.add_parser(
        "publish", help="let agents read a verified memory whose recipe is written"
    )
    published.add_argument("id")
    memory.set_defaults(handler=_cmd_memory)

    evaluate = commands.add_parser(
        "eval",
        help="judge figures against a PaperBanana-Bench original with the configured judge",
    )
    evaluate.add_argument("item", help="a test-split id, e.g. test_250")
    evaluate.add_argument(
        "images", nargs="+", metavar="NAME=PATH", help="images to judge, each named"
    )
    evaluate.add_argument("--repeats", type=int, default=3, help="default 3")
    evaluate.add_argument(
        "--judge", help="model of an [[eval.judges]] table (default: the first)"
    )
    evaluate.add_argument(
        "--study", help="directory under evaluations/ (default: today's date)"
    )
    evaluate.set_defaults(handler=_cmd_eval)

    icons = commands.add_parser(
        "icons", help="the local icon library: build it from pinned sets, search it"
    )
    icon_steps = icons.add_subparsers(dest="action", required=True)
    icon_steps.add_parser(
        "build",
        help="download the pinned sets, clean each icon, keep those that render alike",
    )
    icon_steps.add_parser(
        "curate",
        help="copy the icons icons/concepts.json lists from the catalog into icons/",
    )
    searched = icon_steps.add_parser(
        "search", help="curated icons matching some words, as a run finds them"
    )
    searched.add_argument("query", nargs="+")
    searched.add_argument(
        "--catalog", action="store_true", help="search the whole built catalog"
    )
    searched.add_argument(
        "--sheet", type=Path, help="also write the numbered sheet the agent sees"
    )
    icons.set_defaults(handler=_cmd_icons)

    batch = commands.add_parser(
        "batch",
        help="run PaperBanana-Bench items unattended in pi, and report a study",
    )
    steps = batch.add_subparsers(dest="action", required=True)
    ran = steps.add_parser(
        "run", help="one fresh pi per item: /paper <idea> --no-ask --aspect <ratio>"
    )
    ran.add_argument("study", help="folder under evaluations/, e.g. 20261121-baseline")
    ran.add_argument("items", nargs="+", help="test-split ids, e.g. test_12")
    ran.add_argument(
        "--model", required=True, help="pi's model, provider/id (as in /model)"
    )
    ran.add_argument("--thinking", default="medium", help="pi's thinking level")
    ran.add_argument(
        "--jobs", type=int, default=1, help="runs at once (each its own pi)"
    )
    reported = steps.add_parser(
        "report", help="a row per run: status, gate, refusals, time, cost, score"
    )
    reported.add_argument("study")
    reported.add_argument(
        "--judge",
        nargs="?",
        const="",
        help="judge exported figures not yet judged (default judge: the first)",
    )
    reported.add_argument("--repeats", type=int, default=3, help="default 3")
    batch.set_defaults(handler=_cmd_batch)

    ideas = commands.add_parser(
        "ideas", help="write PaperBanana-Bench test items as idea files to run"
    )
    ideas.add_argument(
        "items", nargs="*", metavar="ID", help="test-split ids (default: all)"
    )
    ideas.add_argument(
        "--out",
        type=Path,
        help="folder (default: <home>/devset/paperbanana/ideas)",
    )
    ideas.set_defaults(handler=_cmd_ideas)

    doctor = commands.add_parser(
        "doctor", help="check what this checkout needs before a run"
    )
    doctor.set_defaults(handler=_cmd_doctor)

    return parser


def _run_args(parser: Any) -> None:
    """Options of commands that run agent sessions."""
    parser.add_argument(
        "--stop-after-spec",
        action="store_true",
        help="stop once the spec is frozen, to review it",
    )
    parser.add_argument(
        "--planner",
        choices=list(PLANNERS),
        default="pi",
        help="pi (started by the pi extension's /paper) or scripted (offline replay)",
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
        help="read published memories from this folder (default: <home>/memory); "
        "an evaluation passes a frozen copy",
    )
    parser.add_argument(
        "--no-ask",
        action="store_true",
        help="answer the clarifying questions with their defaults instead of asking",
    )


def _positive(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = 0.0
    if value <= 0:
        raise argparse.ArgumentTypeError(f"must be a positive number, got {text!r}")
    return value


def _aspect(text: str) -> float:
    """``2.4``, ``16:9``, ``16/9``, or ``1200x500``; ``ImageSettings.resolve_aspect``
    checks it against the ratios the image models draw."""
    try:
        return parse_ratio(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def _mask(text: str) -> Mask:
    try:
        return Mask.parse(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def _copy_target(text: str) -> Path:
    path = Path(text).expanduser()
    if path.suffix.lower() not in DELIVERABLES:
        raise argparse.ArgumentTypeError(
            f"must end in {', '.join(DELIVERABLES)}, got {text!r}"
        )
    return path.resolve()


def _under_pi(args: argparse.Namespace) -> bool:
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
    if not _under_pi(args):
        return None
    from figo.planner.pi import BridgeAsker

    return DefaultAsker() if no_ask else BridgeAsker()


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def _cmd_new(args: argparse.Namespace) -> int:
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


def _cmd_resume(args: argparse.Namespace) -> int:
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
    if _under_pi(args):
        from figo.planner.pi import connect

        bridge = connect()
        # The extension shows where the pack stands and names the pi session it
        # runs in; a later `/paper <pack>` goes back to that session.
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
            images=images,
            events=bridge.event if bridge else None,
        )
    except KeyboardInterrupt:
        # The pack keeps what it reached (answers, spec, revisions), so the
        # next step is a command to paste, not a traceback.
        print(
            json.dumps(
                {
                    "pack": str(pack.root),
                    "status": pack.status,
                    "interrupted": True,
                    "next": f'`figo resume "{pack.root}"` continues from here',
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 130
    summary: dict[str, Any] = {"pack": str(pack.root), "status": status}
    if status == "new":
        summary["error"] = (
            f"the spec session ended without a frozen spec; see {pack.runs_dir}. "
            f'Run `figo resume "{pack.root}"` to try again.'
        )
    elif status == "spec_ready":
        summary["next"] = (
            f"review {pack.spec_path.name} (edit it if needed), then run "
            f'`figo resume "{pack.root}"`'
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
                f'read the report, then `figo decide "{pack.root}" accept` (or reject)'
            )
    if bridge is not None:
        bridge.notify("summary", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if status in ("passed", "spec_ready") else 1


def _cmd_ideas(args: argparse.Namespace) -> int:
    from figo.evaluation.paperbanana import write_ideas
    from figo.utils.config import home_dir

    out = args.out or home_dir() / "devset" / "paperbanana" / "ideas"
    written = write_ideas(out, args.items)
    print(json.dumps({"ideas": len(written), "folder": str(out)}))
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    from figo.cli.doctor import run_checks

    checks = run_checks()
    for check in checks:
        print(f"{check.level:<5} {check.name:<13} {check.detail}")
    return 1 if any(check.level == "fail" for check in checks) else 0


def _cmd_decide(args: argparse.Namespace) -> int:
    pack = Pack.open(args.pack)
    copied = pipeline.decide(pack, args.choice, note=args.note, copy_to=args.copy_to)
    print(
        json.dumps(
            {
                "pack": str(pack.root),
                "status": pack.status,
                "copied_to": str(copied) if copied else None,
                "report": str(pack.report_path),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def _cmd_favorite(args: argparse.Namespace) -> int:
    kept = add_favorite(Pack.open(args.pack), args.candidate)
    print(json.dumps({"favorite": str(kept)}, ensure_ascii=False))
    return 0


def _library_consult(model: str | None) -> Any:
    """The library's reader: the named judge of ``[[eval.judges]]``, else the first."""
    from figo.evaluation.judge import Judge

    return Judge.from_config(model).consult


def _cmd_library(args: argparse.Namespace) -> int:
    from collections import Counter

    from figo.library.sources import (
        import_figurebench_dev,
        import_paperbanana_ref,
        label,
    )
    from figo.library.store import Library

    library = Library.default()
    if args.action == "analyze":
        from figo.figure.prompts import SKILLS_DIR
        from figo.library.sources import analyze
        from figo.skills import load_skills, section

        # The figure task's skill says what to read, so the rule lives once.
        (reader,) = [s for s in load_skills(SKILLS_DIR) if s.name == "read-exemplar"]
        consult = _library_consult(args.model)
        done = analyze(
            library, consult, section(reader, "Read"), ids=args.id, redo=args.redo
        )
        print(json.dumps({"analyzed": done}))
    elif args.action == "prune":
        doomed = [
            e.id
            for e in library.all()
            if e.source == args.source and e.review != "keep"
        ]
        removed = library.remove(doomed)
        library.save()
        print(json.dumps({"removed": removed, "source": args.source}))
    elif args.action == "import" and args.source == "figurebench-dev":
        if args.images is None:
            raise SystemExit(
                "figurebench-dev needs --images, the downloaded image folder"
            )
        added = import_figurebench_dev(library, args.images, since=args.since)
        print(json.dumps({"imported": added, "library": str(library.root)}))
    elif args.action == "import":
        added = import_paperbanana_ref(library)
        print(json.dumps({"imported": added, "library": str(library.root)}))
    elif args.action == "label":
        consult = _library_consult(args.model)
        print(json.dumps({"labeled": label(library, consult, relabel=args.relabel)}))
    else:
        items = library.all()
        print(json.dumps({
            "figures": len(items),
            "sources": Counter(e.source for e in items),
            "topics": Counter(e.topic for e in items),
            "structures": Counter(e.structure or "unlabeled" for e in items),
            "reviews": library.review_counts(),
        }, ensure_ascii=False, indent=2))  # fmt: skip
    return 0


def _cmd_memory(args: argparse.Namespace) -> int:
    from figo.memory.lifecycle import extract, publish
    from figo.memory.store import MemoryStore
    from figo.utils.config import memory_dir

    store = MemoryStore((args.dir or memory_dir()).resolve())
    if args.action == "list":
        rows = [
            {"id": m.id, "check": m.check, "status": m.status,
             "evidence": len(m.evidence), "unwritten": m.unwritten()}
            for m in store.all()
        ]  # fmt: skip
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    elif args.action == "extract":
        for root in args.packs:
            result = extract(store, Pack.open(root.resolve()))
            print(json.dumps({"pack": root.name, "added": result.added,
                              "already_stored": result.known}, ensure_ascii=False))  # fmt: skip
    elif args.action == "verify":
        from figo.memory.verify import verify

        memories = [store.get(i) for i in args.ids] if args.ids else store.all()
        with open_renderer() as renderer:
            for memory in memories:
                replays = verify(store, memory, renderer)
                print(json.dumps({
                    "id": memory.id, "status": memory.status,
                    "holds": sum(r.holds for r in replays), "evidence": len(replays),
                    "failed": [vars(r) for r in replays if not r.holds],
                }, ensure_ascii=False))  # fmt: skip
    elif args.action == "publish":
        try:
            memory = publish(store, args.id)
        except (KeyError, ValueError) as exc:
            raise SystemExit(str(exc).strip("'\"")) from exc
        print(json.dumps({"id": memory.id, "status": memory.status}))
    return 0


def _cmd_icons(args: argparse.Namespace) -> int:
    from figo.assets.icons import IconLibrary

    if args.action == "build":
        from figo.assets.icon_build import build

        with open_renderer() as renderer:
            manifest = build(IconLibrary.catalog().root, renderer)
        print(json.dumps({k: manifest[k] for k in ("kept", "left_out")}, indent=2))
        return 0
    if args.action == "curate":
        from figo.assets.icon_curate import curate

        try:
            print(
                json.dumps(
                    curate(IconLibrary.catalog().root, IconLibrary.default().root)
                )
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        return 0
    library = IconLibrary.catalog() if args.catalog else IconLibrary.default()
    hits = library.search(" ".join(args.query))
    for n, icon in enumerate(hits, start=1):
        print(f"{n:>2}  {icon.ref:45} {icon.category:28} {icon.license}")
    if args.sheet and hits:
        with open_renderer() as renderer:
            png = library.sheet(hits, renderer)
        if png is not None:
            args.sheet.write_bytes(png)
    return 0 if hits else 1


def _cmd_batch(args: argparse.Namespace) -> int:
    from concurrent.futures import ThreadPoolExecutor

    from figo.evaluation import batch
    from figo.utils.io import write_json_atomic

    study = batch.Study(args.study)
    if args.action == "run":
        try:
            items = batch.bench_items(args.items)
            study.start(batch.conditions(args.model, args.thinking))
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc

        def one(item: batch.Item) -> None:
            pack = study.pack(item.id)
            if batch.finished(pack):
                logger.info("%s: already finished in %s", item.id, pack.name)
                return
            run = batch.run_in_pi(item, pack, args.model, args.thinking)
            study.record(item.id, run)
            logger.info("%s: %s after %.0f s", item.id, run["ended_by"], run["wall_s"])

        with ThreadPoolExecutor(max(1, args.jobs)) as pool:
            list(pool.map(one, items))
        print(json.dumps({"study": str(study.root), "items": len(items)}))
        return 0
    judge_model = None
    if args.judge is not None:
        from figo.evaluation.judge import Judge

        judge = Judge.from_config(args.judge or None)
        batch.judge_runs(study, judge, args.repeats)
        judge_model = judge.model
    rows = batch.report(study, judge_model)
    totals = batch.summary(rows)
    if judge_model is not None:
        totals["judge"] = judge_model
    write_json_atomic(study.root / batch.SUMMARY, totals)
    print(batch.table(rows))
    print(json.dumps({k: v for k, v in totals.items() if k != "rows"}, indent=2))
    return 0


def _cmd_eval(args: argparse.Namespace) -> int:
    import time

    from figo.evaluation.judge import Judge
    from figo.evaluation.paperbanana import (
        JudgeRefused,
        bench_items,
        compare,
        record,
    )
    from figo.utils.config import home_dir
    from figo.utils.io import write_json_atomic

    paths = dict(text.partition("=")[::2] for text in args.images)
    if any(not name or not path for name, path in paths.items()):
        raise SystemExit("images are NAME=PATH")
    if len(paths) < len(args.images):
        raise SystemExit("image names must differ")
    try:
        judge = Judge.from_config(args.judge)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    item = bench_items([args.item])[args.item]
    images = {name: Path(path).read_bytes() for name, path in paths.items()}
    try:
        results = compare(judge, item, images, repeats=args.repeats)
    except JudgeRefused as exc:
        raise SystemExit(str(exc)) from exc
    study = home_dir() / "evaluations" / (args.study or time.strftime("%Y%m%d"))
    out = study / f"{args.item}.{judge.model}.json"
    sources = {name: Path(path) for name, path in paths.items()}
    write_json_atomic(out, record(judge, item, sources, results, args.repeats))
    print(json.dumps({
        "judge": judge.model, "item": args.item, "out": str(out),
        "scores": {name: c.scores for name, c in results.items()},
    }, indent=2))  # fmt: skip
    return 0


def _arxiv_month(text: str) -> str:
    """``--since``: an arXiv month as its id starts, e.g. ``2401``."""
    if len(text) != 4 or not text.isdigit() or not 1 <= int(text[2:]) <= 12:
        raise argparse.ArgumentTypeError(f"{text!r} is not YYMM, e.g. 2401")
    return text


def _cmd_check(args: argparse.Namespace) -> int:
    pack = Pack.open(args.pack)
    if not pack.source_path.is_file():
        raise FileNotFoundError(f"{pack.root.name} has no figure.svg yet")
    spec = load_spec(pack.spec_path) if pack.spec_frozen else None
    with open_renderer() as renderer:
        # Opening the toolkit records the current source as a revision if it changed.
        toolkit = pipeline.figure_toolkit(pack, spec, renderer)
        try:
            verdict = toolkit.final_verdict()
        finally:
            toolkit.close()
    revision = pack.history.get(verdict.revision)
    directory = pack.history.directory(revision.index)
    summary = {
        "pack": str(pack.root),
        "revision": revision.index,
        "browser": revision.summary.get("browser"),
        **verdict.to_dict(limit=40),
        "files": [str(directory / name) for name in revision.files],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if verdict.passed else 1
