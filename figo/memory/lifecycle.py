"""The memory lifecycle around the browser-free steps: extract and publish.

``candidate`` (drafted from evidence) → ``verified`` (its evidence replays
with today's checks, :mod:`.verify`) → ``published`` (a recipe is written and
agents may read it).
"""

from __future__ import annotations

from dataclasses import dataclass

from figo.memory.evidence import Repair, repairs, snapshot
from figo.memory.store import TODO, Memory, MemoryStore
from figo.pack import Pack

#: Example error messages a drafted "Applies when" section quotes.
EXAMPLES = 3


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


def _evidence_line(repair: Repair) -> str:
    return (
        f"- `{repair.id}`: {repair.pack} r{repair.before} → r{repair.after} "
        f"by `{repair.tool}`"
    )


@dataclass
class Extracted:
    """What one extraction added."""

    #: New evidence ids, per memory id.
    added: dict[str, list[str]]
    #: Repairs whose evidence was already stored.
    known: int


def extract(store: MemoryStore, pack: Pack) -> Extracted:
    """Store the evidence of ``pack``'s repairs, each under its check's memory.

    A check without a memory gets a drafted candidate; a check with one, in
    any state, gains the evidence, so repeats consolidate into one record.
    New evidence on a verified memory sends it back to ``candidate``: the
    claim now rests on evidence nobody has replayed.
    """
    added: dict[str, list[str]] = {}
    known = 0
    for repair in repairs(pack):
        if (store.evidence_dir / repair.id).is_dir():
            known += 1
            continue
        snapshot(pack, repair, store.evidence_dir)
        memory = store.for_check(repair.check) or _draft(repair)
        memory.evidence.append(repair.id)
        body = memory.body.rstrip()
        # The first line under the heading follows a blank line.
        gap = "\n\n" if body.endswith("## Evidence") else "\n"
        memory.body = body + gap + _evidence_line(repair) + "\n"
        if memory.status == "verified":
            memory.status = "candidate"
        store.save(memory)
        added.setdefault(memory.id, []).append(repair.id)
    return Extracted(added, known)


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
