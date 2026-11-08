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
INDEX_ATTR = "data-ph-idx"
ROLE_ATTR = "data-ph-role"

for _prefix, _uri in {
    "": SVG_NS,
    "xlink": XLINK_NS,
    "inkscape": "http://www.inkscape.org/namespaces/inkscape",
    "sodipodi": "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd",
}.items():
    ET.register_namespace(_prefix, _uri)

NON_RENDERED = {
    "defs", "marker", "clipPath", "mask", "pattern", "linearGradient",
    "radialGradient", "symbol", "style", "script", "title", "desc",
    "metadata", "filter",
}  # fmt: skip
FRAME_TAGS = {"rect", "circle", "ellipse", "polygon", "path"}
LINE_TAGS = {"line", "polyline", "path"}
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
DEFAULT_FONT_SIZE = 16.0


class SvgParseError(ValueError):
    """The source is not well-formed SVG."""


def local_name(tag: str) -> str:
    """Strip an XML namespace from a tag name."""
    return tag.rsplit("}", 1)[-1]


def parse_tree(text: str) -> ET.Element:
    """Parse SVG text into an element tree, keeping comments."""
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
    """Return a copy of the source with ``data-ph-idx`` on every element."""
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
    """Return the canvas in user units (from ``viewBox`` or ``width``/``height``)."""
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
    index: int
    element: ET.Element
    tag: str
    ctm: Affine
    font_size: float
    #: Nearest ancestor (excluding self) that carries a role and an id.
    owner: str | None
    #: IDs of this element and all its ancestors that have one.
    chain: tuple[str, ...]
    box: BBox | None
    line: tuple[tuple[float, float], tuple[float, float]] | None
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
    root_ctm = Affine(e=-canvas.x, f=-canvas.y)
    infos = _collect(root, root_ctm, warnings)
    if exact_boxes:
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
        child_owner = element_id if (element_id and element.get(ROLE_ATTR)) else owner
        if tag == "text":
            return
        for child in element:
            visit(child, ctm, size, merged, child_owner, own_chain)

    visit(root, root_ctm, DEFAULT_FONT_SIZE, {}, None, ())
    return infos


def _build_objects(scene: Scene, infos: list[_Info]) -> None:
    counts: Counter[str] = Counter()
    for info in infos:
        if info.tag == "image":
            href = info.element.get("href") or info.element.get(f"{{{XLINK_NS}}}href")
            if href:
                scene.assets.append(href)
        element_id = info.element.get("id")
        role = info.element.get(ROLE_ATTR)
        if role and not element_id:
            scene.unnamed_semantic.append(f"<{info.tag}> #{info.index}")
            continue
        if not element_id:
            continue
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
            obj.endpoints = next(
                (info.line for info in infos if obj.id in info.chain and info.line),
                None,
            )


def _frame_of(
    obj: SceneObject, infos: list[_Info], by_index: dict[int, _Info]
) -> BBox | None:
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

_INHERITED = {
    "font-size",
    "text-anchor",
    "dominant-baseline",
    "font-family",
    "font-weight",
}


def _style(element: ET.Element) -> dict[str, str]:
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
    """Return the vertices and control points of path data (a conservative outline)."""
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
                command = "l" if relative else "L"
    return points


def _char_width(char: str) -> float:
    code = ord(char)
    if char.isspace():
        return 0.28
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
    x = (_numbers(element.get("x")) or [0.0])[0] + (
        _numbers(element.get("dx")) or [0.0]
    )[0]
    y = (_numbers(element.get("y")) or [0.0])[0] + (
        _numbers(element.get("dy")) or [0.0]
    )[0]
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
