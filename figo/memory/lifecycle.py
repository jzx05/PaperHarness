"""Evidence into records, without a browser.

Every kind of evidence goes through :func:`remember`: find or start the
record it backs, make room when the record is full, store the evidence, and
save. :func:`extract` feeds it a pack's repairs, :func:`add_run` a passed run.
A record's level is then counted by :mod:`.verify`.
"""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from figo.memory.evidence import (
    Evidence,
    load,
    passed_run,
    repair_files,
    repairs,
    run_files,
    stored_keys,
    write,
)
from figo.memory.store import Kind, Memory, MemoryStore, memory_id

#: Most evidence one record keeps. Each repair is replayed by every verify
#: and is about 80 KB in git; ten show a lesson's variety, more repeat it.
MAX_EVIDENCE = 10
#: A step that changed more lines than this is not stored: it fixed several
#: things at once (often the first pass after a layout), so it cannot show
#: how to fix one.
MAX_CHANGED_LINES = 80
#: Error messages a new repair record's "Applies when" quotes.
EXAMPLES = 3


if TYPE_CHECKING:
    from figo.figure.pack import Pack


def remember(
    store: MemoryStore, memory: Memory, evidence: Evidence, files: Mapping[str, str]
) -> str | None:
    """Store ``evidence`` with ``files`` under ``memory`` and save it; returns
    the evidence folder's name.

    A full record (:data:`MAX_EVIDENCE`) takes it only in place of its worst
    evidence, and only if it ranks better (:func:`_rank`); otherwise nothing
    changes and this returns ``None``.
    """
    if len(memory.evidence) >= MAX_EVIDENCE:
        kept = {name: load(store.evidence_dir / name) for name in memory.evidence}
        packs = [e.pack for e in kept.values()]
        worst = max(kept, key=lambda name: _rank(kept[name], packs))
        if _rank(evidence, [*packs, evidence.pack]) >= _rank(kept[worst], packs):
            return None
        drop(store, memory, worst)
    folder = write(store.evidence_dir, evidence, files)
    memory.evidence.append(folder.name)
    store.save(memory)
    return folder.name


def drop(store: MemoryStore, memory: Memory, name: str) -> None:
    """Remove evidence ``name`` from ``memory`` and its folder from the store
    (the caller saves ``memory``)."""
    memory.evidence.remove(name)
    shutil.rmtree(store.evidence_dir / name, ignore_errors=True)


def _rank(evidence: Evidence, packs: list[str]) -> tuple[int, int, int]:
    """Lower is better: first a pack the record has least evidence from
    (``packs`` counts each once per evidence), so lessons from different runs
    win; then a smaller change, which shows the lesson more plainly; then the
    newer, made by today's code."""
    return packs.count(evidence.pack), evidence.size, -evidence.when


@dataclass
class Extracted:
    """What one extraction added."""

    #: New evidence folders, per memory id.
    added: dict[str, list[str]] = field(default_factory=dict)
    #: Repairs whose evidence was already stored.
    known: int = 0
    #: Repairs not stored: rejected before, too large, or no better than a
    #: full record's.
    skipped: int = 0


def extract(store: MemoryStore, pack: Pack) -> Extracted:
    """Store ``pack``'s repairs, each under its check's record, so repeats
    consolidate into one record per check."""
    result = Extracted()
    stored, rejected = stored_keys(store.evidence_dir), store.rejected()
    for found in repairs(pack):
        if found.key in stored:
            result.known += 1
            continue
        repair, files = repair_files(pack, found)
        memory = store.find("repair", repair.check) or Memory.new(
            "repair", repair.check, applies_when=_applies(repair.check, repair.messages)
        )
        name = (
            remember(store, memory, repair, files)
            if repair.key not in rejected and repair.size <= MAX_CHANGED_LINES
            else None
        )
        if name is None:
            result.skipped += 1
            continue
        stored.add(repair.key)
        result.added.setdefault(memory.id, []).append(name)
    return result


def add_run(
    store: MemoryStore, pack: Pack, keys: Mapping[Kind, str | None]
) -> list[str]:
    """Store ``pack``'s passed draw session under the record of each
    ``kind: key`` (``family``: the layout, ``task``: the paper); returns the
    ids it was stored under. A run already stored, or a pack whose last draw
    session did not pass, adds nothing. Each record keeps its own copy, so
    dropping it from one never takes it from another."""
    run = passed_run(pack)
    if run is None or run.key in stored_keys(store.evidence_dir):
        return []
    files = run_files(pack, run)
    added = []
    for kind, key in keys.items():
        if key is None:
            continue
        memory = store.find(kind, key) or Memory.new(kind, key)
        if remember(store, memory, run, files):
            added.append(memory_id(kind, key))
    return added


def _applies(check: str, messages: tuple[str, ...]) -> str:
    """A new repair record's "Applies when": the check, with examples."""
    examples = "\n".join(f"- {m}" for m in messages[:EXAMPLES])
    return f"The gate reports `{check}` errors, such as:\n\n{examples}"
