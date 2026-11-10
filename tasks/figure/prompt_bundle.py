"""Figure prompt assembly.

The factories return prompt trees (see ``paperharness.prompt.utils``); the
runner renders them with the run variables, and rendering fails on unknown
``{{placeholders}}``. The feedback section must describe what ``render``
actually returns, so it reuses the shared ``FEEDBACK`` text.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from paperharness.prompt.common import FEEDBACK, OUTPUT_DISCIPLINE
from paperharness.prompt.utils import Numbered, PromptNode
from tasks.figure.prompts import system as parts
from tasks.figure.prompts import user as user_parts


def system_prompt(variables: Mapping[str, Any]) -> PromptNode:
    """Assemble the system prompt."""
    workspace = list(parts.WORKSPACE)
    # Mention the paper and its reading tools only when the run has a paper;
    # the paper tools are registered only then.
    if variables.get("has_paper"):
        workspace.insert(1, parts.PAPER)
    return {
        "Role": parts.ROLE,
        "Workspace": workspace,
        "Representation contract": parts.CONTRACT,
        "Feedback": [*FEEDBACK, parts.OPS],
        "Workflow": Numbered(parts.GENERATE_WORKFLOW),
        "Quality bar": parts.QUALITY,
        "Output discipline": OUTPUT_DISCIPLINE,
    }


def user_prompt(variables: Mapping[str, Any]) -> PromptNode:
    """Assemble the user prompt: the concrete task and how to begin."""
    paper = (
        "{{paper_title}} (`{{paper_path}}`)" if variables.get("has_paper") else "none"
    )
    brief = _literal(str(variables.get("brief") or user_parts.DEFAULT_BRIEF))
    # ``<brief>`` and ``<paper>`` are filled here, before rendering; the
    # ``{{...}}`` placeholders in ``paper`` are filled when the prompt renders.
    task = user_parts.TASK_GENERATE.replace("<brief>", brief).replace("<paper>", paper)
    return {"Task": task, "Begin": user_parts.BEGIN_GENERATE}


def _literal(text: str) -> str:
    """Keep user-supplied text from being read as a ``{{placeholder}}``.

    Rendering is strict, so a brief containing ``{{name}}`` would otherwise
    fail the run as an unknown placeholder or pull in a run variable.
    """
    return text.replace("{{", "{ {").replace("}}", "} }")
