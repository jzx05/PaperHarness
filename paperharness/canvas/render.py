"""Renderers: rasterize sources and, when possible, measure exact element boxes.

* ``null``: no rasterization; geometry stays approximate. Used by offline tests.
* ``playwright``: drives a Chromium-based browser. Rasterizes SVG and HTML,
  measures every element's box, which makes geometry ``exact``, measures how
  full the panels of an HTML page are, and prints sources to PDF at their
  canvas size.

The Playwright renderer prefers the system Edge (present on every Windows
machine, nothing to download), then Chrome, then Playwright's own pinned
Chromium. ``PAPERHARNESS_BROWSER`` selects one explicitly: ``msedge``,
``chrome``, ``chromium`` (the pinned build, for reproducible evaluations), or a
path to a browser executable. The browser actually used is reported by
``Renderer.browser_info`` and recorded with every revision.

``auto`` uses Playwright and falls back to null when no browser can start.
Playwright is imported lazily so the core works without it. A Playwright
renderer owns a browser process: whoever creates a renderer closes it
(renderers are context managers; the CLI opens one per command).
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

#: Browsers tried in order when none is configured: the system Edge, the system
#: Chrome, then Playwright's pinned Chromium build (``playwright install chromium``).
BROWSER_CHANNELS = ("msedge", "chrome", "chromium")

#: CSS pixels are 1/96 inch; PDF points are 1/72 inch.
PT_PER_PX = 0.75
_MEDIABOX = re.compile(
    rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]"
)

#: Measures every element tagged with ``data-ph-idx`` below the root and returns
#: ``{idx: [x, y, w, h]}`` in the root's user units: each client box is offset
#: from the root's box, scaled per axis from CSS px to viewBox units, and shifted
#: by the viewBox origin. The per-axis scale is exact when ``width``/``height``
#: match the viewBox, as the SVG conventions require; letterboxing from a
#: mismatched aspect ratio is not modeled. Elements with a zero-size box are
#: skipped and keep their estimated geometry.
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
    #: Screenshot at ``scale`` device pixels per CSS px.
    png: bytes | None = None
    #: SVG element boxes in user units, keyed by ``data-ph-idx``.
    boxes: dict[int, BBox] | None = None
    #: HTML page measurements (see ``canvas.html.HTML_PROBE_JS``).
    probe: dict[str, Any] | None = None
    #: Raw panel and column fill measurements (see ``canvas.fill.FILL_PROBE_JS``).
    fill: dict[str, Any] | None = None
    #: ID overlay of an HTML page. SVG overlays are separate renders of an
    #: overlay source (see ``canvas.overlay``).
    overlay_png: bytes | None = None
    #: Why the render failed; the raster and measurement fields are then empty.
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

    #: Backend name, recorded with every revision and run.
    name = "base"

    @property
    def browser_info(self) -> dict[str, str] | None:
        """Browser name and version once one has started; ``None`` without a browser."""
        return None

    @abstractmethod
    def render_svg(
        self,
        svg_text: str,
        *,
        base_dir: Path,
        scale: float = 1.0,
        rasterize: bool = True,
    ) -> RenderOutput:
        """Render SVG source and measure its annotated elements.

        Args:
            svg_text: SVG source. Only elements carrying ``data-ph-idx`` (see
                ``canvas.svg.annotate_indices``) are measured.
            base_dir: Directory that relative asset references resolve against.
            scale: Device pixels per CSS px of the screenshot.
            rasterize: Whether to take a screenshot; measuring does not depend on it.
        """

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
    threads. The browser starts on first use (or on :meth:`start`); every
    render and print opens a fresh page and closes it afterwards.
    """

    name = "playwright"

    def __init__(
        self, *, executable_path: str | None = None, channel: str | None = None
    ) -> None:
        # Explicit arguments win; otherwise PAPERHARNESS_BROWSER names a channel
        # from BROWSER_CHANNELS or the path of a browser executable.
        choice = os.environ.get("PAPERHARNESS_BROWSER", "").strip()
        if executable_path is None and channel is None and choice:
            if choice.lower() in BROWSER_CHANNELS:
                channel = choice.lower()
            else:
                executable_path = choice
        self._executable_path = executable_path
        self._channel = channel
        self._executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="playwright"
        )
        self._playwright: Any = None
        self._browser: Any = None
        self._browser_info: dict[str, str] | None = None

    @property
    def browser_info(self) -> dict[str, str] | None:
        return self._browser_info

    def _call(self, function: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Run ``function`` on the Playwright thread and wait for its result."""
        return self._executor.submit(function, *args, **kwargs).result()

    def start(self) -> None:
        """Launch the browser now instead of on the first render."""
        self._call(self._ensure_browser)

    def _ensure_browser(self) -> None:
        """Start Playwright and the first candidate browser that launches."""
        if self._browser is not None:
            return
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        errors: list[str] = []
        for label, kwargs in self._candidates():
            try:
                self._browser = self._playwright.chromium.launch(**kwargs)
            except Exception as exc:
                # Keep the first line of each error so the final message stays short.
                errors.append(f"{label}: {str(exc).splitlines()[0]}")
                continue
            self._browser_info = {"name": label, "version": self._browser.version}
            logger.info("browser launched: %s %s", label, self._browser.version)
            return
        # Stop the driver so nothing is left running; a later call starts over.
        self._playwright.stop()
        self._playwright = None
        raise RuntimeError(
            "no browser available for Playwright ("
            + "; ".join(errors)
            + "). Install Microsoft Edge or Chrome, run `playwright install chromium`,"
            " or set PAPERHARNESS_BROWSER."
        )

    def _candidates(self) -> list[tuple[str, dict[str, Any]]]:
        """Browsers to try, in order, as (label, launch options).

        An explicit executable or channel is the only candidate: a configured
        choice never falls back to another browser.
        """
        if self._executable_path:
            return [("custom", {"executable_path": self._executable_path})]
        names = [self._channel] if self._channel else BROWSER_CHANNELS
        return [(name, _launch_options(name)) for name in names]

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
        # The viewport is the canvas in CSS px; ``scale`` only sets the pixel
        # density of the screenshot, so measured boxes do not depend on it.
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
            # Page failures are reported in the output, not raised.
            return RenderOutput(backend=self.name, error=f"{type(exc).__name__}: {exc}")
        finally:
            page.close()
            temporary.unlink(missing_ok=True)
        # JSON object keys arrive as strings.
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
            # Wait for web fonts so measurements and screenshots use final metrics.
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
                # The overlay adds elements to the page, so it comes after every
                # measurement and the plain screenshot.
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
            # One page of exactly the canvas size with no margins, so the PDF
            # has the geometry of the render (``PdfOutput.fits_canvas`` checks it).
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
        # Playwright objects must be closed on the thread that created them.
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


def _launch_options(name: str) -> dict[str, Any]:
    """Playwright launch options for a name in ``BROWSER_CHANNELS``."""
    return {} if name == "chromium" else {"channel": name}


def _pixels(value: str | None) -> float | None:
    """A length attribute in CSS px; ``None`` if missing, a percentage, or invalid."""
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
        # Start now so a missing browser falls back to null here rather than
        # failing at the first render.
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
