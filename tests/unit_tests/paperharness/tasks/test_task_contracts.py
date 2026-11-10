"""Task discovery, prompts, and prompt/toolkit consistency."""

from __future__ import annotations

import re

import pytest

from paperharness.prompt.utils import Numbered, format_prompt
from paperharness.tasks import enumerate_tasks, get_task_spec
from tests.unit_tests.helpers import UnsetArgs


def test_tasks_are_discovered() -> None:
    assert {"figure", "poster"} <= set(enumerate_tasks())
    with pytest.raises(ValueError, match="unknown task"):
        get_task_spec("nope")


def test_the_cli_reports_an_unknown_task_as_a_usage_error(capsys) -> None:
    from paperharness.cli.main import main

    with pytest.raises(SystemExit) as exited:
        main(["check", "--task", "nope", "--workspace", "missing-ws"])
    assert exited.value.code == 2
    assert "invalid choice: 'nope'" in capsys.readouterr().err


def test_prompt_rendering_is_strict() -> None:
    rendered = format_prompt(
        {"A": ["x {{v}}"], "B": Numbered(["one", "two\nmore"])}, variables={"v": 1}
    )
    assert "## A\n\n- x 1" in rendered
    assert "## B\n\n1. one\n2. two\n   more" in rendered
    with pytest.raises(KeyError):
        format_prompt("{{missing}}", variables={})


@pytest.mark.parametrize("task", ["figure", "poster"])
def test_prompts_render_and_name_only_registered_tools(
    task, figure_toolkit, poster_toolkit
) -> None:
    spec = get_task_spec(task)
    options = spec.parse_options(UnsetArgs(), {})
    variables = {
        "task": task, "workspace": "/w", "source_name": spec.source_name,
        "source_path": f"/w/{spec.source_name}", "assets_dir": "/w/assets", "guides_dir": "/g",
        "has_paper": True, "paper_path": "/w/paper/paper.md", "paper_title": "T",
        **options,
    }  # fmt: skip
    text = spec.prompts.render("system", variables) + spec.prompts.render(
        "user", variables
    )
    assert "{{" not in text
    build = figure_toolkit if task == "figure" else poster_toolkit
    tools = set(build(paper=True).tool_names())
    mentioned = set(re.findall(r"`([a-z_]+)`", text))
    known_tools = {"render", "restore_revision", "view_revision", "inspect_objects", "diff_revisions",
                   "set_text", "set_attributes", "move_objects", "delete_objects", "add_node", "connect",
                   "paper_outline", "read_paper", "finish", "import_figure", "measure_fill"}  # fmt: skip
    unavailable = (mentioned & known_tools) - tools
    assert not unavailable, f"prompt names unregistered tools: {unavailable}"


def test_every_run_gets_the_full_tool_set(figure_toolkit, poster_toolkit) -> None:
    figure_tools = set(figure_toolkit().tool_names())
    assert {
        "render", "restore_revision", "view_revision", "inspect_objects", "diff_revisions",
        "set_text", "set_attributes", "move_objects", "delete_objects", "add_node", "connect",
    } <= figure_tools  # fmt: skip
    assert {"import_figure", "measure_fill"} <= set(poster_toolkit().tool_names())
