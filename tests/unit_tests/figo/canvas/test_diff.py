"""Scene diffs on browser-measured scenes."""

from __future__ import annotations

from figo.canvas.diff import diff_scenes
from tests.unit_tests.helpers import node, svg_doc


def test_diff_tracks_added_removed_and_changed_objects(measure) -> None:
    before = measure(
        svg_doc(
            node("node-a", 0, 0, 100, 50, "A") + node("node-b", 200, 0, 100, 50, "B")
        )
    )
    after = measure(svg_doc(
        node("node-a", 0, 0, 100, 50, "A2") + node("node-c", 400, 0, 100, 50, "C")
    ))  # fmt: skip
    diff = diff_scenes(before, after)
    assert diff.to_dict() == {
        "added": ["node-c"],
        "removed": ["node-b"],
        "changed": {"node-a": ["label", "texts"]},
        "unchanged_count": 0,
    }


def test_diff_ignores_containers_of_changed_objects(measure) -> None:
    def figure(label: str) -> str:
        return svg_doc(
            '<g id="group-g" ph-role="group"><rect x="0" y="0" width="400" height="200"/>'
            + node("node-a", 10, 10, 150, 50, label)
            + "</g>"
        )

    diff = diff_scenes(measure(figure("Encoder")), measure(figure("Tokenizer")))
    assert diff.changed == {"node-a": ["label", "texts"]}
    assert diff.unchanged == ["group-g"]


