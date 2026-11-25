"""The fill phase as an agent session: running it with a planner."""

from __future__ import annotations

import time
from typing import Any

from figo.poster.pack import Run
from figo.poster.prompts import prompts
from figo.poster.toolkit import PHASE, PosterToolkit


def fill_session(run: Run, renderer: Any, *, events: Any = None) -> dict[str, Any]:
    """Run the fill phase on ``run``; its outcome, also kept in the session folder."""
    from figo.planner.base import build_planner
    from figo.planner.pi import PiPlanner
    from figo.tools.common import FILE_TOOLS
    from figo.utils.io import write_json_atomic, write_text_atomic

    folder = run.root / "sessions" / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    toolkit = PosterToolkit(
        run, renderer, consult=PiPlanner.consultant(),
        trace_path=folder / "trace.jsonl", events=events,
    )  # fmt: skip
    agent = build_planner(cwd=run.root, run_dir=folder, phase=PHASE)
    if agent.hooked_file_tools:
        toolkit.remove_tools(FILE_TOOLS)
    system, user = prompts(run)
    write_text_atomic(folder / "system_prompt.md", system)
    write_text_atomic(folder / "user_prompt.md", user)
    started = time.perf_counter()
    result = agent.solve(system_prompt=system, user_message=user, toolkit=toolkit,
                         events=events)  # fmt: skip
    final = toolkit.final_verdict()
    outcome = {
        "run": str(run.root),
        "passed": final.passed,
        "findings": [f["message"] for f in final.findings],
        "rounds": toolkit.rounds,
        "gate_refusals": toolkit.gate_refusals,
        "faithfulness": toolkit.faithfulness.rounds(),
        "agent_finish": result.finish_result,
        "agent_error": result.error,
        "elapsed_s": round(time.perf_counter() - started, 1),
        "tool_calls": dict(toolkit.tool_counts),
        "planner_stats": result.stats,
    }
    write_json_atomic(folder / "result.json", outcome)
    return outcome
