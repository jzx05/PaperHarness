"""Repairs mined from a pack's revisions, and their evidence snapshots.

A repair is one step of a run, from one measured revision to the next, after
which a check's errors are gone. Only steps worth learning from count:

- the step is a local edit, not a tool that rewrites the whole figure
  (:data:`WHOLESALE`): compiling a layout clears every coverage error at once
  and teaches nothing about fixing one;
- the objects the error named are still in the scene afterwards, so the
  error was fixed, not deleted away;
- the step brought in no new error, so the evidence shows a clean fix.

The evidence of a repair is a folder holding the source before and after,
their unified diff, the frozen spec (some checks read it), and
``repair.json``: the pack, the revisions, the tool, and the error messages.
"""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from figo.pack import Pack
from figo.utils.io import write_json_atomic, write_text_atomic

#: Tools whose step replaces the figure rather than fixing part of it.
WHOLESALE = frozenset({"submit_layout", "restore_revision"})
BEFORE = "before.svg"
AFTER = "after.svg"
DIFF = "diff.patch"
SPEC = "figure_spec.json"
RECORD = "repair.json"


@dataclass(frozen=True)
class Repair:
    """One step that cleared a check's errors."""

    pack: str
    before: int
    after: int
    check: str
    #: The error messages the step cleared, as the gate wrote them.
    messages: tuple[str, ...]
    #: The objects those errors named.
    ids: tuple[str, ...]
    #: The tool that made the step (``edit`` for the agent's own file tools).
    tool: str | None
    #: When the fixed revision was made (ISO 8601, local time with offset).
    at: str = ""
    #: The figo commit and the model of the draw session that made the fix,
    #: so evidence from old code or another model can be told apart.
    code: str | None = None
    model: str | None = None

    @property
    def key(self) -> str:
        """Unique across packs: the pack, the step, and the check."""
        name = re.sub(r"[^A-Za-z0-9_.-]+", "-", self.pack)
        return f"{name}-r{self.before:03d}-r{self.after:03d}-{self.check}"

    @property
    def name(self) -> str:
        """The evidence folder's name: the check, then when it was fixed
        (``text-overflow-20261121-224301``), so a listing groups by memory
        and sorts by time. Not unique on its own: see :func:`snapshot`."""
        stamp = re.sub(r"\D", "", self.at[:19])
        when = f"{stamp[:8]}-{stamp[8:14]}" if len(stamp) >= 14 else "undated"
        return f"{self.check.replace('_', '-')}-{when}"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _errors(report: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """A report's errors by check."""
    found: dict[str, list[dict[str, Any]]] = {}
    for item in report.get("findings", []):
        if item["severity"] == "error":
            found.setdefault(item["check"], []).append(item)
    return found


def repairs(pack: Pack) -> list[Repair]:
    """The repairs in ``pack``'s revisions, in order."""
    history = pack.history
    measured = [r for r in history.all() if "report.json" in r.files]
    found = []
    for old, new in zip(measured, measured[1:], strict=False):
        tool = (new.command or {}).get("tool") or new.action
        if tool in WHOLESALE:
            continue
        before = _errors(history.read_json(old.index, "report.json"))
        after = _errors(history.read_json(new.index, "report.json"))
        # A step that added an error of a check it did not fix is not clean.
        if any(check not in before for check in after) or any(
            len(after[check]) > len(before[check]) for check in after
        ):
            continue
        scene = (
            history.read_json(new.index, "scene.json")
            if "scene.json" in new.files
            else {}
        )
        present = {obj["id"] for obj in scene.get("objects", []) if obj.get("id")}
        for check, items in before.items():
            if check in after:
                continue
            ids = tuple(dict.fromkeys(i for item in items for i in item.get("ids", ())))
            if not set(ids) <= present:
                continue
            messages = tuple(dict.fromkeys(item["message"] for item in items))
            session = _session_at(pack, new.created_at)
            found.append(
                Repair(
                    pack.root.name, old.index, new.index, check, messages, ids, tool,
                    new.created_at, session.get("code"), session.get("model"),
                )
            )  # fmt: skip
    return found


@dataclass(frozen=True)
class Step:
    """The sources on both sides of a repair, and their unified diff."""

    before: str
    after: str
    diff: str

    @property
    def size(self) -> int:
        """Lines the step changed: the diff's added and removed lines."""
        return changed_lines(self.diff)


def changed_lines(diff: str) -> int:
    """Added and removed lines of a unified diff, its file headers left out."""
    return sum(
        1
        for line in diff.splitlines()
        if line[:1] in "+-" and not line.startswith(("+++", "---"))
    )


def _stamp(text: str) -> str:
    """``YYYYMMDDHHMMSS`` from an ISO time or a run id (``20261121-124233-draw``)."""
    return re.sub(r"\D", "", text[:19])[:14]


def _session_at(pack: Pack, at: str) -> dict[str, Any]:
    """The draw session that was running at ``at``: the latest one started by
    then (run ids begin with their local start time); empty if none."""
    started = [
        s for s in pack.sessions
        if s.get("phase") == "draw" and _stamp(s.get("run_id", "")) <= _stamp(at)
    ]  # fmt: skip
    return max(started, key=lambda s: s["run_id"], default={})


def step(pack: Pack, repair: Repair) -> Step:
    """``repair``'s sources from ``pack``'s history."""
    history = pack.history
    old, new = history.get(repair.before), history.get(repair.after)
    before = history.read_bytes(old.index, old.source_name).decode("utf-8")
    after = history.read_bytes(new.index, new.source_name).decode("utf-8")
    diff = difflib.unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        f"r{repair.before:03d}/{old.source_name}",
        f"r{repair.after:03d}/{new.source_name}",
    )
    return Step(before, after, "".join(diff))


def snapshot(pack: Pack, repair: Repair, change: Step, root: Path) -> Path:
    """Write ``repair``'s evidence under ``root``; returns its folder, named
    :attr:`Repair.name`, with ``-2``, ``-3``... when another fix of the same
    check was made in the same second."""
    folder, n = root / repair.name, 1
    while folder.exists():
        n += 1
        folder = root / f"{repair.name}-{n}"
    write_text_atomic(folder / BEFORE, change.before)
    write_text_atomic(folder / AFTER, change.after)
    write_text_atomic(folder / DIFF, change.diff)
    if pack.spec_path.is_file():
        write_text_atomic(folder / SPEC, pack.spec_path.read_text(encoding="utf-8"))
    write_json_atomic(folder / RECORD, repair.to_dict())
    return folder


def stored_keys(root: Path) -> set[str]:
    """The key of every evidence folder under ``root``, repairs and runs."""
    if not root.is_dir():
        return set()
    keys = set()
    for folder in root.iterdir():
        if (folder / RECORD).is_file():
            keys.add(load(folder).key)
        elif (folder / RUN).is_file():
            keys.add(load_run(folder).key)
    return keys


# ---------------------------------------------------------------------------
# Runs: the evidence of family and task memories
# ---------------------------------------------------------------------------

#: A run's record, its tool calls, and the figure and layout it ended with.
RUN, STEPS, LAYOUT, FIGURE = "run.json", "steps.jsonl", "layout.json", "figure.svg"


@dataclass(frozen=True)
class Run:
    """A draw session the gate passed: what a family or task memory rests on.

    Nothing to replay here, unlike a repair: the gate already judged the whole
    figure when the run ended, and that verdict is the evidence.
    """

    pack: str
    run_id: str
    #: When the session started (ISO 8601, local time).
    at: str
    code: str | None = None
    model: str | None = None

    @property
    def key(self) -> str:
        return f"{self.pack}-{self.run_id}"

    @property
    def name(self) -> str:
        """The evidence folder's name: ``run-20261121-124233``."""
        return f"run-{self.run_id.removesuffix('-draw')}"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def passed_run(pack: Pack) -> Run | None:
    """The pack's last draw session, if the gate passed it."""
    draws = [s for s in pack.sessions if s.get("phase") == "draw"]
    if not draws or not draws[-1].get("gate_passed"):
        return None
    last = draws[-1]
    stamp = _stamp(last["run_id"])
    at = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}T{stamp[8:10]}:{stamp[10:12]}:{stamp[12:14]}"
    return Run(pack.root.name, last["run_id"], at, last.get("code"), last.get("model"))


def snapshot_run(pack: Pack, run: Run, root: Path) -> Path:
    """Write ``run``'s evidence under ``root``: its record, its tool calls
    (the trace without pictures), and the figure and layout it ended with."""
    folder, n = root / run.name, 1
    while folder.exists():
        n += 1
        folder = root / f"{run.name}-{n}"
    trace = pack.runs_dir / run.run_id / "trace.jsonl"
    steps = []
    if trace.is_file():
        for line in trace.read_text(encoding="utf-8").splitlines():
            call = json.loads(line)
            steps.append(json.dumps(
                {k: call.get(k) for k in ("tool", "arguments", "error")},
                ensure_ascii=False,
            ))  # fmt: skip
    write_text_atomic(folder / STEPS, "\n".join(steps) + "\n")
    write_text_atomic(folder / FIGURE, pack.read_source())
    if pack.layout_path.is_file():
        write_text_atomic(folder / LAYOUT, pack.layout_path.read_text(encoding="utf-8"))
    write_json_atomic(folder / RUN, run.to_dict())
    return folder


def load_run(folder: Path) -> Run:
    """The run an evidence folder records."""
    return Run(**json.loads((folder / RUN).read_text(encoding="utf-8")))


def load(folder: Path) -> Repair:
    """The repair an evidence folder records."""
    data = json.loads((folder / RECORD).read_text(encoding="utf-8"))
    return Repair(
        **{**data, "messages": tuple(data["messages"]), "ids": tuple(data["ids"])}
    )
