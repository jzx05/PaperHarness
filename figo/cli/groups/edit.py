"""``figo edit``: edit an image (``docs/edit.md``); ``figo editer``: its models.

``figo edit <image | edit pack>`` asks whether to edit, reconstruct as SVG,
or both; edits plan each round in an agent session and ask the user and pi's
model as they go, so it runs under pi (``/figo-edit``, which passes ``--planner pi``) and has no
catalog action. ``figo editer show|use`` lists and switches the
``[[edit.models]]`` entries like ``figo image`` does the blueprint's.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from figo.cli.catalog import Action, Arg
from figo.cli.groups.image import entries, switch
from figo.cli.output import fields, show, table
from figo.utils.config import packs_dir
from figo.utils.logging import setup_logging

HELP = {"Editer": "the gpt-image models that edit images: show, switch"}
ACTIONS = (
    Action("Editer", "show", ("editer", "show"),
           "the edit models in config.toml, which edit, and whether the settings hold"),
    Action("Editer", "use", ("editer", "use"),
           "choose the gpt-image models that edit images",
           (Arg("models", "Which models edit?", source="edit-model", many=True),),
           level="confirm", effect="rewrites config.toml: the chosen [[edit.models]] "
           "entries edit, the others get enabled = false"),
)  # fmt: skip


def register(commands: Any) -> None:
    edit = commands.add_parser(
        "edit", help="edit an image with gpt-image (in pi: /figo-edit)"
    )
    edit.add_argument(
        "input", type=Path, help="a PNG or JPEG, or an edit pack to go on with"
    )
    edit.add_argument(
        "--request",
        help="the first round's request, e.g. \"make the 'Encoder' box light blue\"",
    )
    edit.add_argument(
        "--svg-only",
        action="store_true",
        help="reconstruct the image as SVG without editing it, asking nothing",
    )
    edit.add_argument(
        "--pack",
        type=Path,
        help="where the new edit pack goes (default: packs/<date>-edit-<name>)",
    )
    edit.add_argument("--planner", choices=("pi", "scripted"), help=argparse.SUPPRESS)
    edit.add_argument(
        "--script", type=Path, help="the scripted planner's tool calls (offline runs)"
    )
    edit.set_defaults(handler=_edit)

    editer = commands.add_parser(
        "editer", help="the gpt-image models that edit images: show, use"
    )
    steps = editer.add_subparsers(dest="action", required=True)
    steps.add_parser("show", help="the configured edit models and which edit")
    use = steps.add_parser("use", help="choose the models that edit")
    use.add_argument(
        "models",
        nargs="+",
        help="model names or entry numbers (see `figo editer show`)",
    )
    editer.set_defaults(handler=_editer)  # fmt: skip


def _edit(args: argparse.Namespace) -> int:
    from figo.edit import rounds as session
    from figo.edit.pack import EditPack

    scripted = args.planner == "scripted"
    if scripted and not (args.svg_only and args.script):
        raise ValueError(
            "a scripted run reconstructs only: give --svg-only and --script"
        )
    if not scripted and args.planner != "pi":
        # The plan session, the judge, and every choice need pi's agent and dialogs.
        raise ValueError("figo edit runs in pi: type /figo-edit <image> there")
    if EditPack.is_pack(args.input):
        pack = EditPack.open(args.input)
    elif (
        args.input.suffix.lower() in (".png", ".jpg", ".jpeg") and args.input.is_file()
    ):
        pack = EditPack.create(args.input, packs_dir(), args.pack)
    else:
        raise ValueError(f"give a PNG or JPEG file, or an edit pack: {args.input}")
    setup_logging(args.log_level, pack.state_dir / "figo.log")
    bridge = asker = None
    if not scripted:
        from figo.planner.pi import BridgeAsker, connect

        bridge, asker = connect(), BridgeAsker()
        bridge.request(
            "pack", {"pack": str(pack.root), "progress": {"status": "editing"}}
        )
    events = bridge.event if bridge else None
    mode = session.SVG if args.svg_only else session.ask_mode(asker)
    summary: dict[str, Any] = {"pack": str(pack.root)}
    if mode in (session.EDIT, session.BOTH):
        summary.update(_revise(args, pack, asker, events))
    if mode in (session.SVG, session.BOTH):
        summary.update(_reconstruct(args, pack, events))
    summary["next"] = f'`/figo-edit "{pack.root}"` edits it further'
    if bridge is not None:
        bridge.notify("summary", summary)
    show(fields(summary), summary, images=[pack.current])
    return 0 if summary.get("svg_status", "passed") == "passed" else 1


def _revise(args: argparse.Namespace, pack: Any, asker: Any, events: Any) -> dict:
    """The rounds of edits; what they kept."""
    from figo.edit import rounds as session
    from figo.edit.revise.session import plan_session
    from figo.edit.revise.settings import EditSettings
    from figo.planner.pi import consult

    settings = EditSettings.from_config()  # a broken config fails before any request
    kept = session.run(
        pack, settings, lambda p, f: consult(p, f, title="Edit check"), asker,
        plan_session(pack, asker, events=events), request=args.request, events=events,
    )  # fmt: skip
    return {"kept": kept, "image": str(pack.current)}


def _reconstruct(args: argparse.Namespace, pack: Any, events: Any) -> dict:
    """The current version as SVG; where it ended."""
    from figo.canvas.render import open_renderer
    from figo.edit.reconstruct import pipeline as reconstruct
    from figo.figure.pipeline import AgentOptions

    svg = reconstruct.svg_pack(pack)
    agent = AgentOptions(
        planner=args.planner, script=args.script.resolve() if args.script else None
    )
    with open_renderer() as renderer:
        reconstruct.reconstruct(svg, agent, renderer, events=events)
    result = svg.result
    return {
        "svg_pack": str(svg.root),
        "svg_status": result["status"],
        "figure": str(svg.source_path),
        "exports": [str(svg.root / name) for name in result["exports"]],
        "report": str(svg.report_path),
        "gate": {"passed": result["verdict"]["passed"],
                 "counts": result["verdict"].get("counts")},
    }  # fmt: skip


def _editer(args: argparse.Namespace) -> int:
    from figo.edit.revise.settings import EditSettings

    if args.action == "use":
        switch(args.models, "edit", EditSettings.from_config)
    rows = [{**row, "edits": row["draws"]} for row in entries(table="edit")]
    try:
        settings = EditSettings.from_config()
        status, models = "ok", ", ".join(m.model for m in settings.models)
    except ValueError as exc:
        status, models = f"fails: {exc}", None
    markdown = "\n\n".join([
        table(rows, ["number", "model", "api", "base_url", "key", "edits"]),
        fields({"settings": status, "edits with": models}),
    ])  # fmt: skip
    # A failing setting is part of the report, not a failed command.
    show(markdown, {"models": rows, "settings": status})
    return 0
