"""Evidence: what a memory record rests on, one folder each under ``evidence/``.

Two kinds, one shape: an :class:`Evidence` (the pack, when, the code and the
model) written as ``record.json`` beside its files.

- :class:`Repair`: one step of a run, from one measured revision to the
  next, after which a check's errors are gone (:func:`repairs`). Its files
  are the source before and after, their diff, and the frozen spec, so the
  step can be replayed with today's checks. Only steps worth learning from
  count: a local edit, not a tool that rewrites the figure (:data:`WHOLESALE`);
  the objects the error named still there afterwards; no new error.
- :class:`Run`: a draw session the gate passed (:func:`passed_run`). Its files
  are its tool calls, and the figure and layout it ended with. Nothing to
  replay: the gate judged the whole figure when the run ended.
"""

from __future__ import annotations

import difflib
import json
import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from figo.utils.io import write_json_atomic, write_text_atomic

#: Each evidence folder's record.
RECORD = "record.json"
#: A repair's files.
BEFORE, AFTER, DIFF, SPEC = "before.svg", "after.svg", "diff.patch", "figure_spec.json"
#: A run's files.
STEPS, FIGURE, LAYOUT = "steps.jsonl", "figure.svg", "layout.json"
#: Tools whose step replaces the figure rather than fixing part of it.
WHOLESALE = frozenset({"submit_layout", "restore_revision"})


if TYPE_CHECKING:
    from figo.figure.pack import Pack


@dataclass(frozen=True, kw_only=True)
class Evidence:
    """What every evidence records."""

    #: ``repair`` or ``run``: which class reads the record back.
    TYPE: ClassVar[str]
    pack: str
    #: When it happened (ISO 8601, local time).
    at: str
    #: The figo commit and the model of the draw session, so evidence from
    #: old code or another model can be told apart.
    code: str | None = None
    model: str | None = None

    @property
    def key(self) -> str:
        """Unique across packs; extraction skips what is already stored."""
        raise NotImplementedError

    @property
    def topic(self) -> str:
        """The folder name's first part."""
        raise NotImplementedError

    @property
    def size(self) -> int:
        """How much it changed; a smaller one shows its lesson more plainly."""
        return 0

    @property
    def when(self) -> int:
        """:attr:`at` as a number (``YYYYMMDDHHMMSS``) that orders by time."""
        return int(_stamp(self.at) or 0)

    @property
    def name(self) -> str:
        """The folder's name: the topic, then when (``text-overflow-20261121-
        125238``), so a listing groups by topic and sorts by time."""
        stamp = _stamp(self.at)
        when = f"{stamp[:8]}-{stamp[8:]}" if len(stamp) == 14 else "undated"
        return f"{self.topic}-{when}"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.TYPE, **asdict(self)}


@dataclass(frozen=True, kw_only=True)
class Repair(Evidence):
    """One step that cleared a check's errors."""

    TYPE = "repair"
    before: int
    after: int
    check: str
    #: The error messages the step cleared, as the gate wrote them.
    messages: tuple[str, ...]
    #: The objects those errors named.
    ids: tuple[str, ...]
    #: The tool that made the step (``edit`` for the agent's own file tools).
    tool: str | None
    #: Lines the step changed (:func:`repair_files` counts them).
    changed: int = 0

    @property
    def key(self) -> str:
        return f"{_safe(self.pack)}-r{self.before:03d}-r{self.after:03d}-{self.check}"

    @property
    def topic(self) -> str:
        return self.check.replace("_", "-")

    @property
    def size(self) -> int:
        return self.changed


@dataclass(frozen=True, kw_only=True)
class Run(Evidence):
    """A draw session the gate passed."""

    TYPE = "run"
    run_id: str

    @property
    def key(self) -> str:
        return f"{_safe(self.pack)}-{self.run_id}"

    @property
    def topic(self) -> str:
        return "run"


TYPES: dict[str, type[Evidence]] = {"repair": Repair, "run": Run}


# ---------------------------------------------------------------------------
# Finding evidence in a pack
# ---------------------------------------------------------------------------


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
        if any(len(after[c]) > len(before.get(c, ())) for c in after):
            continue
        scene = (
            history.read_json(new.index, "scene.json")
            if "scene.json" in new.files
            else {}
        )
        present = {obj["id"] for obj in scene.get("objects", []) if obj.get("id")}
        session = _session_at(pack, new.created_at)
        for check, items in before.items():
            ids = tuple(dict.fromkeys(i for item in items for i in item.get("ids", ())))
            if check in after or not set(ids) <= present:
                continue
            found.append(Repair(
                pack=pack.root.name, at=new.created_at, code=session.get("code"),
                model=session.get("model"), before=old.index, after=new.index,
                check=check, messages=tuple(dict.fromkeys(i["message"] for i in items)),
                ids=ids, tool=tool,
            ))  # fmt: skip
    return found


def passed_run(pack: Pack) -> Run | None:
    """The pack's last draw session, if the gate passed it."""
    draws = [s for s in pack.sessions if s.get("phase") == "draw"]
    if not draws or not draws[-1].get("gate_passed"):
        return None
    last = draws[-1]
    s = _stamp(last["run_id"])
    return Run(
        pack=pack.root.name, at=f"{s[:4]}-{s[4:6]}-{s[6:8]}T{s[8:10]}:{s[10:12]}:{s[12:]}",
        code=last.get("code"), model=last.get("model"), run_id=last["run_id"],
    )  # fmt: skip


def repair_files(pack: Pack, repair: Repair) -> tuple[Repair, dict[str, str]]:
    """``repair`` with its changed lines counted, and the files it is stored with."""
    history = pack.history
    old, new = history.get(repair.before), history.get(repair.after)
    before = history.read_bytes(old.index, old.source_name).decode("utf-8")
    after = history.read_bytes(new.index, new.source_name).decode("utf-8")
    diff = "".join(difflib.unified_diff(
        before.splitlines(keepends=True), after.splitlines(keepends=True),
        f"r{old.index:03d}/{old.source_name}", f"r{new.index:03d}/{new.source_name}",
    ))  # fmt: skip
    files = {BEFORE: before, AFTER: after, DIFF: diff}
    if pack.spec_path.is_file():
        files[SPEC] = pack.spec_path.read_text(encoding="utf-8")
    return replace(repair, changed=changed_lines(diff)), files


def run_files(pack: Pack, run: Run) -> dict[str, str]:
    """A run's files: its tool calls (the trace without pictures), and the
    figure and layout it ended with."""
    trace = pack.runs_dir / run.run_id / "trace.jsonl"
    calls = [json.loads(line) for line in _lines(trace)]
    steps = [
        json.dumps(
            {k: c.get(k) for k in ("tool", "arguments", "error")}, ensure_ascii=False
        )
        for c in calls
    ]
    files = {STEPS: "".join(f"{s}\n" for s in steps), FIGURE: pack.read_source()}
    if pack.layout_path.is_file():
        files[LAYOUT] = pack.layout_path.read_text(encoding="utf-8")
    return files


def changed_lines(diff: str) -> int:
    """Added and removed lines of a unified diff, its file headers left out."""
    return sum(
        line[:1] in "+-" and not line.startswith(("+++", "---"))
        for line in diff.splitlines()
    )


# ---------------------------------------------------------------------------
# Storing and reading evidence folders
# ---------------------------------------------------------------------------


def write(root: Path, evidence: Evidence, files: Mapping[str, str]) -> Path:
    """Store ``evidence`` with ``files`` in a new folder under ``root``, named
    :attr:`Evidence.name`, with ``-2``, ``-3``... when that is taken."""
    folder, n = root / evidence.name, 1
    while folder.exists():
        n += 1
        folder = root / f"{evidence.name}-{n}"
    for name, text in files.items():
        write_text_atomic(folder / name, text)
    write_json_atomic(folder / RECORD, evidence.to_dict())
    return folder


def load(folder: Path) -> Evidence:
    """The evidence a folder records."""
    data = json.loads((folder / RECORD).read_text(encoding="utf-8"))
    kind = TYPES[data.pop("type")]
    return kind(**{k: tuple(v) if isinstance(v, list) else v for k, v in data.items()})


def stored_keys(root: Path) -> set[str]:
    """The key of every evidence stored under ``root``."""
    folders = root.iterdir() if root.is_dir() else ()
    return {load(f).key for f in folders if (f / RECORD).is_file()}


# ---------------------------------------------------------------------------


def _errors(report: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """A report's errors by check."""
    found: dict[str, list[dict[str, Any]]] = {}
    for item in report.get("findings", []):
        if item["severity"] == "error":
            found.setdefault(item["check"], []).append(item)
    return found


def _session_at(pack: Pack, at: str) -> dict[str, Any]:
    """The draw session that was running at ``at``: the latest one started by
    then (run ids begin with their local start time); empty if none."""
    started = [
        s for s in pack.sessions
        if s.get("phase") == "draw" and _stamp(s.get("run_id", "")) <= _stamp(at)
    ]  # fmt: skip
    return max(started, key=lambda s: s["run_id"], default={})


def _stamp(text: str) -> str:
    """``YYYYMMDDHHMMSS`` from an ISO time or a run id (``20261121-124233-draw``)."""
    return re.sub(r"\D", "", text[:19])[:14]


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", name)


def _lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
