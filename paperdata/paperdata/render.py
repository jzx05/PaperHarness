"""One PNG per figure: the graphic file when there is one, the page otherwise.

``\\includegraphics{Figures/arch}`` usually points at a PDF, PNG or JPEG that
renders crisply on its own. A figure drawn in TikZ has no file: then the
compiled page is the only source, and the figure is the area between the body
text above it and its caption below it.

Compiling needs a TeX installation; when it is missing, papers whose figures
all have graphic files still render, and the rest are reported.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pymupdf

from .extract import Figure

#: Longest side of a rendered figure, in pixels; past this nobody gains detail.
TARGET_PIXELS = 2200
COMPILE_TIMEOUT_S = 240
_CAPTION_START = re.compile(r"^(?:Figure|Fig\.)\s*(\d+)\s*[:.]")


def compile_pdf(project: Path, tex: Path) -> Path:
    """Compile the paper twice, as references and page numbers need it.

    ``fontspec`` marks a project written for LuaLaTeX or XeLaTeX, which
    pdflatex cannot run; everything else is pdflatex.

    Raises:
        RuntimeError: If the engine fails; the message carries its first errors.
    """
    engine = (
        "lualatex"
        if "\\usepackage{fontspec}" in tex.read_text(encoding="utf-8", errors="ignore")
        else "pdflatex"
    )
    done = None
    for _ in range(2):
        done = subprocess.run(
            [engine, "-interaction=nonstopmode", "-file-line-error", tex.name],
            cwd=tex.parent, capture_output=True, timeout=COMPILE_TIMEOUT_S,
            encoding="utf-8", errors="replace",
        )  # fmt: skip
        if done.returncode != 0 and not (tex.with_suffix(".pdf")).is_file():
            break
    pdf = tex.with_suffix(".pdf")
    if not pdf.is_file():
        raise RuntimeError(_errors(done.stdout if done else ""))
    return pdf


def _errors(log: str) -> str:
    """The lines a person needs from a TeX log: its errors, or its last words."""
    lines = [line.strip() for line in log.splitlines()]
    errors = [line for line in lines if line.startswith("!") or "Error" in line]
    if errors:
        return " / ".join(errors[:3])[:400]
    tail = [line for line in lines if line][-3:]
    return " / ".join(tail)[:400] or "the engine produced no PDF"


def render_figure(figure: Figure, pdf: Path | None, out: Path) -> str:
    """Write ``out`` and say how it was made: ``graphic`` or ``page``."""
    if figure.file is not None and figure.file.suffix.lower() in (
        ".pdf",
        ".png",
        ".jpg",
        ".jpeg",
    ):
        render_file(figure.file, out)
        return "graphic"
    if figure.file is not None and figure.file.suffix.lower() == ".eps":
        raise ValueError("EPS needs Ghostscript")
    if pdf is None:
        raise ValueError("no PDF to crop")
    crop_from_page(pdf, figure, out)
    return "page"


def render_file(path: Path, out: Path) -> None:
    """A graphic file as PNG at about :data:`TARGET_PIXELS` on its longest side."""
    with pymupdf.open(path) as doc:
        page = doc[0]
        zoom = min(
            4.0, max(0.5, TARGET_PIXELS / max(page.rect.width, page.rect.height))
        )
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        out.parent.mkdir(parents=True, exist_ok=True)
        pixmap.save(out)


def crop_from_page(pdf: Path, figure: Figure, out: Path) -> None:
    """The area of the page that holds this figure, above its caption."""
    with pymupdf.open(pdf) as doc:
        located = _find_caption(doc, figure.number, figure.caption)
        if located is None:
            raise ValueError(f"caption of figure {figure.number} not found in the PDF")
        page, block = located
        rect = _figure_rect(page, pymupdf.Rect(block["bbox"]))
        zoom = min(4.0, max(0.5, TARGET_PIXELS / max(rect.width, rect.height)))
        pixmap = page.get_pixmap(
            matrix=pymupdf.Matrix(zoom, zoom), clip=rect, alpha=False
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        pixmap.save(out)


def _find_caption(doc: pymupdf.Document, number: int, caption: str):
    """The page and text block of ``Figure <number>:``, checked against the caption."""
    first = " ".join(caption.split()[:12]).lower()
    for page in doc:
        for block in page.get_text("dict")["blocks"]:
            if block.get("type") != 0:
                continue
            text = " ".join(
                "".join(span["text"] for span in line["spans"])
                for line in block["lines"]
            )
            text = " ".join(text.split())
            start = _CAPTION_START.match(text)
            if not start or start.group(1) != str(number):
                continue
            # The caption we parsed must be the one printed here, not a neighbour.
            if first and first[:40] not in text.lower():
                continue
            return page, block
    return None


def _figure_rect(page: pymupdf.Page, caption: pymupdf.Rect) -> pymupdf.Rect:
    """The figure's area: between the text above it and its caption, in its column."""
    width = page.rect.width
    if caption.width > 0.6 * width:
        x0, x1 = 36, width - 36
    elif caption.x0 + caption.width / 2 < width / 2:
        x0, x1 = 36, width / 2
    else:
        x0, x1 = width / 2, width - 36

    items = list(page.get_image_info()) + [
        {"bbox": drawing["rect"]} for drawing in page.get_drawings()
    ]
    above = [
        pymupdf.Rect(item["bbox"])
        for item in items
        if item["bbox"][3] <= caption.y0 + 2
        and item["bbox"][2] > x0
        and item["bbox"][0] < x1
        and item["bbox"][3] - item["bbox"][1] > 8
    ]
    if above:
        top = min(rect.y0 for rect in above)
        bottom = max(rect.y1 for rect in above)
        left = min(rect.x0 for rect in above)
        right = max(rect.x1 for rect in above)
        # A drawing on the page (tables, rules) can sit far above the figure;
        # the caption is the anchor, so keep the part nearest to it.
        if caption.y0 - bottom > 260:
            nearest = max(above, key=lambda r: r.y1)
            top, bottom = nearest.y0, nearest.y1
        rect = pymupdf.Rect(
            max(x0, left - 6), max(30, top - 6), min(x1, right + 6), caption.y0 - 4
        )
    else:
        rect = pymupdf.Rect(x0, 40, x1, caption.y0 - 4)
    if rect.height < 30:
        raise ValueError("figure area is too small to crop")
    return rect
