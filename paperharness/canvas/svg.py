"""SVG source to scene: parsing, approximate measurement, and index annotation.

The parser follows the representation contract in ``docs/representation.md``:
elements carrying ``data-ph-role`` plus a stable ``id`` become semantic
objects (nodes, edges, groups, labels); any other element with an ``id``
becomes a plain ``element`` object so diffs still track it.

Geometry comes from one of two sources:

* ``approx``: computed here from shape attributes and transforms. Shapes and
  lines are exact up to stroke width; text width is estimated from character
  classes, so text-related findings are reported as warnings.
* ``exact``: measured by a browser renderer. :func:`annotate_indices` tags
  every element with ``data-ph-idx`` so measured boxes map back to elements.

Only boxes are measured: edge endpoints and font sizes come from the source
attributes in both modes.

Each element's *owner* is its nearest ancestor that carries both a role and an
id. Ownership gives an object its ``parent``, its directly owned text (the
fallback label), and its default frame (see :func:`_frame_of`).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from paperharness.canvas.geometry import Affine, BBox, parse_transform
from paperharness.canvas.scene import SEMANTIC_ROLES, Scene, SceneObject, TextRun

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
#: Maps browser-measured boxes back to elements (see :func:`annotate_indices`).
INDEX_ATTR = "data-ph-idx"
ROLE_ATTR = "data-ph-role"

# Register the usual prefixes so serialize() writes SVG as the default
# namespace and uses xlink:, inkscape:, sodipodi: instead of ns0:, ns1:, ...
for _prefix, _uri in {
    "": SVG_NS,
    "xlink": XLINK_NS,
    "inkscape": "http://www.inkscape.org/namespaces/inkscape",
    "sodipodi": "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd",
}.items():
    ET.register_namespace(_prefix, _uri)

#: Elements that never draw where they appear (definitions, resources,
#: metadata). Their subtrees are skipped, so IDs inside them are not objects.
NON_RENDERED = {
    "defs", "marker", "clipPath", "mask", "pattern", "linearGradient",
    "radialGradient", "symbol", "style", "script", "title", "desc",
    "metadata", "filter",
}  # fmt: skip
#: Shapes that can be an object's frame: the outline its content stays inside.
FRAME_TAGS = {"rect", "circle", "ellipse", "polygon", "path"}
#: Shapes whose first and last points can be an edge's endpoints.
LINE_TAGS = {"line", "polyline", "path"}
#: Presentation attributes copied into ``SceneObject.attrs``; diffs report a
#: change to any of them as ``style``. Declarations inside a ``style``
#: attribute are not compared.
KEPT_ATTRS = (
    "fill",
    "stroke",
    "stroke-width",
    "stroke-dasharray",
    "font-size",
    "font-weight",
    "opacity",
    "class",
)

_NUMBER = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
_PATH_TOKEN = re.compile(
    r"[MmZzLlHhVvCcSsQqTtAa]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"
)
#: Number of parameters each path command takes.
_PATH_ARITY = {
    "M": 2,
    "L": 2,
    "H": 1,
    "V": 1,
    "C": 6,
    "S": 4,
    "Q": 4,
    "T": 2,
    "A": 7,
    "Z": 0,
}
#: Browser default font size (CSS ``medium``) in px, used when nothing sets one.
DEFAULT_FONT_SIZE = 16.0


class SvgParseError(ValueError):
    """The source is not well-formed SVG."""


def local_name(tag: str) -> str:
    """Strip an XML namespace from a tag name."""
    return tag.rsplit("}", 1)[-1]


def parse_tree(text: str) -> ET.Element:
    """Parse SVG text into an element tree, keeping comments.

    Semantic edits (``tasks/figure/ops.py``) write the tree back with
    :func:`serialize`, so keeping comments preserves the author's notes.
    """
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    try:
        root = ET.fromstring(text, parser=parser)
    except ET.ParseError as exc:
        raise SvgParseError(f"XML parse error: {exc}") from exc
    if not isinstance(root.tag, str) or local_name(root.tag) != "svg":
        raise SvgParseError("the root element must be <svg>")
    return root


def iter_elements(root: ET.Element) -> Iterator[ET.Element]:
    """Yield elements in document order, skipping comments and processing instructions."""
    for element in root.iter():
        if isinstance(element.tag, str):
            yield element


def serialize(root: ET.Element) -> str:
    """Serialize a tree back to SVG text."""
    return ET.tostring(root, encoding="unicode") + "\n"


def annotate_indices(text: str) -> str:
    """Return a copy of the source with ``data-ph-idx`` on every element.

    Indices follow :func:`iter_elements` order, the same order
    :func:`parse_svg` numbers elements in, so a box measured on the annotated
    copy belongs to the element with that index in the original source.
    """
    root = parse_tree(text)
    for index, element in enumerate(iter_elements(root)):
        element.set(INDEX_ATTR, str(index))
    return serialize(root)


def find_by_id(root: ET.Element, element_id: str) -> ET.Element | None:
    """Return the first element with the given ``id``."""
    for element in iter_elements(root):
        if element.get("id") == element_id:
            return element
    return None


def canvas_box(root: ET.Element) -> tuple[BBox, list[str]]:
    """Return the canvas in user units, plus warnings about how it was found.

    A valid ``viewBox`` wins: it defines the user coordinate system, while
    ``width`` and ``height`` only size the viewport. Without either, the box
    is empty and a warning says so.
    """
    warnings: list[str] = []
    if view_box := root.get("viewBox"):
        values = [float(v) for v in _NUMBER.findall(view_box)]
        if len(values) == 4 and values[2] > 0 and values[3] > 0:
            return BBox(*values), warnings
        warnings.append(f"invalid viewBox {view_box!r}")
    width, height = _length(root.get("width")), _length(root.get("height"))
    if width and height:
        return BBox(0.0, 0.0, width, height), warnings
    warnings.append("canvas size unknown: set viewBox (preferred) or width and height")
    return BBox(0.0, 0.0, 0.0, 0.0), warnings


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


@dataclass
class _Info:
    """What the parser knows about one rendered element."""

    #: Position in :func:`iter_elements` order, equal to the ``data-ph-idx``.
    index: int
    element: ET.Element
    tag: str
    #: Maps the element's user units to canvas coordinates.
    ctm: Affine
    #: Font size in canvas units: the local size times the CTM's scale.
    font_size: float
    #: Nearest ancestor (excluding self) that carries a role and an id.
    owner: str | None
    #: IDs of this element and all its ancestors that have one.
    chain: tuple[str, ...]
    #: Canvas box, estimated from the source or measured by the browser.
    box: BBox | None
    #: First and last points of a line-like shape, from the source.
    line: tuple[tuple[float, float], tuple[float, float]] | None
    #: Collapsed text of a ``<text>`` element, its lines joined with " / ".
    text: str | None


def parse_svg(text: str, *, exact_boxes: Mapping[int, BBox] | None = None) -> Scene:
    """Parse SVG source into a scene.

    Args:
        text: SVG source.
        exact_boxes: Browser-measured boxes in user units keyed by element
            index (see :func:`annotate_indices`). Without them geometry is
            approximated from the source.

    Returns:
        The scene in canvas coordinates (origin at the viewBox origin).

    Raises:
        SvgParseError: If the source is not well-formed SVG.
    """
    root = parse_tree(text)
    canvas, warnings = canvas_box(root)
    # Scene coordinates put the viewBox origin at (0, 0): with viewBox
    # "-50 -50 W H", objects, checks, and diffs still work in 0..W x 0..H.
    root_ctm = Affine(e=-canvas.x, f=-canvas.y)
    infos = _collect(root, root_ctm, warnings)
    if exact_boxes:
        # Measured boxes are in root user units (viewBox coordinates); shift them
        # like the estimates. Elements the browser reported no box for keep
        # their estimate.
        shift = Affine(e=-canvas.x, f=-canvas.y)
        for info in infos:
            measured = exact_boxes.get(info.index)
            if measured is not None:
                info.box = shift.apply_box(measured)
    scene = Scene(
        kind="svg",
        width=canvas.w,
        height=canvas.h,
        geometry="exact" if exact_boxes else "approx",
        warnings=warnings,
    )
    _build_objects(scene, infos)
    return scene


def _collect(root: ET.Element, root_ctm: Affine, warnings: list[str]) -> list[_Info]:
    """Walk the rendered tree in document order and describe every element."""
    indices = {id(element): i for i, element in enumerate(iter_elements(root))}
    infos: list[_Info] = []

    def visit(
        element: ET.Element,
        parent_ctm: Affine,
        font_size: float,
        style: dict[str, str],
        owner: str | None,
        chain: tuple[str, ...],
    ) -> None:
        if not isinstance(element.tag, str):
            return
        tag = local_name(element.tag)
        if tag in NON_RENDERED:
            return
        own_style = _style(element)
        if own_style.get("display") == "none":
            return
        merged = {**style, **{k: v for k, v in own_style.items() if k in _INHERITED}}
        ctm = (
            parent_ctm
            if element is root
            else parent_ctm @ _element_transform(element, tag)
        )
        size = _font_size(own_style.get("font-size"), font_size)
        element_id = element.get("id")
        own_chain = (*chain, element_id) if element_id else chain
        box, line, text = _geometry(element, tag, ctm, size, merged, warnings)
        infos.append(
            _Info(
                index=indices[id(element)],
                element=element,
                tag=tag,
                ctm=ctm,
                font_size=size * ctm.scale_factor,
                owner=owner,
                chain=own_chain,
                box=box,
                line=line,
                text=text,
            )
        )
        # Only elements with both a role and an id own their descendants;
        # elements with just an id are transparent to ownership.
        child_owner = element_id if (element_id and element.get(ROLE_ATTR)) else owner
        # <tspan> children are folded into their <text> by _text_geometry, so
        # they never become objects or text runs of their own.
        if tag == "text":
            return
        for child in element:
            visit(child, ctm, size, merged, child_owner, own_chain)

    visit(root, root_ctm, DEFAULT_FONT_SIZE, {}, None, ())
    return infos


def _build_objects(scene: Scene, infos: list[_Info]) -> None:
    """Fill ``scene`` with objects, text runs, frames, and edge endpoints."""
    counts: Counter[str] = Counter()
    for info in infos:
        if info.tag == "image":
            href = info.element.get("href") or info.element.get(f"{{{XLINK_NS}}}href")
            if href:
                scene.assets.append(href)
        element_id = info.element.get("id")
        role = info.element.get(ROLE_ATTR)
        if role and not element_id:
            # Not addressable; the semantic_ids check reports these.
            scene.unnamed_semantic.append(f"<{info.tag}> #{info.index}")
            continue
        if not element_id:
            continue
        # The first element with an id defines the object; later ones are only
        # listed in duplicate_ids.
        counts[element_id] += 1
        if counts[element_id] > 1:
            continue
        scene.objects[element_id] = SceneObject(
            id=element_id,
            role=role if role else "element",
            tag=info.tag,
            parent=info.owner,
            label=info.element.get("data-ph-label"),
            source=info.element.get("data-ph-source"),
            edge_from=info.element.get("data-ph-from"),
            edge_to=info.element.get("data-ph-to"),
            attrs={k: v for k in KEPT_ATTRS if (v := info.element.get(k)) is not None},
            element_index=info.index,
        )
    scene.duplicate_ids = sorted(i for i, n in counts.items() if n > 1)
    exact = scene.geometry == "exact"
    by_index = {info.index: info for info in infos}

    for info in infos:
        # Approximate object boxes are unions of their rendered descendants;
        # exact boxes are replaced below by the element's own measured box.
        # <svg> elements are skipped: their measured box is the viewport, not
        # drawn content.
        if info.box is not None and info.tag != "svg":
            for object_id in info.chain:
                if (obj := scene.objects.get(object_id)) is not None:
                    obj.bbox = (
                        info.box if obj.bbox is None else obj.bbox.union(info.box)
                    )
        if info.tag == "text" and info.text:
            run = TextRun(
                text=info.text,
                bbox=info.box,
                font_size=info.font_size,
                owner=info.owner,
                element_index=info.index,
            )
            scene.texts.append(run)
            # Every enclosing object collects the text and its smallest size;
            # labels below use only directly owned text.
            for object_id in info.chain:
                if (obj := scene.objects.get(object_id)) is not None:
                    obj.texts.append(info.text)
                    if obj.min_font_size is None or info.font_size < obj.min_font_size:
                        obj.min_font_size = info.font_size

    own_texts: dict[str, list[str]] = {}
    for run in scene.texts:
        if run.owner:
            own_texts.setdefault(run.owner, []).append(run.text)
    for obj in scene.objects.values():
        if exact and (own := by_index.get(obj.element_index)) and own.box is not None:
            obj.bbox = own.box
        if obj.label is None and obj.id in own_texts:
            # Derive labels from directly owned text only, not from nested objects.
            obj.label = " ".join(own_texts[obj.id])
        if obj.role in ("node", "panel", "group", "legend"):
            obj.frame = _frame_of(obj, infos, by_index)
        if obj.role == "edge":
            # The first line-like shape inside the edge, in document order.
            obj.endpoints = next(
                (info.line for info in infos if obj.id in info.chain and info.line),
                None,
            )


def _frame_of(
    obj: SceneObject, infos: list[_Info], by_index: dict[int, _Info]
) -> BBox | None:
    """Box of the shape that frames ``obj``, or ``None``.

    In order of preference: the first element marked ``data-ph-frame``
    anywhere inside the object (nested objects included), the object's own
    element when it is a shape, then the first shape without a role that the
    object directly owns.
    """
    for info in infos:
        if (
            obj.id in info.chain
            and info.element.get("data-ph-frame") is not None
            and info.box
        ):
            return info.box
    own = by_index.get(obj.element_index)
    if own is not None and own.tag in FRAME_TAGS:
        return own.box
    for info in infos:
        if info.owner == obj.id and info.tag in FRAME_TAGS and info.box is not None:
            if info.element.get(ROLE_ATTR) is None:
                return info.box
    return None


# ---------------------------------------------------------------------------
# Geometry estimation
# ---------------------------------------------------------------------------

#: Text properties that descendants inherit unless they set their own.
_INHERITED = {
    "font-size",
    "text-anchor",
    "dominant-baseline",
    "font-family",
    "font-weight",
}


def _style(element: ET.Element) -> dict[str, str]:
    """Presentation attributes, overridden by inline ``style`` declarations.

    Rules from ``<style>`` elements and classes are not applied.
    """
    style: dict[str, str] = {}
    for key in (
        "font-size",
        "text-anchor",
        "dominant-baseline",
        "display",
        "font-family",
        "font-weight",
    ):
        if (value := element.get(key)) is not None:
            style[key] = value.strip()
    for part in (element.get("style") or "").split(";"):
        if ":" in part:
            key, value = part.split(":", 1)
            style[key.strip()] = value.strip()
    return style


def _length(value: str | None, *, em: float = DEFAULT_FONT_SIZE) -> float | None:
    """Convert an SVG length to user units (CSS px, 96 per inch).

    ``em`` and ``rem`` resolve against ``em``; percentages and unparseable
    values give ``None``; unknown units are read as px.
    """
    if value is None:
        return None
    value = value.strip()
    match = _NUMBER.match(value)
    if not match or value.endswith("%"):
        return None
    number = float(match.group(0))
    unit = value[match.end() :].strip()
    factors = {
        "": 1.0,
        "px": 1.0,
        "pt": 4 / 3,
        "pc": 16.0,
        "mm": 96 / 25.4,
        "cm": 96 / 2.54,
        "in": 96.0,
    }
    if unit in ("em", "rem"):
        return number * em
    return number * factors.get(unit, 1.0)


def _font_size(value: str | None, inherited: float) -> float:
    if value is None:
        return inherited
    size = _length(value, em=inherited)
    return size if size else inherited


def _element_transform(element: ET.Element, tag: str) -> Affine:
    """Local transform: ``transform``, plus ``x``/``y`` for a nested ``<svg>``.

    A nested ``<svg>``'s own viewBox scaling is not modeled.
    """
    transform = parse_transform(element.get("transform"))
    if tag == "svg":
        x, y = _length(element.get("x")) or 0.0, _length(element.get("y")) or 0.0
        transform = transform @ Affine(e=x, f=y)
    return transform


def _numbers(value: str | None) -> list[float]:
    return [float(v) for v in _NUMBER.findall(value or "")]


def _geometry(
    element: ET.Element,
    tag: str,
    ctm: Affine,
    font_size: float,
    style: dict[str, str],
    warnings: list[str],
) -> tuple[
    BBox | None, tuple[tuple[float, float], tuple[float, float]] | None, str | None
]:
    """Estimate an element's canvas box, its endpoints if line-like, and its text."""
    get = element.get
    local: BBox | None = None
    points: list[tuple[float, float]] = []
    if tag in ("rect", "image", "foreignObject", "use"):
        width, height = _length(get("width")), _length(get("height"))
        if width is not None and height is not None:
            local = BBox(
                _length(get("x")) or 0.0, _length(get("y")) or 0.0, width, height
            )
        elif tag == "rect":
            warnings.append(f"<rect id={get('id')!r}> has no absolute width/height")
    elif tag == "circle":
        r = _length(get("r")) or 0.0
        cx, cy = _length(get("cx")) or 0.0, _length(get("cy")) or 0.0
        local = BBox(cx - r, cy - r, 2 * r, 2 * r)
    elif tag == "ellipse":
        rx, ry = _length(get("rx")) or 0.0, _length(get("ry")) or 0.0
        cx, cy = _length(get("cx")) or 0.0, _length(get("cy")) or 0.0
        local = BBox(cx - rx, cy - ry, 2 * rx, 2 * ry)
    elif tag == "line":
        points = [
            (_length(get("x1")) or 0.0, _length(get("y1")) or 0.0),
            (_length(get("x2")) or 0.0, _length(get("y2")) or 0.0),
        ]
    elif tag in ("polyline", "polygon"):
        values = _numbers(get("points"))
        points = list(zip(values[0::2], values[1::2], strict=False))
    elif tag == "path":
        points = path_points(get("d") or "")
    elif tag == "text":
        return _text_geometry(element, ctm, font_size, style)

    if points:
        local = BBox.from_points(points)
    box = ctm.apply_box(local) if local is not None else None
    line = None
    if tag in LINE_TAGS and len(points) >= 2:
        line = (ctm.apply(*points[0]), ctm.apply(*points[-1]))
    return box, line, None


def path_points(d: str) -> list[tuple[float, float]]:
    """Return the vertices and control points of path data.

    Bézier control points bound their curve, so the box of these points
    encloses it; an arc adds only its end point, so its bulge can extend past
    that box. Parsing stops at the first malformed segment.
    """
    tokens = _PATH_TOKEN.findall(d)
    points: list[tuple[float, float]] = []
    x = y = start_x = start_y = 0.0
    command: str | None = None
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token.isalpha():
            command = token
            i += 1
            if command in "Zz":
                x, y = start_x, start_y
                points.append((x, y))
            continue
        if command is None:
            break
        upper = command.upper()
        arity = _PATH_ARITY[upper]
        chunk = tokens[i : i + arity]
        if arity == 0 or len(chunk) < arity or any(t.isalpha() for t in chunk):
            break
        values = [float(v) for v in chunk]
        i += arity
        relative = command.islower()
        # Every coordinate of a relative segment, control points included, is
        # an offset from the current point at the start of the segment.
        ox, oy = (x, y) if relative else (0.0, 0.0)
        if upper == "H":
            x = values[0] + (x if relative else 0.0)
            points.append((x, y))
        elif upper == "V":
            y = values[0] + (y if relative else 0.0)
            points.append((x, y))
        elif upper == "A":
            x, y = values[5] + ox, values[6] + oy
            points.append((x, y))
        else:
            pairs = list(zip(values[0::2], values[1::2], strict=False))
            for px, py in pairs:
                points.append((px + ox, py + oy))
            x, y = pairs[-1][0] + ox, pairs[-1][1] + oy
            if upper == "M":
                start_x, start_y = x, y
                # Extra coordinate pairs after a moveto are implicit linetos.
                command = "l" if relative else "L"
    return points


def _char_width(char: str) -> float:
    """Advance width of a character in em, by character class."""
    code = ord(char)
    if char.isspace():
        return 0.28
    # CJK, Hangul syllables, and full-width forms are one em wide.
    if 0x2E80 <= code <= 0x9FFF or 0xAC00 <= code <= 0xD7AF or 0xFF00 <= code <= 0xFFEF:
        return 1.0
    if char in "il.,:;|!'`()[]{}":
        return 0.3
    if char in "mwMW@%":
        return 0.86
    if char.isupper():
        return 0.66
    if char.isdigit():
        return 0.56
    return 0.52


def estimate_text_width(text: str, font_size: float) -> float:
    """Estimate rendered width from character classes (sans-serif averages)."""
    return sum(_char_width(char) for char in text) * font_size


def _text_geometry(
    element: ET.Element, ctm: Affine, font_size: float, style: dict[str, str]
) -> tuple[BBox | None, None, str | None]:
    """Estimate the canvas box and the text of a ``<text>`` element.

    The element's own position starts the first line. A child with ``x``,
    ``y``, or ``dy`` starts a new line; other children continue the current
    one. Only the first value of a coordinate list is used. Child font sizes
    shape only this estimate: the run's recorded font size is the element's
    own (see :func:`_collect`).
    """
    x = (_numbers(element.get("x")) or [0.0])[0] + (
        _numbers(element.get("dx")) or [0.0]
    )[0]
    y = (_numbers(element.get("y")) or [0.0])[0] + (
        _numbers(element.get("dy")) or [0.0]
    )[0]
    # Each line is [x, y, font size, text] in the element's user units.
    lines: list[list] = [[x, y, font_size, element.text or ""]]
    for child in element:
        if not isinstance(child.tag, str):
            continue
        child_style = _style(child)
        size = _font_size(child_style.get("font-size"), font_size)
        text = "".join(child.itertext())
        starts_line = any(child.get(k) is not None for k in ("x", "y", "dy"))
        if starts_line:
            line_x = (_numbers(child.get("x")) or [lines[-1][0]])[0]
            if child.get("y") is not None:
                line_y = _numbers(child.get("y"))[0]
            else:
                line_y = lines[-1][1]
            dy = child.get("dy")
            if dy is not None:
                line_y += _length(dy, em=size) or 0.0
            lines.append([line_x, line_y, size, text])
        else:
            lines[-1][3] += text
            lines[-1][2] = min(lines[-1][2], size)
        if child.tail:
            lines[-1][3] += child.tail
    anchor = style.get("text-anchor", "start")
    baseline = style.get("dominant-baseline", "auto")
    box: BBox | None = None
    texts: list[str] = []
    for line_x, line_y, size, raw in lines:
        content = " ".join(raw.split())
        if not content:
            continue
        texts.append(content)
        width = estimate_text_width(content, size)
        left = (
            line_x - width / 2
            if anchor == "middle"
            else line_x - width
            if anchor == "end"
            else line_x
        )
        # Vertical extent assumes an ascent of about 0.8 em above an alphabetic
        # baseline and a line box of 1.05 em.
        if baseline in ("middle", "central"):
            top = line_y - 0.6 * size
        elif baseline in ("hanging", "text-before-edge"):
            top = line_y
        else:
            top = line_y - 0.8 * size
        line_box = BBox(left, top, width, 1.05 * size)
        box = line_box if box is None else box.union(line_box)
    if box is None:
        return None, None, None
    return ctm.apply_box(box), None, " / ".join(texts)


def semantic_role_ok(role: str) -> bool:
    """Whether ``role`` is one of the documented roles."""
    return role in SEMANTIC_ROLES
