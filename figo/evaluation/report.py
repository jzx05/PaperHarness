"""A study's runs as report rows, totals, and a terminal table."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from figo.evaluation.batch import Study, figure_pack, judged_path
from figo.utils.io import read_json


@dataclass
class Row:
    """One run, as the report shows it. The agent's own claims are left out."""

    item: str
    status: str
    #: Gate classes that failed at the end.
    gate_failed: list[str]
    refusals: int
    review_rounds: int
    revisions: int
    agent_s: float
    wall_s: float | None
    cost_usd: float
    #: The judge's overall score (0-100, original = 0), if judged; for a
    #: reconstruction, how faithful the judge finds it (0-100).
    score: float | None = None
    #: A reconstruction's own measures (``figo.edit.reconstruct.gate.measures``).
    text_recall: float | None = None
    position: float | None = None
    crops: int | None = None
    crop_share: float | None = None
    #: The residual share when the gate first passed (the first residual
    #: round) and at the end, and how many rounds were sent back.
    residual_start: float | None = None
    residual_share: float | None = None
    residual_rounds: int | None = None


def _row(item_id: str, run: dict[str, Any], judged: dict[str, Any] | None) -> Row:
    pack = figure_pack(Path(run["pack"]))
    data = read_json(pack / "pack.json") if (pack / "pack.json").is_file() else {}
    fidelity = data.get("fidelity") or {}
    result = data.get("result") or {}
    sessions = data.get("sessions") or []
    classes = (result.get("verdict") or {}).get("classes", {})
    manifest = pack / ".figo" / "revisions.json"
    revisions = read_json(manifest)["revisions"] if manifest.is_file() else []
    residual = data.get("residual_rounds") or []
    score = None
    if judged is not None:
        score = (
            judged["score"]
            if "score" in judged
            else judged["results"]["figo"]["scores"].get("overall")
        )
    return Row(
        item=item_id,
        status=result.get("status") or _stopped_at(data, run),
        gate_failed=sorted(k for k, v in classes.items() if not v.get("passed")),
        refusals=sum(s.get("gate_refusals") or 0 for s in sessions),
        review_rounds=len((data.get("review") or {}).get("rounds", [])),
        revisions=len(revisions),
        agent_s=round(sum(s.get("elapsed_s") or 0 for s in sessions), 1),
        wall_s=run.get("wall_s"),
        cost_usd=round(sum(s.get("cost_usd") or 0 for s in sessions), 2),
        score=score,
        text_recall=fidelity.get("text_recall"),
        position=fidelity.get("position"),
        crops=fidelity.get("crops"),
        crop_share=fidelity.get("crop_share"),
        residual_start=residual[0]["share"] if residual else None,
        residual_share=fidelity.get("residual_share"),
        residual_rounds=sum(bool(r["regions"]) for r in residual) if residual else None,
    )


def _stopped_at(data: dict[str, Any], run: dict[str, Any]) -> str:
    """Where a run without a result stopped, from what its pack holds."""
    if not data:
        return f"no pack ({run.get('ended_by')})"
    phases = [s["phase"] for s in data.get("sessions") or []]
    stage = phases[-1] if phases else "before the spec session"
    return f"stopped after {stage} ({run.get('ended_by')})"


def report(study: Study, judge_model: str | None) -> list[Row]:
    """A row per run; with ``judge_model``, scores from its stored comparisons."""
    rows = []
    for item_id, run in study.manifest["runs"].items():
        path = judged_path(study, item_id, judge_model) if judge_model else None
        judged = read_json(path) if path is not None and path.is_file() else None
        rows.append(_row(item_id, run, judged))
    return rows


def summary(rows: Sequence[Row]) -> dict[str, Any]:
    """The study's totals: how many ran through and passed, and the means."""

    def mean(values: list[float]) -> float | None:
        return round(sum(values) / len(values), 2) if values else None

    scores = [r.score for r in rows if r.score is not None]
    return {
        "runs": len(rows),
        "passed": sum(r.status == "passed" for r in rows),
        "with_result": sum(
            not r.status.startswith(("stopped", "no pack")) for r in rows
        ),
        "mean_refusals": mean([r.refusals for r in rows]),
        "mean_agent_s": mean([r.agent_s for r in rows]),
        "mean_wall_s": mean([r.wall_s for r in rows if r.wall_s is not None]),
        "mean_cost_usd": mean([r.cost_usd for r in rows]),
        "judged": len(scores),
        "mean_score": mean(scores),
        **{
            f"mean_{name}": mean(
                [v for r in rows if (v := getattr(r, name)) is not None]
            )
            for name in (
                "text_recall",
                "position",
                "crops",
                "crop_share",
                "residual_start",
                "residual_share",
                "residual_rounds",
            )
        },
        "rows": [asdict(r) for r in rows],
    }


def table(rows: Sequence[Row]) -> str:
    """The rows as a plain-text table for the terminal."""
    head = ("item", "status", "gate failed", "refusals", "reviews", "revisions",
            "agent min", "wall min", "cost $", "score")  # fmt: skip
    # A reconstruction study adds its own measures.
    fidelity = any(r.text_recall is not None or r.crops is not None for r in rows)
    if fidelity:
        head += ("recall", "position", "crops", "crop %", "residual %")

    def measures(r: Row) -> tuple[str, ...]:
        if not fidelity:
            return ()
        share = lambda v: "-" if v is None else f"{v:.0%}"  # noqa: E731
        residual = (
            "-"
            if r.residual_share is None
            else (
                f"{r.residual_share:.1%}"
                if r.residual_start is None
                else f"{r.residual_start:.1%}->{r.residual_share:.1%}"
            )
        )
        return (share(r.text_recall), share(r.position),
                "-" if r.crops is None else str(r.crops), share(r.crop_share),
                residual)  # fmt: skip

    body = [
        (
            r.item,
            r.status,
            ",".join(r.gate_failed) or "-",
            str(r.refusals),
            str(r.review_rounds),
            str(r.revisions),
            f"{r.agent_s / 60:.0f}",
            "-" if r.wall_s is None else f"{r.wall_s / 60:.0f}",
            f"{r.cost_usd:.2f}",
            "-" if r.score is None else f"{r.score:.0f}",
            *measures(r),
        )
        for r in rows
    ]
    widths = [max(len(line[i]) for line in (head, *body)) for i in range(len(head))]
    return "\n".join(
        "  ".join(cell.ljust(w) for cell, w in zip(line, widths, strict=True))
        for line in (head, *body)
    )
