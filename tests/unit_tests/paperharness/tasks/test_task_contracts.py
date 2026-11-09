"""Task discovery, prompts, and prompt/toolkit consistency."""

from __future__ import annotations

import re

import pytest

from paperharness.prompt.utils import Numbered, format_prompt
from paperharness.tasks import enumerate_tasks, get_task_spec
from paperharness.tools.profile import PROFILES
from tests.unit_tests.helpers import UnsetArgs


def test_tasks_are_discovered() -> None:
    assert {"figure", "poster"} <= set(enumerate_tasks())
    with pytest.raises(ValueError, match="unknown task"):
        get_task_spec("nope")


def test_prompt_rendering_is_strict() -> None:
    rendered = format_prompt(
        {"A": ["x {{v}}"], "B": Numbered(["one", "two\nmore"])}, variables={"v": 1}
    )
    assert "## A\n\n- x 1" in rendered
    assert "## B\n\n1. one\n2. two\n   more" in rendered
    with pytest.raises(KeyError):
        format_prompt("{{missing}}", variables={})


@pytest.mark.parametrize("task", ["figure", "poster"])
@pytest.mark.parametrize("profile", list(PROFILES))
def test_prompts_render_and_name_only_registered_tools(
    task, profile, figure_toolkit, poster_toolkit
) -> None:
    if task == "poster" and PROFILES[profile].semantic_ops:
        pytest.skip("the poster task has no semantic operations")
    if task == "figure" and profile == "fill":
        pytest.skip("the figure task has no panels to fill")
    spec = get_task_spec(task)
    options = spec.parse_options(UnsetArgs(), {})
    variables = {
        "task": task, "profile": profile, "workspace": "/w", "source_name": spec.source_name,
        "source_path": f"/w/{spec.source_name}", "assets_dir": "/w/assets", "guides_dir": "/g",
        "has_paper": True, "paper_path": "/w/paper/paper.md", "paper_title": "T",
        "memory_index": "", **options,
    }  # fmt: skip
    text = spec.prompts.render("system", variables) + spec.prompts.render(
        "user", variables
    )
    assert "{{" not in text
    build = figure_toolkit if task == "figure" else poster_toolkit
    tools = set(build(profile=profile, paper=True).tool_names())
    mentioned = set(re.findall(r"`([a-z_]+)`", text))
    known_tools = {"render", "restore_revision", "view_revision", "inspect_objects", "diff_revisions",
                   "set_text", "set_attributes", "move_objects", "delete_objects", "add_node", "connect",
                   "paper_outline", "read_paper", "finish", "import_figure", "measure_fill"}  # fmt: skip
    named_tools = mentioned & known_tools
    unavailable = named_tools - tools - {"view_revision", "inspect_objects"}
    assert not unavailable, f"prompt names unregistered tools: {unavailable}"


def test_default_profiles_are_the_full_sets(figure_toolkit, poster_toolkit) -> None:
    assert get_task_spec("figure").default_profile == "ops"
    assert get_task_spec("poster").default_profile == "fill"
    assert "set_text" in figure_toolkit(profile="ops").tool_names()
    assert "measure_fill" in poster_toolkit(profile="fill").tool_names()


def test_figure_task_refuses_the_fill_profile(figure_toolkit) -> None:
    with pytest.raises(ValueError, match="no panels to fill"):
        figure_toolkit(profile="fill")
