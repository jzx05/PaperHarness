"""Replaying evidence against today's checks: the environment's word on a memory.

A repair holds when the check still finds an error in the source before it
and none in the source after it. Checks change, so a memory is verified
against the checks of the code that verifies it, never trusted from the run
it was learned in.

The replay measures each snapshot in the browser as a run does, and runs the
one check, with the context the caller supplies: the figure task passes the
frozen spec when the evidence kept it, so memory itself knows no task. It
has no frozen layout, so a check that reads one (the blueprint fidelity
warnings, the structure a layout implies) can fail to reproduce; such
evidence does not hold, and its memory stays a candidate.

A memory's level (``store.level``) is then counted from its evidence: a
repair's only if every replay holds; a family or task record's directly,
since each of its runs was passed by the gate when it ended.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from figo.canvas.checks import CHECKS, CheckContext, run_checks
from figo.canvas.render import Renderer
from figo.canvas.svg import SvgParseError, annotate_indices, parse_svg
from figo.memory.evidence import AFTER, BEFORE, Repair, load
from figo.memory.lifecycle import drop
from figo.memory.store import Memory, MemoryStore, level

#: The check context for one evidence folder and check: the task's own
#: (``FigureContext`` for a figure, with the frozen spec when the check needs it).
ContextFactory = Callable[[Path, str], CheckContext]


@dataclass(frozen=True)
class Replay:
    """One evidence folder, replayed."""

    evidence: str
    #: Errors of the check found in the source before and after the repair;
    #: ``None`` for a run, which is not replayed (the gate judged it whole
    #: when it ended).
    before: int | None = None
    after: int | None = None
    #: Why the replay could not run, if it could not.
    error: str | None = None

    @property
    def holds(self) -> bool:
        if self.error is not None:
            return False
        return self.before is None or (self.before > 0 and self.after == 0)


def replay(renderer: Renderer, folder: Path, context_for: ContextFactory) -> Replay:
    """Replay an evidence folder: a repair's two snapshots measured, and the
    check's errors counted in each."""
    repair = load(folder)
    if not isinstance(repair, Repair):
        return Replay(folder.name)
    if repair.check not in CHECKS:
        return Replay(folder.name, error=f"no check {repair.check!r} today")
    try:
        # A spec written in an older format fails this replay alone (pydantic's
        # errors are ValueErrors).
        context = context_for(folder, repair.check)
        before = _errors(renderer, folder / BEFORE, repair.check, context)
        after = _errors(renderer, folder / AFTER, repair.check, context)
    except ValueError as exc:
        return Replay(folder.name, error=str(exc))
    return Replay(folder.name, before, after)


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


def verify(
    store: MemoryStore,
    memory: Memory,
    renderer: Renderer,
    context_for: ContextFactory,
) -> list[Replay]:
    """Replay ``memory``'s evidence and count its level again; returns the replays."""
    replays = [
        replay(renderer, store.evidence_dir / e, context_for)
        for e in memory.evidence
    ]
    packs = [load(store.evidence_dir / e).pack for e in memory.evidence]
    status = level(packs, holds=all(r.holds for r in replays))
    if memory.status != status:
        memory.status = status
        store.save(memory)
    return replays


def prune(
    store: MemoryStore,
    memory: Memory,
    renderer: Renderer,
    context_for: ContextFactory,
) -> list[Replay]:
    """Replay ``memory``'s evidence and remove what no longer holds; returns
    the removed replays.

    A fix that no longer replays was learned under checks that have changed
    since; its key is remembered (``MemoryStore.reject``) so extracting its
    pack again does not bring it back. A memory left with no evidence is
    deleted; otherwise its level is counted from what remains.
    """
    failed = [r for r in verify(store, memory, renderer, context_for) if not r.holds]
    if not failed:
        return []
    store.reject([load(store.evidence_dir / r.evidence).key for r in failed])
    for r in failed:
        drop(store, memory, r.evidence)
    if memory.evidence:
        store.save(memory)
        verify(store, memory, renderer, context_for)
    else:
        store.delete(memory)
    return failed
