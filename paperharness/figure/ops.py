"""Edit operations on stable object IDs: attributes and typeset formulas.

Each operation parses the SVG source, changes only the elements it addresses,
and writes the tree back. Everything else comes out as a parse-and-serialize
round trip leaves it: element order, attribute order, and comments survive;
the XML declaration, DOCTYPE, and processing instructions are dropped, and
quoting, attribute spacing, and character references are normalized. The
toolkit renders and checks the result like any other edit. The agent edits
the file directly for everything else: since the compiler writes the first
draft, object-by-object construction tools went unused and were removed
(2026-11-18).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict, Field

from paperharness.canvas.svg import (
    OWNER_ATTR,
    XLINK_NS,
    find_by_id,
    parse_tree,
    serialize,
)
from paperharness.figure.layers import text_layer
from paperharness.fonts import (
    get_font_set,
    normalize_latex,
    place_formula,
    render_formulas,
)
from paperharness.tools.base import ToolResult, tool, tool_error

if TYPE_CHECKING:
    from paperharness.figure.toolkit import FigureToolkit

#: Attributes ``set_attributes`` refuses: ``id`` is the object's identity across
#: revisions, and ``ph-idx`` is reserved for mapping browser measurements
#: back to elements.
PROTECTED_ATTRIBUTES = {"id", "ph-idx"}


class FormulaPlacement(BaseModel):
    """Where one formula goes, for :meth:`FigureOps.place_formulas`."""

    model_config = ConfigDict(extra="forbid")

    latex: str = Field(
        min_length=1,
        description="The LaTeX exactly as written in the spec label, without the "
        "dollars, e.g. `\\hat{x}_t`.",
    )
    into: str = Field(
        description="Id of the element it goes into: the component's node group, "
        "or for a relation's formula the edge or a label group."
    )
    font_size: float = Field(
        gt=0,
        description="Font size, in canvas units, of the text beside it; the formula "
        "is scaled so its letters and strokes match that text.",
    )
    x: float = Field(description="Left edge, in canvas units.")
    y: float = Field(description="Top edge, in canvas units.")


def _namespace(root: ET.Element) -> str:
    """The document's namespace, or ``""`` for bare SVG; new elements join it."""
    return root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else ""


def _tag(root: ET.Element, name: str) -> str:
    namespace = _namespace(root)
    return f"{{{namespace}}}{name}" if namespace else name


def parse_fragment(root: ET.Element, text: str) -> ET.Element:
    """Parse one SVG element (a formula, an icon) into the document's namespace."""
    namespace = _namespace(root)
    default = f' xmlns="{namespace}"' if namespace else ""
    wrapper = f'<svg{default} xmlns:xlink="{XLINK_NS}">{text}</svg>'
    return ET.fromstring(wrapper)[0]


class FigureOps:
    """Edit operations on the source of a figure toolkit's pack."""

    def __init__(self, toolkit: FigureToolkit) -> None:
        self._toolkit = toolkit

    def load(self) -> ET.Element:
        """The source as a tree; refused while the layout awaits its compile."""
        pack = self._toolkit.pack
        if pack.awaiting_layout:
            # Edits now would be overwritten by the compiled figure.svg.
            # ``PermissionError`` becomes a structured tool error, as for
            # protected files.
            raise PermissionError(
                "submit layout.json first: submit_layout writes figure.svg"
            )
        return parse_tree(pack.read_source())

    def save(self, root: ET.Element) -> None:
        self._toolkit.pack.write_source(serialize(root))

    @tool
    def set_attributes(self, id: str, attributes: dict[str, str]) -> ToolResult:
        """Set SVG attributes on an object (empty value removes the attribute), e.g. fill, stroke, font-size, transform.

        Args:
            id: Object ID.
            attributes: Attribute names to values; 'id' cannot be changed.
        """
        if blocked := PROTECTED_ATTRIBUTES & set(attributes):
            return tool_error("protected_attribute", f"cannot set {sorted(blocked)}")
        root = self.load()
        element = find_by_id(root, id)
        if element is None:
            return tool_error("unknown_id", f"no element with id {id!r}")
        for name, value in attributes.items():
            if value == "":
                element.attrib.pop(name, None)
            else:
                element.set(name, value)
        self.save(root)
        return ToolResult(data={"changed": [id]})

    @tool
    def place_formulas(self, formulas: list[FormulaPlacement]) -> ToolResult:
        """Typeset formulas of the spec's labels in the figure's font and put each into its element as a vector fragment.

        Write the figure's shapes and words first, then place every `$...$` of the spec with one call; the fragments go straight into figure.svg, so never copy them by hand. Placing a formula again in the same element replaces it: call again with new `x` and `y` to move it. Keep the fragments (nested `<svg ph-formula=...>`) when you edit the file, and never edit their paths or ids: the gate finds each formula by its ids, so math drawn with `<text>` does not count. If you rewrite the whole file, place the formulas again.

        Args:
            formulas: The formulas to place, in one call.
        """
        pack = self._toolkit.pack
        root = self.load()
        font = get_font_set(pack.options.font).name
        # All or nothing: a typo in one formula must not leave the others half placed.
        problems: list[str] = []
        placements: list[tuple[ET.Element, ET.Element]] = []
        report: list[dict[str, Any]] = []
        results = render_formulas(
            (item.latex for item in formulas),
            font_set=font,
            cache_dir=pack.formula_cache_dir,
        )
        for item in formulas:
            target = find_by_id(root, item.into)
            if target is None:
                problems.append(f"{item.latex}: no element with id {item.into!r}")
                continue
            result = results[normalize_latex(item.latex)]
            if result.error:
                problems.append(f"{item.latex}: {result.error}")
                continue
            fragment, width, height = place_formula(
                result, latex=item.latex, font_size=item.font_size, x=item.x, y=item.y
            )
            placements.append((target, parse_fragment(root, fragment)))
            report.append(
                {
                    "latex": item.latex,
                    "into": item.into,
                    "width": width,
                    "height": height,
                }
            )
        if problems:
            return tool_error("place_failed", "; ".join(problems))
        layer = text_layer(root)
        for target, element in placements:
            # Formulas are text: they go in the top layer, owned by their
            # element. ``ph-formula`` holds the normalized LaTeX, so the same
            # formula placed again for one element replaces the earlier copy.
            owner, key = target.get("id"), element.get("ph-formula")
            for child in list(layer):
                if child.get(OWNER_ATTR) == owner and child.get("ph-formula") == key:
                    layer.remove(child)
            element.set(OWNER_ATTR, owner)
            layer.append(element)
        self.save(root)
        return ToolResult(data={"placed": report, "font": font})
