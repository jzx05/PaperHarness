"""Renderers: rasterize sources and, when possible, measure exact element boxes.

* ``null``: no rasterization; geometry stays approximate. Used by offline tests.
* ``playwright``: drives Chromium/Chrome. Rasterizes SVG and HTML, measures
  every element's box, which makes geometry ``exact``, measures how full the
  panels of an HTML page are, and prints sources to PDF at their canvas size.

``auto`` uses Playwright and falls back to null when no browser can start.
Playwright is imported lazily so the core works without it.
"""

from __future__ import annotations

import os
import re
import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from paperharness.canvas.fill import FILL_PROBE_JS
from paperharness.canvas.geometry import BBox
from paperharness.canvas.html import HTML_OVERLAY_JS, HTML_PROBE_JS
from paperharness.canvas.svg import canvas_box, parse_tree
from paperharness.utils.logging import get_logger

logger = get_logger("render")
T = TypeVar("T")

#: CSS pixels are 1/96 inch; PDF points are 1/72 inch.
PT_PER_PX = 0.75
_MEDIABOX = re.compile(
    rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]"
)

#: Measures every element tagged with data-ph-idx, in the root's user units.
SVG_PROBE_JS = """
() => {
  const svg = document.documentElement;
  const rect = svg.getBoundingClientRect();
  const vb = svg.viewBox && svg.viewBox.baseVal && svg.viewBox.baseVal.width
    ? svg.viewBox.baseVal : null;
  const sx = vb ? vb.width / rect.width : 1, sy = vb ? vb.height / rect.height : 1;
  const ox = vb ? vb.x : 0, oy = vb ? vb.y : 0;
  const out = {};
  for (const el of svg.querySelectorAll('[data-ph-idx]')) {
    const b = el.getBoundingClientRect();
    if (b.width === 0 && b.height === 0) continue;
    out[el.getAttribute('data-ph-idx')] = [
      (b.left - rect.left) * sx + ox, (b.top - rect.top) * sy + oy,
      b.width * sx, b.height * sy,
    ];
  }
  return out;
}
"""


@dataclass
class RenderOutput:
    """Raster and measurements of one render."""

    backend: str
    png: bytes | None = None
    #: SVG element boxes in user units, keyed by ``data-ph-idx``.
    boxes: dict[int, BBox] | None = None
    #: HTML page measurements (see ``canvas.html.HTML_PROBE_JS``).
    probe: dict[str, Any] | None = None
    #: Raw panel and column fill measurements (see ``canvas.fill.FILL_PROBE_JS``).
    fill: dict[str, Any] | None = None
    overlay_png: bytes | None = None
    error: str | None = None


@dataclass
class PdfOutput:
    """A source printed to PDF at its canvas size."""

    backend: str
    pdf: bytes | None = None
    #: Page sizes in PDF points, in page order.
    pages: list[tuple[float, float]] = field(default_factory=list)
    #: Canvas size in CSS px that the page was set to.
    canvas: tuple[int, int] | None = None
    error: str | None = None

    def fits_canvas(self, tolerance_pt: float = 1.0) -> bool:
        """Whether the PDF is exactly one page of the canvas size."""
        if self.canvas is None or len(self.pages) != 1:
            return False
        width, height = self.pages[0]
        return (
            abs(width - self.canvas[0] * PT_PER_PX) <= tolerance_pt
            and abs(height - self.canvas[1] * PT_PER_PX) <= tolerance_pt
        )


def pdf_page_sizes(data: bytes) -> list[tuple[float, float]]:
    """Page sizes in points, read from the ``/MediaBox`` of each page.

    Chromium writes one uncompressed ``/MediaBox`` per page and none on the
    page tree, so this simple scan is enough for the PDFs this module prints.
    """
    sizes = []
    for match in _MEDIABOX.finditer(data):
        x0, y0, x1, y1 = (float(value) for value in match.groups())
        sizes.append((round(x1 - x0, 2), round(y1 - y0, 2)))
    return sizes


class Renderer(ABC):
    """Rasterize and measure SVG figures and HTML pages."""

    name = "base"
    exact_geometry = False

    @abstractmethod
    def render_svg(
        self,
        svg_text: str,
        *,
        base_dir: Path,
        scale: float = 1.0,
        rasterize: bool = True,
    ) -> RenderOutput:
        """Render SVG source; relative asset references resolve against ``base_dir``."""

    def render_html(
        self,
        html_path: Path,
        *,
        width: int,
        height: int,
        scale: float = 1.0,
        rasterize: bool = True,
        overlay: bool = False,
    ) -> RenderOutput:
        """Render an HTML file with a viewport of ``width`` x ``height`` CSS pixels."""
        return RenderOutput(
            backend=self.name,
            error=f"{self.name} renderer cannot render HTML; use playwright",
        )

    def print_pdf(
        self, path: Path, *, width: int | None = None, height: int | None = None
    ) -> PdfOutput:
        """Print an SVG or HTML file to a one-page PDF of the canvas size.

        Args:
            path: Source file; relative asset references resolve against its directory.
            width: Canvas width in CSS px; read from the SVG root when omitted.
            height: Canvas height in CSS px; read from the SVG root when omitted.
        """
        return PdfOutput(
            backend=self.name,
            error=f"{self.name} renderer cannot print PDF; use playwright",
        )

    def close(self) -> None:  # noqa: B027 - optional hook; most renderers hold nothing
        """Release browser processes or other resources."""

    def __enter__(self) -> Renderer:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class NullRenderer(Renderer):
    """Produces no raster; scenes keep approximate geometry."""

    name = "null"

    def render_svg(
        self,
        svg_text: str,
        *,
        base_dir: Path,
        scale: float = 1.0,
        rasterize: bool = True,
    ) -> RenderOutput:
        return RenderOutput(backend=self.name)

    def render_html(self, html_path: Path, **kwargs: Any) -> RenderOutput:
        return RenderOutput(backend=self.name)


class PlaywrightRenderer(Renderer):
    """Chromium-based renderer with exact measurement.

    All Playwright calls run on one dedicated thread because the sync API is
    bound to the thread that started it, while tool calls arrive on worker
    threads. Set ``PAPERHARNESS_BROWSER`` to a Chrome/Chromium executable to
    skip ``playwright install chromium``.
    """

    name = "playwright"
    exact_geometry = True

    def __init__(
        self, *, executable_path: str | None = None, channel: str | None = None
    ) -> None:
        self._executable_path = executable_path or os.environ.get(
            "PAPERHARNESS_BROWSER"
        )
        self._channel = channel
        self._executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="playwright"
        )
        self._playwright: Any = None
        self._browser: Any = None

    def _call(self, function: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        return self._executor.submit(function, *args, **kwargs).result()

    def start(self) -> None:
        """Launch the browser now instead of on the first render."""
        self._call(self._ensure_browser)

    def _ensure_browser(self) -> None:
        if self._browser is not None:
            return
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        if self._executable_path:
            attempts: list[dict[str, Any]] = [
                {"executable_path": self._executable_path}
            ]
        elif self._channel:
            attempts = [{"channel": self._channel}]
        else:
            attempts = [{}, {"channel": "chrome"}]
        errors: list[str] = []
        for kwargs in attempts:
            try:
                self._browser = self._playwright.chromium.launch(**kwargs)
                logger.info(
                    "playwright browser launched (%s)", kwargs or "bundled chromium"
                )
                return
            except Exception as exc:
                errors.append(f"{kwargs or 'bundled'}: {str(exc).splitlines()[0]}")
        self._playwright.stop()
        self._playwright = None
        raise RuntimeError(
            "no browser available for Playwright ("
            + "; ".join(errors)
            + "). Run `playwright install chromium` or set PAPERHARNESS_BROWSER."
        )

    def render_svg(
        self,
        svg_text: str,
        *,
        base_dir: Path,
        scale: float = 1.0,
        rasterize: bool = True,
    ) -> RenderOutput:
        return self._call(self._render_svg, svg_text, base_dir, scale, rasterize)

    def _render_svg(
        self, svg_text: str, base_dir: Path, scale: float, rasterize: bool
    ) -> RenderOutput:
        self._ensure_browser()
        viewport = _svg_viewport(svg_text)
        # Place the file beside the source so relative asset links resolve.
        temporary = base_dir / f".ph-render-{uuid.uuid4().hex}.svg"
        temporary.write_text(svg_text, encoding="utf-8")
        page = self._browser.new_page(viewport=viewport, device_scale_factor=scale)
        try:
            page.goto(temporary.as_uri())
            page.wait_for_load_state("load")
            raw = page.evaluate(SVG_PROBE_JS)
            png = (
                page.screenshot(clip={"x": 0, "y": 0, **viewport})
                if rasterize
                else None
            )
        except Exception as exc:
            return RenderOutput(backend=self.name, error=f"{type(exc).__name__}: {exc}")
        finally:
            page.close()
            temporary.unlink(missing_ok=True)
        boxes = {int(index): BBox.from_list(values) for index, values in raw.items()}
        return RenderOutput(backend=self.name, png=png, boxes=boxes)

    def render_html(
        self,
        html_path: Path,
        *,
        width: int,
        height: int,
        scale: float = 1.0,
        rasterize: bool = True,
        overlay: bool = False,
    ) -> RenderOutput:
        return self._call(
            self._render_html, html_path, width, height, scale, rasterize, overlay
        )

    def _render_html(
        self,
        html_path: Path,
        width: int,
        height: int,
        scale: float,
        rasterize: bool,
        overlay: bool,
    ) -> RenderOutput:
        self._ensure_browser()
        page = self._browser.new_page(
            viewport={"width": width, "height": height}, device_scale_factor=scale
        )
        try:
            page.goto(html_path.resolve().as_uri())
            page.wait_for_load_state("load")
            page.evaluate(
                "() => document.fonts ? document.fonts.ready.then(() => true) : true"
            )
            probe = page.evaluate(HTML_PROBE_JS)
            png = page.screenshot(full_page=True) if rasterize else None
            fill = None
            try:
                # Restores every style it touches, so later screenshots are unaffected.
                fill = page.evaluate(FILL_PROBE_JS)
            except Exception as exc:
                logger.warning("fill measurement failed: %s", exc)
            overlay_png = None
            if overlay:
                page.evaluate(HTML_OVERLAY_JS)
                overlay_png = page.screenshot(full_page=True)
        except Exception as exc:
            return RenderOutput(backend=self.name, error=f"{type(exc).__name__}: {exc}")
        finally:
            page.close()
        return RenderOutput(
            backend=self.name, png=png, probe=probe, fill=fill, overlay_png=overlay_png
        )

    def print_pdf(
        self, path: Path, *, width: int | None = None, height: int | None = None
    ) -> PdfOutput:
        return self._call(self._print_pdf, path, width, height)

    def _print_pdf(
        self, path: Path, width: int | None, height: int | None
    ) -> PdfOutput:
        self._ensure_browser()
        if width is None or height is None:
            if path.suffix.lower() != ".svg":
                return PdfOutput(
                    backend=self.name, error="width and height are required for HTML"
                )
            viewport = _svg_viewport(path.read_text(encoding="utf-8"))
        else:
            viewport = {"width": max(1, round(width)), "height": max(1, round(height))}
        page = self._browser.new_page(viewport=viewport)
        try:
            page.goto(path.resolve().as_uri())
            page.wait_for_load_state("load")
            page.evaluate(
                "() => document.fonts ? document.fonts.ready.then(() => true) : true"
            )
            # Print the layout that was rendered and measured, not print styles.
            page.emulate_media(media="screen")
            data = page.pdf(
                width=f"{viewport['width']}px",
                height=f"{viewport['height']}px",
                print_background=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            )
        except Exception as exc:
            return PdfOutput(backend=self.name, error=f"{type(exc).__name__}: {exc}")
        finally:
            page.close()
        return PdfOutput(
            backend=self.name,
            pdf=data,
            pages=pdf_page_sizes(data),
            canvas=(viewport["width"], viewport["height"]),
        )

    def close(self) -> None:
        def shutdown() -> None:
            if self._browser is not None:
                self._browser.close()
            if self._playwright is not None:
                self._playwright.stop()
            self._browser = self._playwright = None

        try:
            self._call(shutdown)
        finally:
            self._executor.shutdown(wait=True)


def _pixels(value: str | None) -> float | None:
    if not value or value.strip().endswith("%"):
        return None
    from paperharness.canvas.svg import _length

    return _length(value)


def _svg_viewport(svg_text: str) -> dict[str, int]:
    """Canvas size of an SVG in CSS px: ``width``/``height``, else the viewBox."""
    root = parse_tree(svg_text)
    canvas, _ = canvas_box(root)
    width = _pixels(root.get("width")) or canvas.w or 1024
    height = _pixels(root.get("height")) or canvas.h or 768
    return {"width": max(1, round(width)), "height": max(1, round(height))}


RENDERERS: dict[str, type[Renderer]] = {
    "null": NullRenderer,
    "playwright": PlaywrightRenderer,
}


def make_renderer(name: str = "auto") -> Renderer:
    """Build a renderer by name; ``auto`` picks the best installed one."""
    if name != "auto":
        if name not in RENDERERS:
            raise ValueError(
                f"unknown renderer {name!r}; choose from auto, {', '.join(RENDERERS)}"
            )
        return RENDERERS[name]()
    try:
        renderer = PlaywrightRenderer()
        renderer.start()
        return renderer
    except Exception as exc:
        logger.warning(
            "playwright unavailable (%s); using the null renderer: no images, "
            "approximate geometry",
            exc,
        )
        try:
            renderer.close()
        except Exception:
            pass
    return NullRenderer()
