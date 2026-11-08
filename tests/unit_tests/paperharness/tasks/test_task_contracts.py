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
@pytest.mark.parametrize("mode", ["generate", "edit"])
def test_prompts_render_and_name_only_registered_tools(
    task, profile, mode, figure_toolkit
) -> None:
    if task == "poster" and PROFILES[profile].semantic_ops:
        pytest.skip("the poster task has no semantic operations")
    spec = get_task_spec(task)
    options = spec.parse_options(UnsetArgs(), {})
    variables = {
        "task": task, "mode": mode, "profile": profile, "workspace": "/w", "source_name": spec.source_name,
        "source_path": f"/w/{spec.source_name}", "assets_dir": "/w/assets", "guides_dir": "/g",
        "has_paper": True, "paper_path": "/w/paper/paper.md", "paper_title": "T", "instruction": "do x",
        "memory_index": "", **options,
    }  # fmt: skip
    text = spec.prompts.render("system", variables) + spec.prompts.render(
        "user", variables
    )
    assert "{{" not in text
    if task == "figure":
        tools = set(figure_toolkit(profile=profile, paper=True).tool_names())
        mentioned = set(re.findall(r"`([a-z_]+)`", text))
        known_tools = {"render", "restore_revision", "view_revision", "inspect_objects", "diff_revisions",
                       "set_text", "set_attributes", "move_objects", "delete_objects", "add_node", "connect",
                       "paper_outline", "read_paper", "finish"}  # fmt: skip
        named_tools = mentioned & known_tools
        unavailable = named_tools - tools - {"view_revision", "inspect_objects"}
        assert not unavailable, f"prompt names unregistered tools: {unavailable}"
