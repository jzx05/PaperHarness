"""The run record: one JSON file per run that separates claims from verdicts.

``agent_finish`` is what the agent claimed. ``verdict`` is the environment's
deterministic judgement of the final artifact. Report the verdict (plus human
or model evaluations stored elsewhere), never the claim.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from paperharness.utils.io import write_json_atomic


@dataclass
class RunRecord:
    """Everything needed to review a run and compare it with others."""

    task: str
    run_tag: str
    planner: str
    model: str | None
    renderer: str
    workspace: str
    elapsed_s: float
    #: The accepted ``finish`` call (``status``, ``summary``): the agent's claim.
    agent_finish: dict[str, Any] | None
    #: Why the planner stopped abnormally, e.g. an SDK error or a timeout.
    agent_error: str | None
    #: The environment's judgement of the final source (``Verdict.to_dict``).
    verdict: dict[str, Any] | None
    #: ``baseline`` and ``final`` revision indices, revisions ``created`` during
    #: the session (the baseline excluded), and the ``total``.
    revisions: dict[str, Any] = field(default_factory=dict)
    #: Calls per tool name, as counted by the toolkit.
    tool_calls: dict[str, int] = field(default_factory=dict)
    #: Backend-specific statistics, e.g. turns, token usage, and cost.
    planner_stats: dict[str, Any] = field(default_factory=dict)
    #: Browser that rendered and measured the run (name and version), if any.
    browser: dict[str, str] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def write_run_record(path: Path, record: RunRecord) -> Path:
    """Write ``record`` as JSON atomically."""
    return write_json_atomic(path, record.to_dict())
