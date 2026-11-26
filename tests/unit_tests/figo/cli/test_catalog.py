"""The pi catalog: every action runs a real command with its real arguments."""

from __future__ import annotations

import argparse
import json

import pytest

from figo.cli import catalog
from figo.cli.main import build_parser, main


def _subparser(
    parser: argparse.ArgumentParser, words: tuple[str, ...]
) -> argparse.ArgumentParser:
    for word in words:
        (sub,) = [
            a for a in parser._actions if isinstance(a, argparse._SubParsersAction)
        ]
        parser = sub.choices[word]
    return parser


def test_every_action_runs_a_command_that_takes_its_arguments() -> None:
    parser = build_parser()
    actions = catalog.actions()
    assert len({(a.group, a.name) for a in actions}) == len(actions)
    for action in actions:
        command = _subparser(parser, action.argv)
        names = {a.dest for a in command._actions} | {
            flag for a in command._actions for flag in a.option_strings
        }
        for arg in action.args:
            assert arg.name in names, f"{action.group} {action.name}: {arg.name}"
            assert arg.source in ("", "pi-model", *catalog.SOURCES), arg.source
        # Whatever asks first says what it will do.
        assert action.level == "read" or action.effect, action
        assert not (action.background and action.detached), action


def test_figo_commands_and_choices_print_json(isolated_home, capsys) -> None:
    assert main(["commands"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert [g["name"] for g in groups] == [
        "pack", "Imager", "Editer", "icons", "memory", "batch", "eval", "library",
        "doctor",
    ]  # fmt: skip
    assert all(g["help"] and g["actions"] for g in groups)
    assert sum(len(g["actions"]) for g in groups) == len(catalog.actions())
    for source in catalog.SOURCES:
        assert main(["choices", source]) == 0
        assert isinstance(json.loads(capsys.readouterr().out), list)
    with pytest.raises(SystemExit):
        main(["choices", "nothing"])


def test_archive_hides_a_pack_from_the_picker(isolated_home, make_pack, capsys) -> None:
    pack = make_pack()
    assert main(["--json", "archive", str(pack.root)]) == 0
    data = json.loads((pack.root / "pack.json").read_text(encoding="utf-8"))
    assert data["archived"] is True
    capsys.readouterr()
    assert main(["--json", "choices", "pack"]) == 0
    choices = json.loads(capsys.readouterr().out)
    assert str(pack.root) not in [choice["value"] for choice in choices]


def test_a_command_reports_markdown_in_a_terminal_and_json_for_pi(
    isolated_home, capsys
) -> None:
    assert main(["memory", "list"]) == 0
    assert capsys.readouterr().out.startswith("No memories yet")
    assert main(["--json", "memory", "list"]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown == {"markdown": shown["markdown"], "data": [], "images": []}
