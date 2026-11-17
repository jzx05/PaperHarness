"""Vector icons: found in a local folder or fetched from a CDN, recolored to fit.

Lucide and Tabler ship no pip package, so icons come from two places, local
first:

1. ``<home>/icons/<set>/<name>.svg``: icons the user put there, any set;
2. the CDN (jsDelivr, at the pinned package versions of :data:`ICON_SETS`),
   cached under ``<home>/cache/icons/<set>/``, so an icon is fetched once.

Icons are untrusted input: :func:`icon_element` keeps only plain shape
elements and drawing attributes, and paints every ``currentColor`` the
figure's color, so an icon matches the outlines around it.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from paperharness.canvas.svg import SVG_NS, local_name
from paperharness.utils.config import home_dir
from paperharness.utils.io import read_json, write_json_atomic, write_text_atomic
from paperharness.utils.logging import get_logger

logger = get_logger("icons")

TIMEOUT_S = 30.0
#: Elements an icon may hold; anything else (scripts, links, foreign content)
#: is dropped.
SHAPES = {
    "svg",
    "g",
    "path",
    "circle",
    "ellipse",
    "line",
    "polyline",
    "polygon",
    "rect",
}
#: Attributes kept on those elements: geometry and paint, nothing that loads
#: or runs.
ATTRIBUTES = {
    "viewBox", "d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2",
    "width", "height", "points", "fill", "stroke", "stroke-width",
    "stroke-linecap", "stroke-linejoin", "fill-rule", "clip-rule", "opacity",
    "transform",
}  # fmt: skip
NAME = re.compile(r"[a-z0-9][a-z0-9-]*")


@dataclass(frozen=True)
class IconSet:
    """An icon set on the CDN: the npm package, pinned, and its icon folder."""

    package: str
    folder: str

    def url(self, name: str) -> str:
        return f"https://cdn.jsdelivr.net/npm/{self.package}/{self.folder}/{name}.svg"

    @property
    def listing(self) -> str:
        return (
            f"https://data.jsdelivr.com/v1/packages/npm/{self.package}?structure=flat"
        )


#: The CDN's icon sets. Both draw with ``stroke="currentColor"`` on a 24-unit grid.
ICON_SETS = {
    "lucide": IconSet("lucide-static@0.460.0", "icons"),
    "tabler": IconSet("@tabler/icons@3.24.0", "icons/outline"),
}


class IconLibrary:
    """Icons by ``<set>/<name>``, from the local folder, the cache, or the CDN."""

    def __init__(
        self,
        local_dir: Path,
        cache_dir: Path,
        *,
        online: bool = True,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._local = local_dir
        self._cache = cache_dir
        self._online = online
        self._transport = transport

    @classmethod
    def from_config(cls, config: Mapping[str, Any]) -> IconLibrary:
        """The user's library: ``<home>/icons``, cached downloads under
        ``<home>/cache/icons``, and the CDN unless ``[icons] online = false``."""
        home = home_dir()
        return cls(
            home / "icons",
            home / "cache" / "icons",
            online=bool(config.get("icons", {}).get("online", True)),
        )

    def search(self, query: str, limit: int = 20) -> list[str]:
        """Icons whose name holds every word of ``query``, local ones first."""
        words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]
        found = [
            ref
            for ref in self._local_refs() + self._online_refs()
            if all(word in ref.split("/", 1)[1] for word in words)
        ]
        return list(dict.fromkeys(found))[:limit]

    def svg(self, ref: str) -> tuple[str, str]:
        """The icon's SVG text and where it came from (a path or a URL).

        Raises:
            ValueError: If ``ref`` is malformed or no such icon exists.
        """
        icon_set, _, name = ref.partition("/")
        if not NAME.fullmatch(icon_set) or not NAME.fullmatch(name):
            raise ValueError(f"an icon is <set>/<name>, e.g. lucide/database: {ref!r}")
        for path in (
            self._local / icon_set / f"{name}.svg",
            self._cache / icon_set / f"{name}.svg",
        ):
            if path.is_file():
                return path.read_text(encoding="utf-8"), str(path)
        source = ICON_SETS.get(icon_set)
        if source is None or not self._online:
            raise ValueError(f"no icon {ref}; find one with find_icons")
        url = source.url(name)
        response = self._get(url)
        if response.status_code != 200:
            raise ValueError(f"no icon {ref} (HTTP {response.status_code})")
        write_text_atomic(self._cache / icon_set / f"{name}.svg", response.text)
        return response.text, url

    def _local_refs(self) -> list[str]:
        if not self._local.is_dir():
            return []
        return sorted(
            f"{path.parent.name}/{path.stem}" for path in self._local.glob("*/*.svg")
        )

    def _online_refs(self) -> list[str]:
        """Every icon of the CDN sets, from a listing fetched once and cached."""
        refs = []
        for name, icon_set in ICON_SETS.items():
            index = self._cache / name / "index.json"
            if not index.is_file() and self._online:
                try:
                    response = self._get(icon_set.listing)
                    response.raise_for_status()
                except httpx.HTTPError as exc:
                    logger.warning("cannot list the %s icons: %s", name, exc)
                    continue
                prefix = f"/{icon_set.folder}/"
                names = sorted(
                    item["name"][len(prefix) : -4]
                    for item in response.json().get("files", [])
                    if item["name"].startswith(prefix) and item["name"].endswith(".svg")
                )
                write_json_atomic(index, names)
            if index.is_file():
                refs += [f"{name}/{icon}" for icon in read_json(index)]
        return refs

    def _get(self, url: str) -> httpx.Response:
        with httpx.Client(timeout=TIMEOUT_S, transport=self._transport) as client:
            return client.get(url, follow_redirects=True)


def icon_element(
    svg: str,
    *,
    element_id: str,
    source: str,
    box: tuple[float, float, float, float],
    color: str,
) -> str:
    """The icon as a nested ``<svg>`` filling ``box`` (x, y, w, h in canvas
    units), painted ``color``, with ``ph-source`` naming where it came from.

    Raises:
        ValueError: If ``svg`` is not an SVG document.
    """
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        raise ValueError(f"the icon is not SVG: {exc}") from exc
    if local_name(root.tag) != "svg":
        raise ValueError("the icon is not SVG")
    clean = _clean(root, color)
    x, y, width, height = box
    clean.attrib.update(
        id=element_id,
        x=f"{x:g}",
        y=f"{y:g}",
        width=f"{width:g}",
        height=f"{height:g}",
    )
    clean.set("ph-source", source)
    clean.attrib.setdefault("viewBox", "0 0 24 24")
    return ET.tostring(clean, encoding="unicode")


def _clean(element: ET.Element, color: str) -> ET.Element:
    """A copy of ``element`` with only :data:`SHAPES` and :data:`ATTRIBUTES`."""
    copy = ET.Element(f"{{{SVG_NS}}}{local_name(element.tag)}")
    for key, value in element.attrib.items():
        if key in ATTRIBUTES:
            copy.set(key, color if value == "currentColor" else value)
    for child in element:
        if local_name(child.tag) in SHAPES:
            copy.append(_clean(child, color))
    return copy
