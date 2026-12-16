"""The showcase run as a scenario for the web tests' fake pi.

``figo web`` draws a run from the extension's progress snapshots
(pi/figo/progress.ts) and asks the blueprint question with the candidates'
pictures. This module lays out a small figure pack holding the run's real
candidates and writes the snapshots the run went through, so the page can
replay it without pi, a model, or the paper. Used by ``record.py`` (the
README's GIF) and ``tests/e2e_tests/test_readme_replay.py``.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

QUESTION = "Which blueprint should the figure follow?"
PROJECT = "copdt"
#: How many prompts ``scenario`` answers, one snapshot each (``"prompt:step-<n>"``).
STEPS = 5


def stage_pack(run: dict, assets: Path, home: Path) -> Path:
    """Lay out the run's figure pack under ``home`` as it stood mid-run (the
    candidates on disk, none listed yet); return the figure's folder.

    Only what the page reads is written: ``pack.json`` (the page lists the
    figure by it) and the candidates. No paper text.
    """
    project = home / "packs" / "paper" / PROJECT
    figure = project / "figures" / "fig-method"
    candidates = figure / "blueprint" / "candidates"
    candidates.mkdir(parents=True, exist_ok=True)
    for c in run["candidates"]:
        with Image.open(assets / c["image"]) as im:
            im.save(candidates / f"{c['name']}.png")
    (project / "project.json").write_text(
        json.dumps({"figures": [{"id": "fig-method", "title": "Method figure"}]}),
        encoding="utf-8",
    )
    _write_pack(figure, {"blueprint": {}, "sessions": [{"phase": "spec"}]})
    return figure


def finish_pack(run: dict, figure: Path) -> None:
    """Write the pack as the run left it: the candidates listed, the chosen
    one copied to ``blueprint.png``. The recorder calls it once the pick is
    made, so the page's side panel does not show the ending first."""
    chosen = next(c["name"] for c in run["candidates"] if c["chosen"])
    candidates = figure / "blueprint" / "candidates"
    (figure / "blueprint" / "blueprint.png").write_bytes(
        (candidates / f"{chosen}.png").read_bytes()
    )
    listed = [{"name": c["name"], "model": run["model"],
               "image": f"blueprint/candidates/{c['name']}.png",
               "screening": {"labels": c["labels"], "found": [""] * c["labels_found"]}}
              for c in run["candidates"]]  # fmt: skip
    _write_pack(figure, {
        "blueprint": {"chosen": chosen, "candidates": listed},
        "sessions": [{"phase": "spec"}, {"phase": "style"}],
        "result": {"status": "blueprint_ready", "blueprint": chosen},
    })  # fmt: skip


def _write_pack(figure: Path, meta: dict) -> None:
    (figure / "pack.json").write_text(json.dumps(meta), encoding="utf-8")


def _widget(snapshot: dict) -> dict:
    return {"type": "extension_ui_request", "id": "w-progress", "method": "setWidget",
            "widgetKey": "figo-progress", "widgetLines": [json.dumps(snapshot)]}  # fmt: skip


def _note(**data) -> dict:
    return {"type": "entry_appended",
            "entry": {"type": "custom", "customType": "figo-note", "data": data}}  # fmt: skip


def scenario(run: dict, figure: Path) -> dict:
    """The fake pi's records: the run's snapshots, one per prompt
    ``step-1`` … ``step-5``, then the question's answer and the result.
    Call :func:`finish_pack` before answering, so the page's refresh after
    the answer finds the pack as the run left it."""
    stages = run["stages"]
    names = [c["name"] for c in run["candidates"]]
    chosen = next(c["name"] for c in run["candidates"] if c["chosen"])
    # figo's recommendation (its screening order) comes first, as in the real
    # question; the user may pick another, as the showcase's user did.
    recommended = next(c["name"] for c in run["candidates"] if c["recommended"])
    order = [recommended] + [n for n in names if n != recommended]
    # Times the pack recorded: the spec and style sessions. The others were
    # not recorded, so their rows show none.
    took = {
        "spec": run["spec_minutes"] * 60_000,
        "style": run["style_minutes"] * 60_000,
    }

    def snapshot(current: str | None, drawn: int = 0, **fields) -> dict:
        at = stages.index(current) if current else len(stages)
        rows = [{"name": name,
                 "state": "done" if i < at else "current" if i == at else "pending",
                 "elapsed_ms": took.get(name) if i < at else None}
                for i, name in enumerate(stages)]  # fmt: skip
        drawing = None
        if current in ("blueprint", None) and drawn:
            drawing = {"what": "blueprint", "total": len(names), "models": [run["model"]],
                       "candidates": [
                           {"name": n, "model": run["model"], "direction": i + 1,
                            "state": "drawn", "image": f"blueprint/candidates/{n}.png"}
                           if i < drawn else
                           {"name": n, "model": run["model"], "direction": i + 1, "state": "drawing"}
                           for i, n in enumerate(names)]}  # fmt: skip
        done = sum(v for k, v in took.items() if stages.index(k) < at)
        return _widget({
            "v": 1, "pack": str(figure), "command": "figo-paper", "stages": rows,
            "step": "", "waiting": False, "stopping": False, "elapsed_ms": done,
            "cost_usd": 0, "drawing": drawing, "references": [], "chosen": None,
            **fields,
        })  # fmt: skip

    images = [str(figure / "blueprint" / "candidates" / f"{n}.png") for n in order]
    options = [f"{n}  (recommended)" if n == recommended else n for n in order]
    found = {c["name"]: f"{c['labels_found']}/{c['labels']}" for c in run["candidates"]}
    question = [
        _note(title=QUESTION,
              markdown=f"{len(names)} candidates were drawn by `{run['model']}` and read "
                       "back against the spec (labels found: "
                       + ", ".join(f"{n} {found[n]}" for n in names)
                       + f"). **{recommended}** is recommended."),
        _note(title="Candidates", images=images),
        {"type": "extension_ui_request", "id": "ui-blueprint", "method": "select",
         "title": QUESTION, "options": options},
    ]  # fmt: skip
    return {
        "start": [snapshot("prepare", step="reading the paper")],
        "prompt:step-1": [snapshot("spec", step="writing the brief")],
        "prompt:step-2": [snapshot("style", step="picking exemplar sets")],
        "prompt:step-3": [snapshot("blueprint", 1, step=f"drawing {len(names)} candidates")],
        "prompt:step-4": [snapshot("blueprint", 2, step=f"drawing {len(names)} candidates")],
        "prompt:step-5": [snapshot("blueprint", len(names), step="your pick", waiting=True),
                          *question],
        "answer": [
            snapshot(None, len(names), chosen=chosen, step="blueprint ready"),
            _note(title="Blueprint ready",
                  markdown=f"**{chosen}** is the blueprint. "
                           "This replays the pack's real results."),
            # The page lists the figures again when the agent settles.
            {"type": "agent_settled"},
        ],
    }  # fmt: skip
