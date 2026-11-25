"""Where a compiled node's name goes, and text fitted to its frame."""

from __future__ import annotations

from figo.figure.fit import fit_text
from tests.unit_tests.helpers import svg_doc

#: Two icon boxes; the blueprint names the first above it.
BOXES = {
    "nodes": [
        {"id": "node-proj", "box": [100, 100, 60, 60]},
        {"id": "node-other", "box": [300, 100, 60, 60]},
    ]
}


def _node_text(width: int, text: str) -> str:
    return svg_doc(
        f'<g id="node-a" ph-role="node"><rect x="10" y="10" width="{width}" '
        'height="60" fill="#eee" stroke="#333"/><text x="60" y="40" font-size="24" '
        f'text-anchor="middle" dominant-baseline="middle">{text}</text></g>'
    )


def test_text_a_little_wider_than_its_frame_is_shrunk_into_it(measure) -> None:
    svg = _node_text(160, "Diffusivity inference")
    wide = measure(svg).texts[0].bbox.w
    assert 160 < wide < 220  # sticks out, by less than the shrink limit allows
    fitted = fit_text(svg, measure(svg))
    scene = measure(fitted)
    frame, ink = scene.objects["node-a"].frame, scene.texts[0].bbox
    assert frame.contains(ink) and scene.texts[0].font_size < 24
    assert fit_text(fitted, scene) == fitted  # text that fits is left alone
    # Text that would need to shrink below MIN_FACTOR is left to the agent.
    tiny = _node_text(60, "Diffusivity inference")
    assert fit_text(tiny, measure(tiny)) == tiny
