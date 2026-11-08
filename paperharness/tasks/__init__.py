"""Task contracts and discovery. Concrete tasks live in the top-level ``tasks`` package."""

from paperharness.tasks.registry import enumerate_tasks, get_task_spec, get_toolkit
from paperharness.tasks.spec import PromptBundle, RunConfig, TaskSpec

__all__ = [
    "PromptBundle",
    "RunConfig",
    "TaskSpec",
    "enumerate_tasks",
    "get_task_spec",
    "get_toolkit",
]
