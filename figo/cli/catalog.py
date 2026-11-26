"""The commands pi offers, described for the extension.

Each command group (:mod:`figo.cli.groups`) declares, beside its argparse
parsers, a line of help per pi command (``HELP``) and the :class:`Action`
entries pi shows as ``/figo-<group> <action>``:
what to run, its arguments and where their choices come from, whether it may
run without asking (``read``) or needs the user's yes (``confirm``, with the
effect named), and whether it runs in the background or apart from pi.

``figo commands`` prints the catalog as JSON; the extension registers one pi
command per group from it, so a new action needs no TypeScript.
``figo choices <source>`` lists the values a picker offers (:data:`SOURCES`).
The same catalog gates the ``figo_command`` tool the chat model calls.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

from figo.utils.config import home_dir, load_config, packs_dir
from figo.utils.io import read_json


@dataclass(frozen=True)
class Arg:
    """One argument of an action, as pi asks for it when it is missing."""

    #: A positional's name, or an option such as ``--judge``.
    name: str
    #: What the picker or input box asks.
    prompt: str
    #: Where the choices come from (:data:`SOURCES`), or "" to type a value.
    source: str = ""
    #: Fixed choices, when there is no source.
    options: tuple[str, ...] = ()
    required: bool = True
    #: Takes several values (a positional with ``nargs``).
    many: bool = False
    #: An option without a value, such as ``--judge`` (yes or no).
    flag: bool = False


@dataclass(frozen=True)
class Action:
    """One thing pi can run: ``/figo-<group> <name>`` runs ``figo <argv> <args>``."""

    group: str
    #: The action within its group; "" when the group has only this one.
    name: str
    argv: tuple[str, ...]
    help: str
    args: tuple[Arg, ...] = ()
    #: ``read`` runs at once; ``confirm`` asks first, naming ``effect``.
    level: Literal["read", "confirm"] = "read"
    effect: str = ""
    #: Runs behind the chat, its progress on the status line.
    background: bool = False
    #: Runs apart from pi, so quitting pi does not stop it (hours-long runs).
    detached: bool = False


def _packs() -> list[dict[str, str]]:
    """Figure packs, latest first; a project appears through its current figure.

    New paper packs live under ``packs/paper/``; packs made before the task
    folders existed stay directly under ``packs/`` and remain selectable.
    """
    roots = (packs_dir(), packs_dir("paper"))
    found: list[tuple[Path, dict[str, str]]] = []
    for root in roots:
        for path in root.glob("*/pack.json") if root.is_dir() else []:
            if read_json(path).get("archived"):
                continue
            found.append(
                (
                    path,
                    {
                        "value": str(path.parent),
                        "label": path.parent.name,
                        "description": _stage(path),
                    },
                )
            )
        for path in root.glob("*/project.json") if root.is_dir() else []:
            project = read_json(path)
            current = project.get("current")
            item = next(
                (figure for figure in project.get("figures") or []
                 if figure["id"] == current),
                None,
            )
            if item is None:
                continue
            figure = path.parent / item["path"]
            meta = figure / "pack.json"
            if not meta.is_file() or read_json(meta).get("archived"):
                continue
            found.append(
                (
                    meta,
                    {
                        "value": str(figure),
                        "label": path.parent.name,
                        "description": _stage(meta),
                    },
                )
            )
    found.sort(key=lambda pair: pair[0].stat().st_mtime, reverse=True)
    return [item for _, item in found]


def _stage(path: Path) -> str:
    data = read_json(path)
    if result := data.get("result"):
        return result.get("status", "")
    return "spec frozen" if data.get("spec") else "started"


def _studies(running: bool = False) -> list[dict[str, str]]:
    from figo.evaluation.batch import Study, running_pid

    root = home_dir() / "evaluations"
    names = (
        sorted((p.name for p in root.glob("*/batch.json")), reverse=True)
        if root.is_dir()
        else []
    )
    rows = []
    for name in names:
        alive = running_pid(Study(name)) is not None
        if running and not alive:
            continue
        rows.append(
            {"value": name, "label": name, "description": "running" if alive else ""}
        )
    return rows


def _memories() -> list[dict[str, str]]:
    from figo.memory.store import MemoryStore
    from figo.utils.config import memory_dir

    return [
        {
            "value": m.id,
            "label": m.id,
            "description": f"{m.kind}, {m.status}, {len(m.evidence)} evidence",
        }
        for m in MemoryStore(memory_dir()).all()
    ]


def _items() -> list[dict[str, str]]:
    meta = home_dir() / "devset" / "paperbanana" / "test_meta.json"
    if not meta.is_file():
        return []
    return [
        {"value": m["id"], "label": m["id"], "description": m.get("category", "")}
        for m in read_json(meta)
    ]


def _judges() -> list[dict[str, str]]:
    return [
        {"value": j["model"], "label": j["model"], "description": j.get("base_url", "")}
        for j in load_config().get("eval", {}).get("judges", [])
    ]


def _edit_models() -> list[dict[str, str]]:
    from figo.cli.groups.image import entries

    return [
        {
            "value": e["value"],
            "label": e["model"],
            "description": f"{e['api']} · {e['base_url']}"
            + (" · edits" if e["draws"] == "yes" else ""),
        }
        for e in entries(table="edit")
    ]


def _image_models() -> list[dict[str, str]]:
    from figo.cli.groups.image import entries

    return [
        {
            "value": e["value"],
            "label": e["model"],
            "description": f"{e['api']} · {e['base_url']} · {e['size'] or '2K'}"
            + (" · draws" if e["draws"] == "yes" else ""),
        }
        for e in entries()
    ]


def _candidates(pack: str | None) -> list[dict[str, str]]:
    if not pack or not (Path(pack) / "pack.json").is_file():
        return []
    blueprint = read_json(Path(pack) / "pack.json").get("blueprint") or {}
    return [
        {"value": c["name"], "label": c["name"], "description": c.get("model", "")}
        for c in blueprint.get("candidates", [])
        if not c.get("error")
    ]


#: Picker sources: ``source -> (pack) -> choices``; ``pack`` is the action's
#: pack argument, for choices that depend on it.
SOURCES: dict[str, Callable[[str | None], list[dict[str, str]]]] = {
    "pack": lambda _: _packs(),
    "study": lambda _: _studies(),
    "running-study": lambda _: _studies(running=True),
    "memory": lambda _: _memories(),
    "item": lambda _: _items(),
    "judge": lambda _: _judges(),
    "image-model": lambda _: _image_models(),
    "edit-model": lambda _: _edit_models(),
    "candidate": _candidates,
}


def actions() -> list[Action]:
    """Every action, group by group, in the order pi lists them."""
    from figo.cli.groups import GROUPS

    return [action for group in GROUPS for action in group.ACTIONS]


def catalog() -> list[dict[str, Any]]:
    """The catalog as ``figo commands`` prints it: each group with its help and
    its actions, in order."""
    from figo.cli.groups import GROUPS

    return [
        {"name": name, "help": help_,
         "actions": [asdict(a) for a in module.ACTIONS if a.group == name]}
        for module in GROUPS
        for name, help_ in module.HELP.items()
    ]  # fmt: skip


def choices(source: str, pack: str | None = None) -> list[dict[str, str]]:
    """The values a picker offers for ``source``.

    Raises:
        ValueError: If ``source`` is not one of :data:`SOURCES`.
    """
    if source not in SOURCES:
        raise ValueError(f"unknown choice source {source!r}; one of {sorted(SOURCES)}")
    return SOURCES[source](pack)
