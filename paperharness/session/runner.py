"""Run one agent session on a workspace.

The runner owns everything around the planner: preparing the workspace and
paper, rendering prompts, and writing the run record with the environment's
final verdict.
"""

from __future__ import annotations

import json
import shutil
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from paperharness.canvas.workspace import Workspace
from paperharness.evaluation.result import RunRecord, write_run_record
from paperharness.planner.base import Planner
from paperharness.sources.paper import Paper, load_paper
from paperharness.tasks.registry import get_toolkit
from paperharness.tasks.spec import RunConfig, TaskSpec
from paperharness.utils.io import write_json_atomic, write_text_atomic
from paperharness.utils.logging import get_logger

logger = get_logger("runner")

#: The paper's sections as extracted when it was attached, under
#: ``<workspace>/paper/``. Frozen: later sessions load it instead of parsing the
#: paper again, so section IDs stay stable.
PAPER_SECTIONS = "sections.json"
#: The same sections rendered as Markdown with section IDs, for file tools.
NORMALIZED_PAPER = "paper.md"


def prepare_workspace(
    spec: TaskSpec, root: Path, *, options: Mapping[str, Any], paper_file: Path | None
) -> tuple[Workspace, Paper | None]:
    """Open or create a workspace and attach the paper, if any.

    A new paper is extracted once into ``paper/sections.json`` and rendered
    into ``paper/paper.md``, next to a copy of the original file. Later
    sessions load the extraction.
    """
    if Workspace.is_workspace(root):
        workspace = Workspace.open(root)
        if workspace.task != spec.name:
            raise ValueError(
                f"{root} is a {workspace.task!r} workspace, not {spec.name!r}"
            )
    else:
        workspace = Workspace.create(
            root,
            task=spec.name,
            source_name=spec.source_name,
            template=spec.new_source(options),
        )
        # Options are stored once, at creation; see ``stored_options``.
        write_json_atomic(workspace.state_dir / "options.json", dict(options))
    sections = workspace.paper_dir / PAPER_SECTIONS
    if paper_file is not None:
        paper = load_paper(paper_file)
        workspace.paper_dir.mkdir(exist_ok=True)
        # The paper may already be the workspace's copy; copying a file onto
        # itself fails.
        if paper_file.resolve() != (workspace.paper_dir / paper_file.name).resolve():
            shutil.copy2(paper_file, workspace.paper_dir / paper_file.name)
        write_json_atomic(sections, paper.to_dict())
        write_text_atomic(workspace.paper_dir / NORMALIZED_PAPER, paper.to_markdown())
        return workspace, paper
    if sections.is_file():
        data = json.loads(sections.read_text(encoding="utf-8"))
        return workspace, Paper.from_dict(data, path=sections)
    return workspace, None


def stored_options(workspace_root: Path) -> dict[str, Any]:
    """Options recorded when the workspace was created.

    Task specs merge them over their defaults, and command-line flags override
    them; flags given later are not written back.
    """
    path = workspace_root / ".paperharness" / "options.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def prompt_variables(
    spec: TaskSpec, workspace: Workspace, config: RunConfig
) -> dict[str, Any]:
    """Variables available to prompt templates and tool descriptions."""
    has_paper = config.paper is not None
    variables: dict[str, Any] = {
        "task": spec.name,
        "workspace": str(workspace.root),
        "source_name": workspace.source_name,
        "source_path": str(workspace.source_path),
        "assets_dir": str(workspace.assets_dir),
        "guides_dir": str(spec.guides_dir or ""),
        "has_paper": has_paper,
        "paper_path": (
            str(workspace.paper_dir / NORMALIZED_PAPER) if has_paper else "(none)"
        ),
        "paper_title": config.paper.title if config.paper else "(none)",
    }
    # Simple task options are exposed too, without shadowing the names above.
    for key, value in config.options.items():
        if isinstance(value, (str, int, float, bool)):
            variables.setdefault(key, value)
    return variables


def run_session(
    *,
    spec: TaskSpec,
    workspace: Workspace,
    config: RunConfig,
    planner: Planner,
    renderer: Any,
    max_turns: int,
    model: str | None = None,
    tool_budget: int | None = None,
) -> RunRecord:
    """Run a planner session and write ``result.json`` into the run directory.

    The caller owns ``renderer`` and closes it; the toolkit built here is
    closed when the session ends.
    """
    config.run_dir.mkdir(parents=True, exist_ok=True)
    toolkit = get_toolkit(
        spec.name,
        workspace=workspace,
        config=config,
        renderer=renderer,
        trace_path=config.run_dir / "trace.jsonl",
    )
    toolkit.tool_budget = tool_budget
    # Counted after the toolkit has synced the session baseline (recording one
    # if the source changed), so the ``created`` count below excludes it.
    revisions_before = len(workspace.history)
    try:
        variables = prompt_variables(spec, workspace, config)
        system_prompt = spec.prompts.render("system", variables)
        user_message = spec.prompts.render("user", variables)
        # Keep exactly what the agent receives, for review: the rendered prompts
        # and the tool declarations as published (descriptions substituted).
        write_text_atomic(config.run_dir / "system_prompt.md", system_prompt)
        write_text_atomic(config.run_dir / "user_prompt.md", user_message)
        write_json_atomic(config.run_dir / "tools.json", [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in toolkit.list_tools()
        ])  # fmt: skip
        logger.info(
            "planner %s starting (%d tools)", planner.name, len(toolkit.tool_names())
        )
        started = time.perf_counter()
        result = planner.solve(
            system_prompt=system_prompt,
            user_message=user_message,
            toolkit=toolkit,
            max_turns=max_turns,
        )
        elapsed = time.perf_counter() - started
        # The environment judges the final source on its own; the agent's
        # ``finish`` claim is recorded next to it, never in its place.
        final = toolkit.final_verdict()
        if final.geometry != "exact":
            logger.warning(
                "verdict used %s geometry (renderer %s); use --renderer playwright "
                "for verdicts comparable across machines",
                final.geometry,
                renderer.name,
            )
        record = RunRecord(
            task=spec.name,
            run_tag=config.run_tag,
            planner=planner.name,
            model=model,
            renderer=renderer.name,
            workspace=str(workspace.root),
            elapsed_s=round(elapsed, 2),
            agent_finish=result.finish_result,
            agent_error=result.error,
            verdict=final.to_dict(limit=50),
            revisions={
                "baseline": toolkit.baseline,
                "final": final.revision,
                "created": len(workspace.history) - revisions_before,
                "total": len(workspace.history),
            },
            tool_calls=dict(toolkit.tool_counts),
            planner_stats=result.stats,
            browser=renderer.browser_info,
        )
        write_run_record(config.run_dir / "result.json", record)
        return record
    finally:
        toolkit.close()
