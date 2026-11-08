"""Figure prompt assembly. Sections follow the session's mode and harness profile."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from paperharness.prompt.common import OUTPUT_DISCIPLINE, feedback_section
from paperharness.prompt.utils import Numbered, PromptNode
from paperharness.tools.profile import get_profile
from tasks.figure.prompts import system as parts
from tasks.figure.prompts import user as user_parts


def system_prompt(variables: Mapping[str, Any]) -> PromptNode:
    """Assemble the system prompt for the session's mode and profile."""
    profile = get_profile(str(variables["profile"]))
    edit = variables.get("mode") == "edit"
    workspace = list(parts.WORKSPACE)
    if not profile.direct_writes:
        workspace[0] = parts.SOURCE_OPS_ONLY
    if variables.get("has_paper"):
        workspace.insert(1, parts.PAPER)
    feedback: list[Any] = feedback_section(profile)
    if profile.semantic_ops:
        feedback.append(parts.OPS if profile.direct_writes else parts.OPS_ONLY)
    if edit:
        workflow = parts.EDIT_WORKFLOW
    else:
        workflow = (
            parts.GENERATE_WORKFLOW
            if profile.direct_writes
            else parts.GENERATE_WORKFLOW_OPS
        )
    return {
        "Role": parts.ROLE,
        "Workspace": workspace,
        "Representation contract": parts.CONTRACT,
        "Feedback": feedback,
        "Workflow": Numbered(workflow),
        "Quality bar": parts.QUALITY,
        "Output discipline": OUTPUT_DISCIPLINE,
    }


def user_prompt(variables: Mapping[str, Any]) -> PromptNode:
    """Assemble the user prompt: the concrete task and how to begin."""
    paper = (
        "{{paper_title}} (`{{paper_path}}`)" if variables.get("has_paper") else "none"
    )
    if variables.get("mode") == "edit":
        task = user_parts.TASK_EDIT.replace("<paper>", paper)
        begin = user_parts.BEGIN_EDIT
    else:
        brief = _literal(str(variables.get("brief") or user_parts.DEFAULT_BRIEF))
        task = user_parts.TASK_GENERATE.replace("<brief>", brief).replace(
            "<paper>", paper
        )
        begin = user_parts.BEGIN_GENERATE
    return {"Task": task, "Begin": begin}


def _literal(text: str) -> str:
    """Keep user-supplied text from being read as a ``{{placeholder}}``."""
    return text.replace("{{", "{ {").replace("}}", "} }")
