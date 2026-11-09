"""Poster prompt assembly. Sections follow the session's harness profile."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from paperharness.prompt.common import OUTPUT_DISCIPLINE, feedback_section
from paperharness.prompt.utils import Numbered, PromptNode
from paperharness.tools.profile import get_profile
from tasks.poster.prompts import system as parts
from tasks.poster.prompts import user as user_parts


def system_prompt(variables: Mapping[str, Any]) -> PromptNode:
    """Assemble the system prompt for the session's profile."""
    profile = get_profile(str(variables["profile"]))
    workspace = list(parts.WORKSPACE)
    if variables.get("has_paper"):
        workspace.insert(1, parts.PAPER)
    sections: dict[str, Any] = {
        "Role": parts.ROLE,
        "Workspace": workspace,
        "Representation contract": parts.CONTRACT,
        "Feedback": feedback_section(profile),
    }
    if profile.fill_report:
        sections["Fill"] = parts.FILL
    sections["Workflow"] = Numbered(parts.GENERATE_WORKFLOW)
    sections["Quality bar"] = parts.QUALITY
    sections["Output discipline"] = OUTPUT_DISCIPLINE
    return sections


def user_prompt(variables: Mapping[str, Any]) -> PromptNode:
    """Assemble the user prompt: the concrete task and how to begin."""
    paper = (
        "{{paper_title}} (`{{paper_path}}`)" if variables.get("has_paper") else "none"
    )
    brief = str(variables.get("brief") or user_parts.DEFAULT_BRIEF)
    brief = brief.replace("{{", "{ {").replace("}}", "} }")
    task = user_parts.TASK_GENERATE.replace("<brief>", brief).replace("<paper>", paper)
    return {"Task": task, "Begin": user_parts.BEGIN_GENERATE}
