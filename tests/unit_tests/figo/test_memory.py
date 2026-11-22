"""Memory: what passed runs taught, replayed and counted, read by later runs."""

from __future__ import annotations

import re

import pytest

from figo.memory import lifecycle
from figo.memory.evidence import load, repairs
from figo.memory.learn import learn
from figo.memory.lifecycle import extract
from figo.memory.store import TODO, Memory, MemoryStore, level
from figo.memory.tools import MemoryTools, memory_section, select
from figo.memory.verify import prune, verify
from tests.unit_tests.helpers import GOOD, node, svg_doc

#: GOOD with the edge stopping 40 units short of node-b.
SHORT = GOOD.replace("L 390 115", "L 350 115")
#: GOOD without its edge.
NO_EDGE = svg_doc(
    node("node-a", 10, 10, 160, 210, "Encoder")
    + node("node-b", 390, 10, 160, 210, "Decoder"),
    width=560,
    height=230,
)


def _fixed(figure_toolkit, before: str, after: str):
    """A pack whose baseline holds ``before`` and whose next edit holds ``after``."""
    toolkit = figure_toolkit(before)
    toolkit.pack.write_source(after)
    toolkit.after_edit(toolkit.pack.source_path)
    return toolkit


def _written(memory: Memory) -> Memory:
    memory.body = memory.body.replace(
        f"{TODO}: cases where this recipe would be wrong.", "A deliberate gap."
    ).replace(TODO, "Move the path's end onto the frame the finding names.", 1)
    return memory


def test_a_fixed_error_becomes_evidence_that_replays(
    figure_toolkit, renderer, tmp_path
) -> None:
    toolkit = _fixed(figure_toolkit, SHORT, GOOD)
    store = MemoryStore(tmp_path / "memory")
    result = extract(store, toolkit.pack)
    assert list(result.added) == ["repair-edge-anchors"]
    memory = store.get("repair-edge-anchors")
    assert memory.kind == "repair" and memory.key == "edge_anchors"
    # Named for the check, then when it was fixed.
    assert re.fullmatch(r"edge-anchors-\d{8}-\d{6}", memory.evidence[0])
    assert "ends 40 units away from node-b" in memory.section("Applies when")
    # Extracting again stores nothing twice.
    assert extract(store, toolkit.pack).known == 1
    # The environment replays it: the error is found before and gone after.
    replays = verify(store, memory, renderer)
    assert [(r.before, r.after, r.holds) for r in replays] == [(1, 0, True)]
    # One fix is too little to trust, and a drafted recipe is never read.
    assert store.get(memory.id).status == "candidate" and not memory.readable


def test_a_level_counts_evidence_and_the_packs_it_came_from() -> None:
    assert level(["a"], holds=True) == "candidate"
    assert level(["a", "a"], holds=True) == "probable"
    assert level(["a", "a", "a"], holds=True) == "probable"  # one pack only
    assert level(["a", "a", "b"], holds=True) == "verified"
    assert level(["a", "b", "c"], holds=False) == "candidate"


def _padded(lines: int) -> str:
    """GOOD with ``lines`` comment lines added: a fix that changed more."""
    return GOOD.replace("</svg>", "\n<!-- note -->" * lines + "\n</svg>")


def test_a_memory_keeps_its_plainest_evidence(
    figure_toolkit, tmp_path, monkeypatch
) -> None:
    store = MemoryStore(tmp_path / "memory")
    # A step that changed many lines fixed more than one thing: not stored.
    big = _fixed(figure_toolkit, SHORT, _padded(lifecycle.MAX_CHANGED_LINES))
    assert extract(store, big.pack).skipped == 1 and store.all() == []
    # A full memory trades its worst evidence only for a better one.
    monkeypatch.setattr(lifecycle, "MAX_EVIDENCE", 1)
    first = _fixed(figure_toolkit, SHORT, _padded(5)).pack
    extract(store, first)
    smaller = _fixed(figure_toolkit, SHORT, GOOD).pack
    assert extract(store, smaller).added
    memory = store.get("repair-edge-anchors")
    assert [load(store.evidence_dir / e).pack for e in memory.evidence] == [
        smaller.root.name
    ]
    assert first.root.name not in memory.body
    assert len(list(store.evidence_dir.iterdir())) == 1
    larger = _fixed(figure_toolkit, SHORT, _padded(3)).pack
    assert extract(store, larger).skipped == 1
    assert store.get("repair-edge-anchors").evidence == memory.evidence


def test_an_error_deleted_with_its_object_is_no_repair(figure_toolkit) -> None:
    toolkit = _fixed(figure_toolkit, SHORT, NO_EDGE)
    assert repairs(toolkit.pack) == []


def test_evidence_that_no_longer_replays_drops_its_memory_to_candidate(
    figure_toolkit, renderer, tmp_path
) -> None:
    store = MemoryStore(tmp_path / "memory")
    extract(store, _fixed(figure_toolkit, SHORT, GOOD).pack)
    extract(store, _fixed(figure_toolkit, SHORT, GOOD).pack)
    memory = store.get("repair-edge-anchors")
    verify(store, memory, renderer)
    assert store.get(memory.id).status == "probable"
    # Say one fix had been the broken source all along: the error stays.
    (store.evidence_dir / memory.evidence[0] / "after.svg").write_text(
        SHORT, encoding="utf-8"
    )
    assert [r.holds for r in verify(store, memory, renderer)] == [False, True]
    assert store.get(memory.id).status == "candidate"


def test_pruned_evidence_stays_out(figure_toolkit, renderer, tmp_path) -> None:
    store = MemoryStore(tmp_path / "memory")
    fixed = _fixed(figure_toolkit, SHORT, GOOD).pack
    extract(store, fixed)
    memory = store.get("repair-edge-anchors")
    (store.evidence_dir / memory.evidence[0] / "after.svg").write_text(
        SHORT, encoding="utf-8"
    )
    assert [r.holds for r in prune(store, memory, renderer)] == [False]
    # Its only evidence gone, the memory is too; extracting again skips the fix.
    assert store.all() == []
    assert extract(store, fixed).skipped == 1 and store.all() == []


def _passed(pack, run_id: str = "20261122-100000-draw") -> None:
    """Record a draw session the gate passed on ``pack``."""
    session = {"phase": "draw", "run_id": run_id, "gate_passed": True, "model": "m"}
    pack.update(sessions=[*pack.sessions, session])


def _draft(pack, name: str, recipe: str) -> None:
    sections = f"## Applies when\n\nAlways.\n\n## Does not apply\n\nNever.\n\n## Recipe\n\n{recipe}\n"
    folder = pack.root / "notes" / "memory"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.md").write_text(sections, encoding="utf-8")


def test_only_a_passed_run_teaches_and_a_written_record_keeps_its_text(
    figure_toolkit, renderer, tmp_path
) -> None:
    store = MemoryStore(tmp_path / "memory")
    pack = _fixed(figure_toolkit, SHORT, GOOD).pack
    _draft(pack, "repair-edge-anchors", "Move the path's end onto the frame.")
    _draft(pack, "task", "Keep the encoder on the left.")
    _draft(pack, "repair-no-such-check", "Ignored.")
    assert learn(store, pack, renderer).updated == []  # the gate has not passed
    _passed(pack)
    learned = learn(store, pack, renderer)
    task = next(m for m in store.all() if m.kind == "task")
    assert learned.updated == sorted(["repair-edge-anchors", task.id])
    repair = store.get("repair-edge-anchors")
    assert repair.section("Recipe") == "Move the path's end onto the frame."
    assert task.section("Recipe") == "Keep the encoder on the left."
    assert len(task.evidence) == 1 and not task.unwritten()
    # The same run again adds nothing; a differing draft is archived, the
    # written record keeps its text.
    _draft(pack, "task", "Put the encoder on the right.")
    again = learn(store, pack, renderer)
    assert again.archived == [task.id]
    assert store.get(task.id).section("Recipe") == "Keep the encoder on the left."
    assert len(store.get(task.id).evidence) == 1 and len(store.pending(task.id)) == 1


def _record(kind: str, key: str, status: str) -> Memory:
    body = "## Applies when\n\nA.\n\n## Does not apply\n\nB.\n\n## Recipe\n\nMove the path's end onto the frame.\n"
    return Memory(
        id=f"{kind}-{key}", kind=kind, key=key, title=key, status=status,
        evidence=["e1", "e2"], body=body,
    )  # fmt: skip


def test_a_run_reads_what_is_confident_and_its_own(figure_toolkit, tmp_path) -> None:
    store = MemoryStore(tmp_path / "memory")
    for memory in (
        _record("repair", "edge_anchors", "probable"),
        _record("repair", "text_overflow", "candidate"),
        _record("family", "stacked_rows", "verified"),
        _record("family", "stage_panels", "verified"),
        _record("task", "paper-1", "probable"),
    ):
        store.save(memory)
    read = select(store, layout="stacked_rows", paper="paper-2")
    assert [m.id for m in read] == ["family-stacked_rows", "repair-edge_anchors"]

    plain = figure_toolkit(SHORT)
    assert "read_memory" not in plain.tool_names() and memory_section(None) == ""
    toolkit = figure_toolkit(SHORT)
    toolkit.use_memory(read)
    section = memory_section(toolkit.memory)
    assert "`family-stacked_rows` (verified, 2 evidence)" in section
    hint = "read_memory(id='repair-edge_anchors')"
    assert hint in toolkit.execute_tool("render", {}).data["memory"][0]
    assert hint in toolkit.before_stop()
    toolkit.pack.write_source(SHORT.replace("Encoder", "Encoder "))
    assert hint in toolkit.after_edit(toolkit.pack.source_path)
    data = toolkit.execute_tool("read_memory", {"id": "repair-edge_anchors"}).data
    assert (
        data["recipe"].startswith("Move the path's end") and data["level"] == "probable"
    )
    assert "evidence" not in data
    assert isinstance(toolkit.memory, MemoryTools)


def test_a_record_survives_its_file() -> None:
    memory = Memory(
        id="repair-x", kind="repair", key="x", title="Fixing x", status="verified",
        evidence=["a", "b"], body="## Recipe\n\nDo it.\n",
    )  # fmt: skip
    again = Memory.parse(memory.text())
    assert again == Memory(**{**vars(memory), "body": "## Recipe\n\nDo it.\n"})
    assert again.section("Recipe") == "Do it."
    with pytest.raises(ValueError, match="unknown kind"):
        Memory.parse(memory.text().replace("verified", "trusted"))


def test_the_code_that_ran_is_named_by_its_commit() -> None:
    from figo.utils.version import code_version

    version = code_version()
    assert version is None or re.fullmatch(r"[0-9a-f]{12}(\+dirty)?", version)
