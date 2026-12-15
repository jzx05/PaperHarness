"""What the page shows from packs: projects, candidates, runs, files, report.

Read-only: the page never writes a pack (a run does, through pi and figo).
Every path the page asks for is resolved and checked against the folder it
must stay in, so ``..``, an absolute path, or a symlink cannot reach outside.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

#: A run's own folders and caches: shown by :func:`runs`, not in the tree.
HIDDEN = (".figo/runs", ".figo/cache")


class NotFound(Exception):
    """No such figure, run, or file inside the packs folder."""


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _inside(path: Path, root: Path) -> Path:
    """``path`` resolved, if it stays under ``root``; symlinks are followed
    first, so a link that points out is refused."""
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise NotFound(str(path))
    return resolved


def _state(meta: dict) -> str:
    status = (meta.get("result") or {}).get("status")
    if status:
        return status
    return "started" if meta.get("sessions") else "new"


def projects(root: Path) -> list[dict]:
    """Every paper project and its figures, the most recently changed first."""
    paper = root / "paper"
    found = []
    for project in paper.iterdir() if paper.is_dir() else ():
        figures_dir = project / "figures"
        if not figures_dir.is_dir():
            continue
        titles = {
            f.get("id"): f.get("title", "")
            for f in (_json(project / "project.json") or {}).get("figures", [])
        }
        figures = []
        for fig in sorted(figures_dir.iterdir()):
            meta_path = fig / "pack.json"
            meta = _json(meta_path)
            if not isinstance(meta, dict):
                continue
            blueprint = meta.get("blueprint") or {}
            figures.append({
                "id": f"{project.name}/{fig.name}",
                "path": str(fig),
                "title": titles.get(fig.name, fig.name),
                "state": _state(meta),
                "chosen": blueprint.get("chosen"),
                "cost": round(sum(s.get("cost_usd") or 0 for s in meta.get("sessions", [])), 4),
                "updated": meta_path.stat().st_mtime,
            })  # fmt: skip
        if figures:
            found.append({
                "id": project.name,
                "figures": figures,
                "updated": max(f["updated"] for f in figures),
            })  # fmt: skip
    return sorted(found, key=lambda p: p["updated"], reverse=True)


def figure_dir(root: Path, figure_id: str) -> Path:
    """The figure pack ``<project>/<figure>`` under ``root/paper``.

    Raises:
        NotFound: If it is not a figure pack inside the packs folder.
    """
    paper = root / "paper"
    parts = figure_id.split("/")
    if len(parts) != 2 or any(p in ("", ".", "..") for p in parts):
        raise NotFound(figure_id)
    fig = _inside(paper / parts[0] / "figures" / parts[1], paper)
    if not (fig / "pack.json").is_file():
        raise NotFound(figure_id)
    return fig


def candidates(fig: Path) -> dict:
    """The blueprint candidates and each direction's reference set, with
    pack-relative image paths for the file route."""
    meta = _json(fig / "pack.json") or {}
    blueprint = meta.get("blueprint") or {}
    chosen = blueprint.get("chosen")
    listed = [
        {
            "name": c["name"],
            "model": c.get("model", ""),
            "image": c.get("image"),
            "prompt": c.get("prompt"),
            "error": c.get("error"),
            "parent": c.get("parent"),
            "feedback": c.get("feedback"),
            "screening": c.get("screening"),
            "chosen": c["name"] == chosen,
        }
        for c in blueprint.get("candidates", [])
    ]
    references = []
    for record in _json(fig / "exemplars" / "exemplars.json") or []:
        if "ids" not in record:
            continue
        reference = record.get("reference")
        references.append({
            "direction": record.get("direction"),
            "structure": record.get("structure", ""),
            "ids": record["ids"],
            "images": [f"exemplars/{n}" for n in record.get("images", [])],
            "reference": f"exemplars/{reference}" if reference else None,
        })  # fmt: skip
    return {"candidates": listed, "chosen": chosen, "references": references}


def runs(fig: Path) -> list[dict]:
    """Every agent session of the pack, oldest first."""
    folder = fig / ".figo" / "runs"
    found = []
    for run_dir in sorted(folder.iterdir()) if folder.is_dir() else ():
        result = _json(run_dir / "result.json") or {}
        verdict = result.get("verdict") or {}
        found.append({
            "id": run_dir.name,
            "phase": result.get("phase") or run_dir.name.rsplit("-", 1)[-1],
            "passed": verdict.get("passed"),
            "elapsed_s": result.get("elapsed_s"),
            "tool_calls": result.get("tool_calls"),
            "error": result.get("agent_error"),
        })  # fmt: skip
    return found


def run(fig: Path, run_id: str) -> dict:
    """One session: its prompts, its tools, and every tool call it made
    (``trace.jsonl``, written by the toolkit as each call returns).

    Raises:
        NotFound: If there is no such run.
    """
    runs_dir = fig / ".figo" / "runs"
    run_dir = _inside(runs_dir / run_id, runs_dir)
    if not run_dir.is_dir() or run_dir == runs_dir.resolve():
        raise NotFound(run_id)
    calls = []
    trace = run_dir / "trace.jsonl"
    if trace.is_file():
        for line in trace.read_text(encoding="utf-8").splitlines():
            try:
                call = json.loads(line)
            except ValueError:
                continue
            calls.append({
                "tool": call.get("tool", ""),
                "arguments": call.get("arguments", {}),
                "error": call.get("error"),
                "elapsed_s": call.get("elapsed_s"),
                "revision": call.get("revision"),
                "time": call.get("time"),
            })  # fmt: skip
    tools = _json(run_dir / "tools.json") or []

    def text(name: str) -> str:
        path = run_dir / name
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    return {
        "id": run_dir.name,
        "result": _json(run_dir / "result.json") or {},
        "system_prompt": text("system_prompt.md"),
        "user_prompt": text("user_prompt.md"),
        "tools": [t.get("name", "") for t in tools if isinstance(t, dict)],
        "calls": calls,
    }


def tree(fig: Path) -> list[str]:
    """The pack's files, pack-relative, sorted; run records are left to :func:`runs`."""
    found = []
    for path in fig.rglob("*"):
        rel = path.relative_to(fig).as_posix()
        if any(rel == h or rel.startswith(h + "/") for h in HIDDEN):
            continue
        if path.is_file() and not path.is_symlink():
            found.append(rel)
    return sorted(found)


def safe_file(root: Path, rel: str) -> Path:
    """The file ``rel`` under ``root``.

    Raises:
        NotFound: If it is not a regular file inside ``root``.
    """
    if not rel or Path(rel).is_absolute():
        raise NotFound(rel)
    path = root / rel
    if path.is_symlink():
        raise NotFound(rel)
    resolved = _inside(path, root)
    if not resolved.is_file():
        raise NotFound(rel)
    return resolved


def report(fig: Path) -> str:
    path = fig / "report.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


#: Picture files a stage may show.
PICTURES = (".png", ".jpg", ".jpeg", ".webp")
#: How much of an idea the board shows while the paper is prepared.
IDEA_CHARS = 600


def figure_id(root: Path, pack: str) -> str | None:
    """``"<project>/<figure>"`` for a figure pack under ``root/paper`` that
    has its ``pack.json``; ``None`` for anything else (an edit or poster
    pack, a pack not written yet, a path outside the packs)."""
    if not pack:
        return None
    path = Path(pack)
    try:
        parts = path.resolve().relative_to((root / "paper").resolve()).parts
    except ValueError:
        return None
    if len(parts) != 3 or parts[1] != "figures" or not (path / "pack.json").is_file():
        return None
    return f"{parts[0]}/{parts[2]}"


def _pictures(folder: Path, *, by_time: bool = False) -> list[Path]:
    if not folder.is_dir():
        return []
    found = [
        p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in PICTURES
    ]
    return sorted(
        found, key=lambda p: (p.stat().st_mtime, p.name) if by_time else p.name
    )


def stage_assets(fig: Path, stage: str) -> dict[str, Any]:
    """What a run's stage has made so far, for the page's board: picture
    paths (absolute, for the packs-wide file route; the newest last) and a
    text when the stage makes words rather than pictures.

    ``prepare`` shows the paper's pages or its own figures, or the idea's
    first lines; ``spec`` the figures of other papers the agent opened and
    the brief; ``style`` the exemplar sets; ``references`` the picked ones;
    ``blueprint`` the candidates as drawn; ``deliver`` the chosen blueprint.
    """
    project = fig.parent.parent
    images: list[Path] = []
    text = None
    if stage == "prepare":
        extracted = project / "extracted"
        images = _pictures(extracted / "pages") or _pictures(extracted / "figures")
        if not images:
            idea = next(
                (
                    p
                    for p in sorted((project / "input").glob("*"))
                    if p.suffix in (".md", ".txt")
                ),
                None,
            )
            text = idea.read_text(encoding="utf-8")[:IDEA_CHARS] if idea else None
    elif stage == "spec":
        images = _pictures(fig / "notes" / "web", by_time=True)
        brief = fig / "notes" / "brief.md"
        text = brief.read_text(encoding="utf-8") if brief.is_file() else None
    elif stage == "style":
        images = [p for p in _pictures(fig / "exemplars") if p.name.startswith("set-")]
    elif stage == "references":
        records = _json(fig / "exemplars" / "exemplars.json") or []
        images = [fig / "exemplars" / r["reference"] for r in records
                  if isinstance(r, dict) and r.get("reference")]  # fmt: skip
    elif stage == "blueprint":
        images = _pictures(fig / "blueprint" / "candidates", by_time=True)
    elif stage == "deliver":
        images = [p for p in [fig / "blueprint" / "blueprint.png"] if p.is_file()]
    return {"images": [str(p) for p in images], "text": text}
