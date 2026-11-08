"""Renderers: rasterize sources and, when possible, measure exact element boxes.

* ``null``: no rasterization; geometry stays approximate. Used by offline tests.
* ``cairosvg``: rasterizes SVG; geometry stays approximate.
* ``playwright``: drives Chromium/Chrome. Rasterizes SVG and HTML and measures
  every element's box, which makes geometry ``exact``.

``auto`` prefers Playwright, then CairoSVG, then null. Renderer packages are
imported lazily so the core works without them.
"""

from __future__ import annotations

import os
import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

from paperharness.canvas.geometry import BBox
from paperharness.canvas.html import HTML_OVERLAY_JS, HTML_PROBE_JS
from paperharness.canvas.svg import canvas_box, parse_tree
from paperharness.utils.logging import get_logger

logger = get_logger("render")
T = TypeVar("T")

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
    overlay_png: bytes | None = None
    error: str | None = None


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


class CairoSvgRenderer(Renderer):
    """Rasterizes SVG with CairoSVG. Linked external images are not loaded."""

    name = "cairosvg"

    def render_svg(
        self,
        svg_text: str,
        *,
        base_dir: Path,
        scale: float = 1.0,
        rasterize: bool = True,
    ) -> RenderOutput:
        if not rasterize:
            return RenderOutput(backend=self.name)
        import cairosvg

        try:
            png = cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), scale=scale)
        except Exception as exc:
            return RenderOutput(backend=self.name, error=f"{type(exc).__name__}: {exc}")
        return RenderOutput(backend=self.name, png=png)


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
        root = parse_tree(svg_text)
        canvas, _ = canvas_box(root)
        width = _pixels(root.get("width")) or canvas.w or 1024
        height = _pixels(root.get("height")) or canvas.h or 768
        viewport = {"width": max(1, round(width)), "height": max(1, round(height))}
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
            overlay_png = None
            if overlay:
                page.evaluate(HTML_OVERLAY_JS)
                overlay_png = page.screenshot(full_page=True)
        except Exception as exc:
            return RenderOutput(backend=self.name, error=f"{type(exc).__name__}: {exc}")
        finally:
            page.close()
        return RenderOutput(
            backend=self.name, png=png, probe=probe, overlay_png=overlay_png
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


RENDERERS: dict[str, type[Renderer]] = {
    "null": NullRenderer,
    "cairosvg": CairoSvgRenderer,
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
        logger.warning("playwright unavailable (%s); trying cairosvg", exc)
        try:
            renderer.close()
        except Exception:
            pass
    try:
        import cairosvg  # noqa: F401

        return CairoSvgRenderer()
    except Exception as exc:
        logger.warning("cairosvg unavailable (%s); using the null renderer", exc)
    return NullRenderer()
