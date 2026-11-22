"""Memory: repairs mined from revisions, replayed by the checks, read by agents."""

from __future__ import annotations

import re

import pytest

from figo.memory import lifecycle
from figo.memory.evidence import load, repairs
from figo.memory.lifecycle import extract, publish
from figo.memory.store import TODO, Memory, MemoryStore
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


def test_a_fixed_error_becomes_evidence_that_replays_and_can_be_published(
    figure_toolkit, renderer, tmp_path
) -> None:
    toolkit = _fixed(figure_toolkit, SHORT, GOOD)
    store = MemoryStore(tmp_path / "memory")
    result = extract(store, toolkit.pack)
    assert list(result.added) == ["repair-edge-anchors"]
    memory = store.get("repair-edge-anchors")
    assert memory.status == "candidate" and memory.check == "edge_anchors"
    # Named for the check, then when it was fixed.
    assert re.fullmatch(r"edge-anchors-\d{8}-\d{6}", memory.evidence[0])
    assert "ends 40 units away from node-b" in memory.section("Applies when")
    # Extracting again stores nothing twice.
    assert extract(store, toolkit.pack).known == 1
    # The environment replays it: the error is found before and gone after.
    replays = verify(store, memory, renderer)
    assert [(r.before, r.after, r.holds) for r in replays] == [(1, 0, True)]
    assert store.get(memory.id).status == "verified"
    # A drafted recipe never reaches agents.
    with pytest.raises(ValueError, match="write Does not apply, Recipe"):
        publish(store, memory.id)
    store.save(_written(store.get(memory.id)))
    assert publish(store, memory.id).status == "published"
    assert [m.id for m in store.published()] == [memory.id]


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


def test_evidence_that_no_longer_replays_unpublishes_its_memory(
    figure_toolkit, renderer, tmp_path
) -> None:
    store = MemoryStore(tmp_path / "memory")
    extract(store, _fixed(figure_toolkit, SHORT, GOOD).pack)
    memory = store.get("repair-edge-anchors")
    memory.status = "published"
    store.save(memory)
    # Say the fix had been the broken source all along: the error stays.
    (store.evidence_dir / memory.evidence[0] / "after.svg").write_text(
        SHORT, encoding="utf-8"
    )
    assert [r.holds for r in verify(store, memory, renderer)] == [False]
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


def test_a_published_memory_is_named_beside_its_failing_finding(
    figure_toolkit, tmp_path
) -> None:
    plain = figure_toolkit(SHORT)
    assert "read_memory" not in plain.tool_names()
    store = MemoryStore(tmp_path / "memory")
    extract(store, _fixed(figure_toolkit, SHORT, GOOD).pack)
    memory = _written(store.get("repair-edge-anchors"))
    memory.status = "published"

    toolkit = figure_toolkit(SHORT)
    toolkit.use_memory([memory])
    hint = "read_memory(id='repair-edge-anchors')"
    assert hint in toolkit.execute_tool("render", {}).data["memory"][0]
    assert hint in toolkit.before_stop()
    toolkit.pack.write_source(SHORT.replace("Encoder", "Encoder "))
    assert hint in toolkit.after_edit(toolkit.pack.source_path)
    read = toolkit.execute_tool("read_memory", {"id": memory.id}).data
    assert read["recipe"].startswith("Move the path's end")
    assert "Evidence" not in read and read["does_not_apply"] == "A deliberate gap."


def test_a_record_survives_its_file() -> None:
    memory = Memory(
        id="repair-x", check="x", title="Fixing x", status="verified",
        evidence=["a", "b"], body="## Recipe\n\nDo it.\n",
    )  # fmt: skip
    again = Memory.parse(memory.text())
    assert again == Memory(**{**vars(memory), "body": "## Recipe\n\nDo it.\n"})
    assert again.section("Recipe") == "Do it."
    with pytest.raises(ValueError, match="unknown status"):
        Memory.parse(memory.text().replace("verified", "trusted"))


def test_the_code_that_ran_is_named_by_its_commit() -> None:
    from figo.utils.version import code_version

    version = code_version()
    assert version is None or re.fullmatch(r"[0-9a-f]{12}(\+dirty)?", version)
