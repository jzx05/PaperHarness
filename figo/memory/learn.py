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
from typing import TYPE_CHECKING

from figo.canvas.render import Renderer
from figo.library.store import Library
from figo.memory.evidence import passed_run
from figo.memory.inbox import drafts
from figo.memory.keys import layout_of, paper_of
from figo.memory.lifecycle import add_run, extract
from figo.memory.store import Kind, Memory, MemoryStore
from figo.memory.verify import ContextFactory, verify

if TYPE_CHECKING:
    from figo.figure.pack import Pack


@dataclass
class Learned:
    """What one pack added to memory."""

    #: Records that gained evidence or text.
    updated: list[str] = field(default_factory=list)
    #: Records whose written text differed from the agent's draft.
    archived: list[str] = field(default_factory=list)


def learn(
    store: MemoryStore,
    pack: Pack,
    renderer: Renderer,
    library: Library | None = None,
    *,
    context_for: ContextFactory,
) -> Learned:
    """Merge what ``pack``'s passed run teaches into ``store`` (see the module)."""
    learned = Learned()
    if passed_run(pack) is None:
        return learned
    keys: dict[Kind, str | None] = {
        "family": layout_of(pack, library),
        "task": paper_of(pack),
    }
    updated = [*extract(store, pack).added, *add_run(store, pack, keys)]
    for draft in drafts(pack, keys):
        memory = store.find(draft.kind, draft.key) or Memory.new(draft.kind, draft.key)
        if memory.unwritten():
            memory.sections = draft.sections
            store.save(memory)
            updated.append(memory.id)
        elif memory.sections != draft.sections:
            store.archive(memory.id, draft.text)
            learned.archived.append(memory.id)
    learned.updated = sorted(set(updated))
    for memory_id in learned.updated:
        verify(store, store.get(memory_id), renderer, context_for)
    return learned
