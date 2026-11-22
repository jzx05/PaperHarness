"""The memory lifecycle around the browser-free steps: extract and publish.

``candidate`` (drafted from evidence) → ``verified`` (its evidence replays
with today's checks, :mod:`.verify`) → ``published`` (a recipe is written and
agents may read it).
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass

from figo.memory.evidence import (
    DIFF,
    Repair,
    changed_lines,
    load,
    repairs,
    snapshot,
    step,
    stored_keys,
)
from figo.memory.store import TODO, Memory, MemoryStore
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


def memory_id(check: str) -> str:
    return "repair-" + check.replace("_", "-")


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
        id=memory_id(repair.check),
        check=repair.check,
        title=f"Fixing {repair.check}",
        body=body,
    )


def _evidence_line(name: str, repair: Repair) -> str:
    return (
        f"- `{name}`: {repair.pack} r{repair.before} → r{repair.after} "
        f"by `{repair.tool}`"
    )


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
    the worst one only if it ranks better (:func:`_rank`). New evidence on a
    verified memory sends it back to ``candidate``: the claim now rests on
    evidence nobody has replayed.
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
        memory = store.for_check(repair.check) or _draft(repair)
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
        memory.evidence.append(folder.name)
        body = memory.body.rstrip()
        # The first line under the heading follows a blank line.
        gap = "\n\n" if body.endswith("## Evidence") else "\n"
        memory.body = body + gap + _evidence_line(folder.name, repair) + "\n"
        if memory.status == "verified":
            memory.status = "candidate"
        store.save(memory)
        result.added.setdefault(memory.id, []).append(folder.name)
    return result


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


def publish(store: MemoryStore, memory_id: str) -> Memory:
    """Let agents read a verified memory whose sections are written.

    Raises:
        ValueError: If it is not verified, or a section is still a draft.
    """
    memory = store.get(memory_id)
    if memory.status != "verified":
        raise ValueError(
            f"{memory_id} is {memory.status}; run `figo memory verify` first"
        )
    if unwritten := memory.unwritten():
        raise ValueError(f"{memory_id}: write {', '.join(unwritten)} first")
    memory.status = "published"
    store.save(memory)
    return memory
