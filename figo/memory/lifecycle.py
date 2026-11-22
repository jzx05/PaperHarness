"""Evidence into records, without a browser: repairs mined from a pack's
revisions, and passed runs, each added to the record it backs.

A record's confidence is set by :mod:`.verify`, which replays what it can.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass

from figo.memory.evidence import (
    DIFF,
    Repair,
    changed_lines,
    load,
    passed_run,
    repairs,
    snapshot,
    snapshot_run,
    step,
    stored_keys,
)
from figo.memory.store import TODO, Kind, Memory, MemoryStore, memory_id
from figo.pack import Pack

#: Example error messages a drafted "Applies when" section quotes.
EXAMPLES = 3
#: Most evidence one memory keeps. Each is replayed by every verify and is
#: about 80 KB in git; ten fixes of one check show its variety, more repeat it.
MAX_EVIDENCE = 10
#: A step that changed more lines than this is not stored: it fixed several
#: things at once (often the first pass after a layout), so it cannot show
#: how to fix one.
MAX_CHANGED_LINES = 80


def _draft(repair: Repair) -> Memory:
    examples = "\n".join(f"- {m}" for m in repair.messages[:EXAMPLES])
    body = f"""## Applies when

The gate reports `{repair.check}` errors, such as:

{examples}

## Does not apply

{TODO}: cases where this recipe would be wrong.

## Recipe

{TODO}: the fix as steps on the objects the finding names. Rebind to those
objects; never copy coordinates from the evidence.

## Evidence
"""
    return Memory(
        id=memory_id("repair", repair.check),
        kind="repair",
        key=repair.check,
        title=f"Fixing {repair.check}",
        body=body,
    )


def blank(kind: Kind, key: str) -> Memory:
    """A record about ``key`` whose sections nobody has written yet."""
    body = "".join(
        f"## {name}\n\n{TODO}\n\n"
        for name in ("Applies when", "Does not apply", "Recipe")
    )
    return Memory(
        id=memory_id(kind, key), kind=kind, key=key,
        title=f"Drawing {key}" if kind == "family" else f"The figure of {key}",
        body=body + "## Evidence\n",
    )  # fmt: skip


def add_evidence(memory: Memory, name: str, line: str) -> None:
    """List evidence folder ``name`` on ``memory``, described by ``line``."""
    memory.evidence.append(name)
    body = memory.body.rstrip()
    # The first line under the heading follows a blank line.
    gap = "\n\n" if body.endswith("## Evidence") else "\n"
    memory.body = body + gap + f"- `{name}`: {line}\n"


def _evidence_line(repair: Repair) -> str:
    return f"{repair.pack} r{repair.before} → r{repair.after} by `{repair.tool}`"


@dataclass
class Extracted:
    """What one extraction added."""

    #: New evidence ids, per memory id.
    added: dict[str, list[str]]
    #: Repairs whose evidence was already stored.
    known: int
    #: Repairs not stored: too large a step, or no better than a full memory's.
    skipped: int = 0


def extract(store: MemoryStore, pack: Pack) -> Extracted:
    """Store the evidence of ``pack``'s repairs, each under its check's memory.

    A check without a memory gets a drafted candidate; a check with one, in
    any state, gains the evidence, so repeats consolidate into one record.
    A memory keeps at most :data:`MAX_EVIDENCE`; a new repair then replaces
    the worst one only if it ranks better (:func:`_rank`).
    """
    result = Extracted({}, 0)
    stored = stored_keys(store.evidence_dir)
    rejected = store.rejected()
    for repair in repairs(pack):
        if repair.key in stored:
            result.known += 1
            continue
        if repair.key in rejected:
            result.skipped += 1
            continue
        change = step(pack, repair)
        if change.size > MAX_CHANGED_LINES:
            result.skipped += 1
            continue
        memory = store.find("repair", repair.check) or _draft(repair)
        if len(memory.evidence) >= MAX_EVIDENCE:
            kept = {e: _stored(store, e) for e in memory.evidence}
            packs = [pack_name for pack_name, _ in kept.values()]
            worst = max(kept, key=lambda e: _rank(kept[e], packs))
            if _rank((repair.pack, change.size), [*packs, repair.pack]) >= _rank(
                kept[worst], packs
            ):
                result.skipped += 1
                continue
            drop(store, memory, worst)
        folder = snapshot(pack, repair, change, store.evidence_dir)
        stored.add(repair.key)
        add_evidence(memory, folder.name, _evidence_line(repair))
        store.save(memory)
        result.added.setdefault(memory.id, []).append(folder.name)
    return result


def add_run(store: MemoryStore, pack: Pack, keys: dict[Kind, str | None]) -> list[str]:
    """Add ``pack``'s passed draw session as evidence to the record of each
    ``kind: key`` (``family``: the layout, ``task``: the paper), creating
    blank records; returns the ids it added to. A run already stored, or a
    pack whose last draw session did not pass, adds nothing.

    Each record gets its own copy, so dropping evidence from one never takes
    it from another. A full record drops its oldest run first.
    """
    run = passed_run(pack)
    if run is None or run.key in stored_keys(store.evidence_dir):
        return []
    added = []
    for kind, key in keys.items():
        if key is None:
            continue
        memory = store.find(kind, key) or blank(kind, key)
        if len(memory.evidence) >= MAX_EVIDENCE:
            drop(store, memory, memory.evidence[0])
        folder = snapshot_run(pack, run, store.evidence_dir)
        add_evidence(memory, folder.name, f"{run.pack} {run.run_id} ({run.model})")
        store.save(memory)
        added.append(memory.id)
    return added


def _stored(store: MemoryStore, evidence_id: str) -> tuple[str, int]:
    """A stored evidence's pack and size (changed lines)."""
    folder = store.evidence_dir / evidence_id
    return load(folder).pack, changed_lines((folder / DIFF).read_text(encoding="utf-8"))


def _rank(evidence: tuple[str, int], packs: list[str]) -> tuple[int, int]:
    """Lower is better: first a pack the memory has least evidence from
    (``packs`` counts each once per evidence, this one included), so fixes from
    different runs win; then a smaller diff, which shows the fix more plainly."""
    pack_name, size = evidence
    return packs.count(pack_name), size


def drop(store: MemoryStore, memory: Memory, evidence_id: str) -> None:
    """Remove one evidence from ``memory`` and its folder from the store."""
    memory.evidence.remove(evidence_id)
    memory.body = "".join(
        line
        for line in memory.body.splitlines(keepends=True)
        if not line.startswith(f"- `{evidence_id}`")
    )
    shutil.rmtree(store.evidence_dir / evidence_id, ignore_errors=True)
