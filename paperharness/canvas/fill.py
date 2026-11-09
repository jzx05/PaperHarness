"""Fill measurement for HTML posters: how much of each panel and column its content uses.

A panel (``data-ph-role="panel"`` with an ``id``) is a card. Its fill ratio is
the height its content needs divided by the height the layout gives it, both
measured inside padding and borders. The browser probe finds the needed height
by resetting the card's height, flex sizing, and stretch for one measurement.
Below 1 the card has empty space at the bottom; above 1 its content is
clipped or spills out.

A column is a panel's parent element. Its fill ratio is how far down the
column's inner box the last child's margin box reaches. Content-sized panels
always read full, so an empty column bottom shows up on the column instead.
A sibling of a column with the same ``class`` but no panels is an empty
column.

Panels and columns share the same bands; the target is 0.90-1.00.
``need_px`` is the signed content height to add (+) or remove (-) to land in
the middle of the target band. A figure inside a panel should span at least
90% of the panel's inner width or height.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from typing import Any

#: Lower bound of the target band.
FULL_MIN = 0.90
#: Below this a card or column is mostly empty.
SPARSE_MIN = 0.70
#: Above this the overflow is plainly visible.
SPILLAGE_MAX = 1.10
#: Content may exceed the available height by this much and still be full.
TOLERANCE_PX = 1.0
#: A figure should span at least this share of its panel on one axis.
FIGURE_MIN = 0.90

BANDS = ("EMPTY", "SPARSE", "FULL", "SPILLAGE", "OVERFLOW")

FILL_PROBE_JS = """
() => {
  const canvas = document.querySelector('[data-ph-canvas]') || document.body;
  const c = canvas.getBoundingClientRect();
  const edges = (el, kind) => {
    const s = getComputedStyle(el);
    const read = side => parseFloat(kind === 'padding'
      ? s['padding' + side] : s['border' + side + 'Width']) || 0;
    return {top: read('Top'), right: read('Right'), bottom: read('Bottom'), left: read('Left')};
  };
  const inset = el => {
    const p = edges(el, 'padding'), b = edges(el, 'border');
    return {top: p.top + b.top, right: p.right + b.right,
            bottom: p.bottom + b.bottom, left: p.left + b.left};
  };
  const inFlow = el => {
    const s = getComputedStyle(el);
    return s.display !== 'none' && s.position !== 'absolute' && s.position !== 'fixed';
  };
  // Border-box height the content needs: reset height, flex sizing, and stretch.
  const naturalHeight = el => {
    const saved = el.getAttribute('style');
    const parent = el.parentElement ? getComputedStyle(el.parentElement) : null;
    el.style.setProperty('height', 'auto', 'important');
    el.style.setProperty('min-height', '0px', 'important');
    el.style.setProperty('max-height', 'none', 'important');
    el.style.setProperty('flex', 'none', 'important');
    if (parent && (parent.display.includes('grid') || (parent.display.includes('flex')
        && !parent.flexDirection.startsWith('column')))) {
      el.style.setProperty('align-self', 'start', 'important');
    }
    const height = el.getBoundingClientRect().height;
    if (saved === null) el.removeAttribute('style'); else el.setAttribute('style', saved);
    return height;
  };
  const isPanel = el => el.matches('[data-ph-role="panel"][id]');
  const panels = [], figures = [], columns = new Map();
  let unnamed = 0;
  const allPanels = Array.from(document.querySelectorAll('[data-ph-role="panel"][id]'));
  // Columns first, while no panel is being measured.
  for (const el of allPanels) {
    const parent = el.parentElement;
    if (!parent || columns.has(parent)) continue;
    const r = parent.getBoundingClientRect(), e = inset(parent);
    let bottom = null;
    for (const child of parent.children) {
      if (!inFlow(child)) continue;
      const cr = child.getBoundingClientRect();
      if (cr.width === 0 && cr.height === 0) continue;
      const margin = Math.max(0, parseFloat(getComputedStyle(child).marginBottom) || 0);
      if (bottom === null || cr.bottom + margin > bottom) bottom = cr.bottom + margin;
    }
    const members = Array.from(parent.children).filter(ch => isPanel(ch) && inFlow(ch));
    columns.set(parent, {
      id: parent === canvas ? 'canvas' : (parent.id || 'column-' + (++unnamed)),
      inner_height: r.height - e.top - e.bottom,
      used: bottom === null ? 0 : bottom - (r.top + e.top),
      panels: members.map(m => m.id),
    });
  }
  // Siblings that share a column's class but hold no panel are empty columns.
  for (const parent of Array.from(columns.keys())) {
    const group = parent.parentElement;
    if (!group || !parent.className) continue;
    for (const sibling of group.children) {
      if (columns.has(sibling) || !inFlow(sibling) || sibling.className !== parent.className) continue;
      const r = sibling.getBoundingClientRect(), e = inset(sibling);
      columns.set(sibling, {
        id: sibling.id || 'column-' + (++unnamed),
        inner_height: r.height - e.top - e.bottom, used: 0, panels: [],
      });
    }
  }
  for (const el of allPanels) {
    const r = el.getBoundingClientRect(), e = inset(el);
    const column = el.parentElement ? columns.get(el.parentElement) : null;
    panels.push({
      id: el.id, column: column ? column.id : null,
      height: r.height - e.top - e.bottom,
      content: naturalHeight(el) - e.top - e.bottom,
    });
    const innerWidth = r.width - e.left - e.right, innerHeight = r.height - e.top - e.bottom;
    for (const node of el.querySelectorAll('img, svg, video, canvas, object, embed')) {
      if (node.closest('[data-ph-role="panel"][id]') !== el) continue;
      if (node.tagName.toLowerCase() === 'svg' && node.parentElement
          && node.parentElement.closest('svg')) continue;
      const nr = node.getBoundingClientRect();
      if (nr.width === 0 && nr.height === 0) continue;
      const owner = node.closest('[id]');
      figures.push({
        id: owner ? owner.id : el.id, panel: el.id,
        width: nr.width, height: nr.height,
        inner_width: innerWidth, inner_height: innerHeight,
      });
    }
  }
  const ordered = Array.from(columns.entries()).sort((a, b) =>
    a[0].compareDocumentPosition(b[0]) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);
  return {panels, columns: ordered.map(entry => entry[1]), figures};
}
"""


def classify(used: float, available: float) -> str:
    """Band of content that needs ``used`` px where ``available`` px are given."""
    if available <= 0:
        return "FULL" if used <= TOLERANCE_PX else "OVERFLOW"
    if used > available + TOLERANCE_PX:
        return "OVERFLOW" if used > SPILLAGE_MAX * available else "SPILLAGE"
    ratio = used / available
    if ratio >= FULL_MIN:
        return "FULL"
    return "SPARSE" if ratio >= SPARSE_MIN else "EMPTY"


def need_px(used: float, available: float) -> tuple[int, tuple[int, int]] | None:
    """Signed px of content to add (+) or remove (-), and the in-band range; ``None`` when full."""
    if classify(used, available) == "FULL":
        return None
    low = FULL_MIN * available - used
    high = available - used
    return round((low + high) / 2), (round(low), round(high))


@dataclass
class FillItem:
    """Fill of one panel or column."""

    kind: str
    id: str
    #: Height the layout gives the content, in CSS px.
    available: float
    #: Height the content needs (panels) or reaches (columns), in CSS px.
    used: float
    band: str
    need_px: int | None = None
    need_px_range: tuple[int, int] | None = None
    #: Panel holding it (panels) or the column's panels in order (columns).
    column: str | None = None
    panels: list[str] = field(default_factory=list)

    @property
    def ratio(self) -> float:
        """Used height over available height."""
        return round(self.used / self.available, 3) if self.available > 0 else 0.0

    @property
    def edit(self) -> str | None:
        """The element to edit: the panel itself, a column's last panel, or an empty column."""
        if self.kind == "panel":
            return self.id
        return self.panels[-1] if self.panels else self.id


@dataclass
class FigureFill:
    """How much of its panel a figure spans."""

    id: str
    panel: str
    width_ratio: float
    height_ratio: float

    @property
    def ok(self) -> bool:
        """Whether the figure spans enough of the panel on at least one axis."""
        return max(self.width_ratio, self.height_ratio) >= FIGURE_MIN


@dataclass
class FillReport:
    """Fill of every panel, column, and panel figure on one page."""

    panels: list[FillItem] = field(default_factory=list)
    columns: list[FillItem] = field(default_factory=list)
    figures: list[FigureFill] = field(default_factory=list)

    def counts(self) -> dict[str, Any]:
        """Items per band, plus the number of figures that are too small."""
        return {
            "panels": dict(Counter(item.band for item in self.panels)),
            "columns": dict(Counter(item.band for item in self.columns)),
            "small_figures": sum(1 for figure in self.figures if not figure.ok),
        }

    def off_band(self) -> list[dict[str, Any]]:
        """Columns and panels outside the target band, then figures that are too small."""
        entries: list[dict[str, Any]] = []
        for item in [*self.columns, *self.panels]:
            if item.band == "FULL":
                continue
            entry: dict[str, Any] = {
                "kind": item.kind,
                "id": item.id,
                "band": item.band,
                "fill": item.ratio,
                "need_px": item.need_px,
                "need_px_range": list(item.need_px_range or ()),
                "edit": item.edit,
            }
            if item.kind == "column":
                entry["panels"] = item.panels
            entries.append(entry)
        for figure in self.figures:
            if not figure.ok:
                entries.append({
                    "kind": "figure", "id": figure.id, "band": "SMALL",
                    "width_fill": figure.width_ratio, "height_fill": figure.height_ratio,
                    "edit": figure.panel,
                })  # fmt: skip
        return entries

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable copy."""
        return {
            "target": [FULL_MIN, 1.0],
            "counts": self.counts(),
            "panels": [_item_dict(item) for item in self.panels],
            "columns": [_item_dict(item) for item in self.columns],
            "figures": [asdict(figure) for figure in self.figures],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> FillReport:
        """Rebuild a report written by :meth:`to_dict`."""

        def item(raw: Mapping[str, Any]) -> FillItem:
            fields = {k: v for k, v in raw.items() if k != "ratio"}
            if fields.get("need_px_range") is not None:
                fields["need_px_range"] = tuple(fields["need_px_range"])
            return FillItem(**fields)

        return cls(
            panels=[item(raw) for raw in data.get("panels", [])],
            columns=[item(raw) for raw in data.get("columns", [])],
            figures=[FigureFill(**raw) for raw in data.get("figures", [])],
        )


def fill_report(probe: Mapping[str, Any]) -> FillReport:
    """Classify the raw measurements of :data:`FILL_PROBE_JS`."""
    report = FillReport()
    for raw in probe.get("columns", []):
        members = list(raw.get("panels", []))
        report.columns.append(
            _item("column", raw["id"], raw["used"], raw["inner_height"], panels=members)
        )
    for raw in probe.get("panels", []):
        report.panels.append(
            _item(
                "panel",
                raw["id"],
                raw["content"],
                raw["height"],
                column=raw.get("column"),
            )
        )
    for raw in probe.get("figures", []):
        width, height = float(raw["inner_width"]), float(raw["inner_height"])
        report.figures.append(
            FigureFill(
                id=raw["id"],
                panel=raw["panel"],
                width_ratio=round(raw["width"] / width, 3) if width > 0 else 0.0,
                height_ratio=round(raw["height"] / height, 3) if height > 0 else 0.0,
            )
        )
    return report


def _item(
    kind: str, item_id: str, used: float, available: float, **extra: Any
) -> FillItem:
    used, available = round(float(used), 1), round(float(available), 1)
    needed = need_px(used, available)
    return FillItem(
        kind=kind,
        id=item_id,
        available=available,
        used=used,
        band=classify(used, available),
        need_px=needed[0] if needed else None,
        need_px_range=needed[1] if needed else None,
        **extra,
    )


def _item_dict(item: FillItem) -> dict[str, Any]:
    data = asdict(item)
    data["ratio"] = item.ratio
    if data["need_px_range"] is not None:
        data["need_px_range"] = list(data["need_px_range"])
    return data


class _SpanParser(HTMLParser):
    """Record the source span of every element that has an ``id``."""

    _VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
             "meta", "source", "track", "wbr"}  # fmt: skip

    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        self._text = text
        self._lines = [0]
        for index, char in enumerate(text):
            if char == "\n":
                self._lines.append(index + 1)
        self._stack: list[tuple[str, str | None, int]] = []
        self.spans: dict[str, tuple[int, int]] = {}

    def _offset(self) -> int:
        line, column = self.getpos()
        return self._lines[line - 1] + column

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        start = self._offset()
        element_id = dict(attrs).get("id")
        if tag in self._VOID:
            if element_id:
                text = self.get_starttag_text() or ""
                self.spans.setdefault(element_id, (start, start + len(text)))
            return
        self._stack.append((tag, element_id, start))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        start = self._offset()
        element_id = dict(attrs).get("id")
        if element_id:
            text = self.get_starttag_text() or ""
            self.spans.setdefault(element_id, (start, start + len(text)))

    def handle_endtag(self, tag: str) -> None:
        start = self._offset()
        end = self._text.find(">", start)
        end = len(self._text) if end < 0 else end + 1
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index][0] != tag:
                continue
            for open_tag, element_id, open_start in self._stack[index:]:
                if element_id:
                    # Elements left open inside this one end where it ends.
                    close = end if open_tag == tag else start
                    self.spans.setdefault(element_id, (open_start, close))
            del self._stack[index:]
            return


def element_spans(text: str) -> dict[str, tuple[int, int]]:
    """Map each element ``id`` to its ``(start, end)`` offsets in the HTML source."""
    parser = _SpanParser(text)
    parser.feed(text)
    parser.close()
    return parser.spans


def element_sources(
    text: str, element_ids: list[str], *, limit: int = 8000
) -> dict[str, str]:
    """Return the exact source of each listed element that exists, cut at ``limit`` characters."""
    spans = element_spans(text)
    sources: dict[str, str] = {}
    for element_id in element_ids:
        if element_id in sources or element_id not in spans:
            continue
        start, end = spans[element_id]
        snippet = text[start:end]
        if len(snippet) > limit:
            snippet = snippet[:limit] + "\n<!-- [truncated] -->"
        sources[element_id] = snippet
    return sources
