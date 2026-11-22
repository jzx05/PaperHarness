"""Replaying evidence against today's checks: the environment's word on a memory.

A repair holds when the check still finds an error in the source before it
and none in the source after it. Checks change, so a memory is verified
against the checks of the code that verifies it, never trusted from the run
it was learned in.

The replay measures each snapshot in the browser as a run does, and runs the
one check, with the frozen spec when the evidence kept it. It has no frozen
layout, so a check that reads one (the blueprint fidelity warnings, the
structure a layout implies) can fail to reproduce; such evidence does not
hold, and its memory stays a candidate.

A memory's level (``store.level``) is then counted from its evidence: a
repair's only if every replay holds; a family or task record's directly,
since each of its runs was passed by the gate when it ended.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from figo.canvas.checks import CHECKS, CheckContext, run_checks
from figo.canvas.render import Renderer
from figo.canvas.svg import SvgParseError, annotate_indices, parse_svg
from figo.figure.gate import SPEC_CHECKS, FigureContext
from figo.figure.spec import load_spec
from figo.memory.evidence import AFTER, BEFORE, SPEC, load, load_run
from figo.memory.lifecycle import drop
from figo.memory.store import Memory, MemoryStore, Status, level


@dataclass(frozen=True)
class Replay:
    """One evidence folder, replayed."""

    evidence: str
    #: Errors of the check found in the source before the repair.
    before: int
    #: Errors of the check found in the source after it.
    after: int
    #: Why the replay could not run, if it could not.
    error: str | None = None

    @property
    def holds(self) -> bool:
        return self.error is None and self.before > 0 and self.after == 0


def _errors(renderer: Renderer, svg: Path, check: str, context: CheckContext) -> int:
    source = svg.read_text(encoding="utf-8")
    try:
        annotated = annotate_indices(source)
    except SvgParseError as exc:
        raise ValueError(f"{svg.name} does not parse: {exc}") from exc
    output = renderer.render_svg(annotated, base_dir=svg.parent, rasterize=False)
    if output.error is not None:
        raise ValueError(f"{svg.name} does not render: {output.error}")
    report = run_checks(parse_svg(source, output.measured), [check], context)
    return sum(1 for f in report.findings if f.severity == "error")


def replay(renderer: Renderer, folder: Path) -> Replay:
    """Measure an evidence folder's two snapshots and count the check's errors."""
    repair = load(folder)
    if repair.check not in CHECKS:
        return Replay(folder.name, 0, 0, f"no check {repair.check!r} today")
    try:
        # Only the spec's own checks read it; a spec written in an older format
        # then fails this replay alone (pydantic's errors are ValueErrors).
        spec = (
            load_spec(folder / SPEC)
            if repair.check in SPEC_CHECKS and (folder / SPEC).is_file()
            else None
        )
        context = FigureContext(base_dir=folder, spec=spec)
        before = _errors(renderer, folder / BEFORE, repair.check, context)
        after = _errors(renderer, folder / AFTER, repair.check, context)
    except ValueError as exc:
        return Replay(folder.name, 0, 0, str(exc))
    return Replay(folder.name, before, after)


def verify(store: MemoryStore, memory: Memory, renderer: Renderer) -> list[Replay]:
    """Set ``memory``'s level from its evidence, replaying a repair's; returns
    the replays (none for runs)."""
    if memory.kind != "repair":
        packs = [load_run(store.evidence_dir / e).pack for e in memory.evidence]
        _settle(store, memory, level(packs, holds=True))
        return []
    replays = [replay(renderer, store.evidence_dir / e) for e in memory.evidence]
    packs = [load(store.evidence_dir / e).pack for e in memory.evidence]
    _settle(store, memory, level(packs, holds=all(r.holds for r in replays)))
    return replays


def _settle(store: MemoryStore, memory: Memory, status: Status) -> None:
    if memory.status != status:
        memory.status = status
        store.save(memory)


def prune(store: MemoryStore, memory: Memory, renderer: Renderer) -> list[Replay]:
    """Replay a repair's evidence and remove what no longer holds; returns
    the removed replays.

    A fix that no longer replays was learned under checks that have changed
    since; its key is remembered (``MemoryStore.reject``) so extracting its
    pack again does not bring it back. The memory's level is then counted from
    what remains; a memory left with no evidence is deleted.
    """
    replays = verify(store, memory, renderer)
    failed = [r for r in replays if not r.holds]
    if not failed:
        return []
    store.reject([load(store.evidence_dir / r.evidence).key for r in failed])
    for r in failed:
        drop(store, memory, r.evidence)
    if not memory.evidence:
        store.delete(memory)
        return failed
    verify(store, memory, renderer)
    return failed
