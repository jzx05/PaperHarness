"""Builders for small fixtures used across unit tests: SVG snippets, specs, PDFs."""

from __future__ import annotations

import io
import json
import tarfile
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
        f'<g id="{node_id}" ph-role="node"><rect x="{x}" y="{y}" width="{w}" height="{h}"/>'
        f'<text x="{x + w / 2}" y="{y + h / 2}" text-anchor="middle" dominant-baseline="middle" '
        f'font-size="{size}">{label}</text></g>'
    )


def edge(edge_id: str, source: str, target: str, d: str) -> str:
    """An edge group with one path."""
    return (
        f'<g id="{edge_id}" ph-role="edge" ph-from="{source}" ph-to="{target}">'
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
        "image_prompts": [
            "A wide pipeline read left to right with two modules of equal height. "
            "On the left, 'Encoder' is a rounded rectangle holding a short strip of "
            "five input cells that narrows into three feature cells, showing the "
            "input being compressed. On the right, 'Decoder' is a rounded rectangle "
            "of the same size holding three feature cells that widen back into five "
            "output cells, the mirror of the encoder's strip. A small input "
            "thumbnail, half the height of the encoder, sits at the far left, and a "
            "matching output thumbnail sits at the far right. One straight arrow "
            "runs from the encoder to the decoder; short arrows join each thumbnail "
            "to its module. The two modules are the largest shapes."
        ],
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


def make_png(
    width: int, height: int, color: tuple[int, int, int], *, alpha: bool = False
) -> bytes:
    """A PNG of one color; with ``alpha``, a transparent canvas with an opaque square of it.

    The transparent part is set with ``set_rect``: ``Pixmap.clear_with`` fills the
    alpha channel too, so a "cleared" pixmap is opaque black, not transparent.
    """
    import pymupdf

    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, width, height), alpha)
    if not alpha:
        pixmap.set_rect(pixmap.irect, color)
        return pixmap.tobytes("png")
    pixmap.set_rect(pixmap.irect, (0, 0, 0, 0))
    inner = pymupdf.IRect(width // 4, height // 4, width * 3 // 4, height * 3 // 4)
    pixmap.set_rect(inner, (*color, 255))
    return pixmap.tobytes("png")


def tarball(files: dict[str, bytes]) -> bytes:
    """A gzipped tarball of ``files``, as arXiv serves a source package."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, content in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return buffer.getvalue()


def prepare_blueprint(pack: Any) -> None:
    """Make the demo's blueprint the chosen one, as the blueprint stage leaves it."""
    from figo.ocr import read_text
    from figo.utils.io import write_json_atomic

    png = (DEMO_DIR / "blueprint.png").read_bytes()
    pack.blueprint_dir.mkdir(parents=True, exist_ok=True)
    pack.blueprint_path.write_bytes(png)
    write_json_atomic(
        pack.blueprint_ocr_path,
        {"blueprint": "c1", "lines": [line.to_dict() for line in read_text(png)]},
    )
    pack.update(
        blueprint={
            "candidates": [],
            "chosen": "c1",
            "chosen_by": "default",
            "rounds": [],
        }
    )


class Replies:
    """An asker that gives prepared answers in order, recording each question.

    An ``int`` picks that option; ``""`` takes the recommendation, as the
    user who chooses nothing; any other text is a typed answer (``"done"``
    ends the questions).
    """

    def __init__(self, *replies: str | int) -> None:
        self.replies = list(replies)
        self.questions: list = []

    def ask(self, question, *, accepted):
        from figo.ask import Answer

        self.questions.append(question)
        reply = self.replies.pop(0)
        if reply == "":
            reply = question.recommended
            return Answer(
                question.id,
                question.options[reply],
                option=reply,
                accepted_default=True,
            )
        if isinstance(reply, int):
            return Answer(question.id, question.options[reply], option=reply)
        return Answer(question.id, reply)
