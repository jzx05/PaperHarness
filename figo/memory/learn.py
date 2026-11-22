"""What a passed run teaches, merged into memory (RPent's auto-merge).

After the gate passes a pack's figure, the harness merges, unasked:

1. the repairs in its revisions, as evidence for the repair records;
2. the run itself, as evidence for its layout's family record and its
   paper's task record;
3. the drafts the agent wrote in its inbox (``inbox.drafts``): a record no
   one has written takes the draft; a written one keeps its text and the
   differing draft is archived for a person to weigh (``memory/archive/``),
   so one poor run cannot overwrite a good recipe;

then counts each touched record's level again (``verify``). A pack the gate
did not pass teaches nothing: only success is evidence. Evaluations read a
frozen copy and never learn, so runs with and without memory stay comparable.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from figo.canvas.render import Renderer
from figo.library.store import Library
from figo.memory.evidence import passed_run
from figo.memory.inbox import Draft, drafts
from figo.memory.keys import layout_of, paper_of
from figo.memory.lifecycle import add_run, blank, extract
from figo.memory.store import Kind, Memory, MemoryStore
from figo.memory.verify import verify
from figo.pack import Pack


@dataclass
class Learned:
    """What one pack added to memory."""

    #: Records that gained evidence or text.
    updated: list[str] = field(default_factory=list)
    #: Records whose written text differed from the agent's draft.
    archived: list[str] = field(default_factory=list)


def learn(
    store: MemoryStore, pack: Pack, renderer: Renderer, library: Library | None = None
) -> Learned:
    """Merge what ``pack``'s passed run teaches into ``store`` (see the module)."""
    learned = Learned()
    if passed_run(pack) is None:
        return learned
    keys: dict[Kind, str | None] = {
        "family": layout_of(pack, library),
        "task": paper_of(pack),
    }
    updated = list(extract(store, pack).added) + add_run(store, pack, keys)
    for draft in drafts(pack):
        key = draft.check if draft.kind == "repair" else keys[draft.kind]
        if key is None:
            continue
        memory = store.find(draft.kind, key) or blank(draft.kind, key)
        if memory.unwritten():
            _write(memory, draft)
            store.save(memory)
            updated.append(memory.id)
        elif _sections(memory) != draft.body.strip():
            store.archive(memory.id, draft.body)
            learned.archived.append(memory.id)
    learned.updated = sorted(set(updated))
    for memory_id in learned.updated:
        verify(store, store.get(memory_id), renderer)
    return learned


def _sections(memory: Memory) -> str:
    """The three sections agents read, as a draft writes them."""
    names = ("Applies when", "Does not apply", "Recipe")
    return "\n\n".join(f"## {n}\n\n{memory.section(n)}" for n in names)


def _write(memory: Memory, draft: Draft) -> None:
    """Give ``memory`` the draft's sections, keeping its evidence list."""
    evidence = (
        memory.body[memory.body.find("## Evidence") :]
        if "## Evidence" in memory.body
        else "## Evidence\n"
    )
    memory.body = draft.body.rstrip() + "\n\n" + evidence
