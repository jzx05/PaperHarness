"""``figo edit``: edit an image (``docs/edit.md``); ``figo editer``: its models.

``figo edit <image | edit pack>`` plans each round in an agent session and
asks the user and pi's model as it goes, so it runs under pi (``/figo-edit``, which passes ``--planner pi``) and has no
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
    edit.add_argument("--planner", choices=("pi",), help=argparse.SUPPRESS)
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
    from figo.edit import session
    from figo.edit.pack import EditPack
    from figo.edit.plan import plan_session
    from figo.edit.settings import EditSettings

    if args.planner != "pi":
        # The plan session, the judge, and every choice need pi's agent and dialogs.
        raise ValueError("figo edit runs in pi: type /figo-edit <image> there")
    settings = EditSettings.from_config()  # a broken config fails before any request
    if EditPack.is_pack(args.input):
        pack = EditPack.open(args.input)
    elif (
        args.input.suffix.lower() in (".png", ".jpg", ".jpeg") and args.input.is_file()
    ):
        pack = EditPack.create(args.input, packs_dir())
    else:
        raise ValueError(f"give a PNG or JPEG file, or an edit pack: {args.input}")
    setup_logging(args.log_level, pack.state_dir / "figo.log")

    from figo.planner.pi import BridgeAsker, connect, consult

    bridge = connect()
    bridge.request("pack", {"pack": str(pack.root), "progress": {"status": "editing"}})
    asker = BridgeAsker()
    kept = session.run(
        pack, settings, lambda p, f: consult(p, f, title="Edit check"), asker,
        plan_session(pack, asker, events=bridge.event),
        request=args.request, events=bridge.event,
    )  # fmt: skip
    summary = {
        "pack": str(pack.root), "status": "edited", "kept": kept,
        "image": str(pack.current),
        "next": f'`/figo-edit "{pack.root}"` edits it further',
    }  # fmt: skip
    bridge.notify("summary", summary)
    show(fields(summary), summary, images=[pack.current])
    return 0


def _editer(args: argparse.Namespace) -> int:
    from figo.edit.settings import EditSettings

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
