"""Builders for small fixtures used across unit tests: SVG snippets, specs, PDFs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
TOY_PAPER = REPO_ROOT / "examples" / "papers" / "tinyloop.md"
DEMO_DIR = REPO_ROOT / "examples" / "scripts" / "figure_demo"


def svg_doc(body: str, width: int = 800, height: int = 400) -> str:
    """Wrap SVG body markup in a root element with a viewBox."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">{body}</svg>'
    )


def node(
    node_id: str, x: float, y: float, w: float, h: float, label: str, size: int = 20
) -> str:
    """A node group: frame rectangle plus a centered label."""
    return (
        f'<g id="{node_id}" data-ph-role="node"><rect x="{x}" y="{y}" width="{w}" height="{h}"/>'
        f'<text x="{x + w / 2}" y="{y + h / 2}" text-anchor="middle" dominant-baseline="middle" '
        f'font-size="{size}">{label}</text></g>'
    )


def edge(edge_id: str, source: str, target: str, d: str) -> str:
    """An edge group with one path."""
    return (
        f'<g id="{edge_id}" data-ph-role="edge" data-ph-from="{source}" data-ph-to="{target}">'
        f'<path d="{d}" marker-end="url(#ph-arrow)"/></g>'
    )


#: Two nodes that fill their canvas, joined by one arrow: passes every check.
GOOD = svg_doc(
    node("node-a", 10, 10, 160, 210, "Encoder")
    + node("node-b", 390, 10, 160, 210, "Decoder")
    + edge("edge-a-b", "node-a", "node-b", "M 170 115 L 390 115"),
    width=560,
    height=230,
)


def spec_data(**overrides: Any) -> dict[str, Any]:
    """A valid spec that :data:`GOOD` covers exactly."""
    data: dict[str, Any] = {
        "title": "Encoder and decoder",
        "reading_direction": "left-to-right",
        "aspect_ratio": 560 / 230,
        "components": [
            {"id": "node-a", "label": "Encoder", "ref": "s1"},
            {"id": "node-b", "label": "Decoder", "ref": "s1"},
        ],
        "relations": [{"source": "node-a", "target": "node-b", "ref": "s1"}],
        "image_prompt": "A flat diagram: an Encoder box with an arrow to a Decoder box, on white.",
    }
    data.update(overrides)
    return data


def write_spec(path: Path, **overrides: Any) -> Path:
    path.write_text(json.dumps(spec_data(**overrides)), encoding="utf-8")
    return path


def make_pdf(path: Path, pages: list[str]) -> Path:
    """A PDF with one Markdown-like text block per page (headings as bold lines)."""
    import pymupdf

    document = pymupdf.open()
    for text in pages:
        page = document.new_page(width=595, height=842)
        page.insert_textbox(pymupdf.Rect(72, 72, 523, 770), text, fontsize=11)
    document.save(path)
    document.close()
    return path
