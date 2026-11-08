"""The run record: one JSON file per run that separates claims from verdicts.

``agent_finish`` is what the agent claimed. ``verdict`` is the environment's
deterministic judgement of the final artifact. Experiments should report the
verdict (plus human or model evaluations stored elsewhere), never the claim.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from paperharness.utils.io import write_json_atomic


@dataclass
class RunRecord:
    """Everything needed to compare runs across planners and profiles."""

    task: str
    mode: str
    run_tag: str
    planner: str
    model: str | None
    profile: dict[str, Any]
    renderer: str
    workspace: str
    elapsed_s: float
    agent_finish: dict[str, Any] | None
    agent_error: str | None
    verdict: dict[str, Any] | None
    revisions: dict[str, Any] = field(default_factory=dict)
    tool_calls: dict[str, int] = field(default_factory=dict)
    planner_stats: dict[str, Any] = field(default_factory=dict)
    rounds: list[dict[str, Any]] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def write_run_record(path: Path, record: RunRecord) -> Path:
    """Write ``record`` as JSON atomically."""
    return write_json_atomic(path, record.to_dict())
