"""Set-of-Mark style overlays: draw object IDs and boxes over a render.

The overlay lets the agent connect what it sees to the IDs it edits. For SVG
the overlay is an extra layer appended to a copy of the source and rendered
by the same renderer, so it shares the figure's coordinate system exactly.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from paperharness.canvas.scene import Scene
from paperharness.canvas.svg import SVG_NS, canvas_box, parse_tree, serialize

ROLE_COLORS = {
    "node": "#1f77b4",
    "edge": "#ff7f0e",
    "group": "#2ca02c",
    "label": "#9467bd",
    "panel": "#1f77b4",
    "figure": "#2ca02c",
    "title": "#8c564b",
    "legend": "#7f7f7f",
}


def overlay_svg(svg_text: str, scene: Scene) -> str:
    """Return a copy of ``svg_text`` with a labelled box for every semantic object."""
    root = parse_tree(svg_text)
    canvas, _ = canvas_box(root)
    unit = max(canvas.w, canvas.h) or 1000.0
    stroke = max(1.0, unit / 600)
    font = max(9.0, unit / 90)
    layer = ET.SubElement(
        root, f"{{{SVG_NS}}}g", {"id": "ph-overlay", "pointer-events": "none"}
    )

    def add(tag: str, **attributes: object) -> ET.Element:
        return ET.SubElement(
            layer,
            f"{{{SVG_NS}}}{tag}",
            {k.replace("_", "-"): str(v) for k, v in attributes.items()},
        )

    for obj in scene.semantic():
        color = ROLE_COLORS.get(obj.role, "#d62728")
        if obj.role == "edge" and obj.endpoints:
            for x, y in obj.endpoints:
                add(
                    "circle", cx=x + canvas.x, cy=y + canvas.y, r=stroke * 3, fill=color
                )
        box = obj.frame or obj.bbox
        if box is None:
            continue
        x, y = box.x + canvas.x, box.y + canvas.y
        add(
            "rect", x=x, y=y, width=box.w, height=box.h, fill="none", stroke=color,
            stroke_width=stroke, stroke_dasharray=f"{stroke * 4} {stroke * 3}",
        )  # fmt: skip
        tag_width = len(obj.id) * font * 0.9 * 0.62 + font * 0.6
        add(
            "rect",
            x=x,
            y=y - font * 1.25,
            width=tag_width,
            height=font * 1.25,
            fill=color,
            opacity=0.85,
        )
        text = add(
            "text", x=x + font * 0.3, y=y - font * 0.3, fill="#ffffff",
            font_size=font * 0.9, font_family="monospace",
        )  # fmt: skip
        text.text = obj.id
    return serialize(root)
