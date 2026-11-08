"""Builders for small SVG fixtures used across unit tests."""

from __future__ import annotations

from pathlib import Path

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


class UnsetArgs:
    """Namespace stand-in with every task option unset."""

    def __getattr__(self, name: str) -> None:
        return None
