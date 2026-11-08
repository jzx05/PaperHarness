"""HTML (poster) scenes: browser probe scripts and a structure-only fallback parser.

Posters are single HTML files. The element marked ``data-ph-canvas`` is the
page; elements with ``data-ph-role`` and ``id`` are objects (panels, figures,
titles). With a browser, :data:`HTML_PROBE_JS` measures boxes, overflow, and
font sizes; without one, :func:`parse_html_structure` recovers structure only.
"""

from __future__ import annotations

import json
from html.parser import HTMLParser
from typing import Any

from paperharness.canvas.geometry import BBox
from paperharness.canvas.scene import Scene, SceneObject

_OVERFLOW_ROLES = ("panel", "figure", "title", "legend", "group", "node")

HTML_PROBE_JS = """
() => {
  const canvas = document.querySelector('[data-ph-canvas]') || document.body;
  const c = canvas.getBoundingClientRect();
  const overflowRoles = __OVERFLOW_ROLES__;
  const objects = [];
  const unnamed = [];
  for (const el of document.querySelectorAll('[data-ph-role], [id]')) {
    if (el === canvas) continue;
    const role = el.getAttribute('data-ph-role');
    if (role && !el.id) { unnamed.push('<' + el.tagName.toLowerCase() + '>'); continue; }
    if (!el.id) continue;
    const r = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    let minFont = null, count = 0;
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n && count < 400; n = walker.nextNode()) {
      if (!n.textContent.trim() || !n.parentElement) continue;
      const size = parseFloat(getComputedStyle(n.parentElement).fontSize);
      if (minFont === null || size < minFont) minFont = size;
      count++;
    }
    const block = style.display !== 'inline' && el.clientHeight > 0;
    const overflow = Boolean(role && overflowRoles.includes(role) && block &&
      (el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1));
    const parent = el.parentElement ? el.parentElement.closest('[data-ph-role][id]') : null;
    const heading = el.querySelector('h1, h2, h3, h4, figcaption');
    objects.push({
      id: el.id, role: role || 'element', tag: el.tagName.toLowerCase(),
      bbox: [r.left - c.left, r.top - c.top, r.width, r.height],
      parent: parent ? parent.id : null,
      label: el.getAttribute('data-ph-label') || (heading ? heading.textContent.trim() : null),
      text: (el.innerText || '').slice(0, 400),
      min_font_size: minFont, overflow: role ? overflow : null,
      source: el.getAttribute('data-ph-source'),
    });
  }
  const assets = [], broken = [];
  for (const img of document.querySelectorAll('img, object, embed')) {
    const src = img.getAttribute('src') || img.getAttribute('data');
    if (src) assets.push(src);
    if (img.tagName === 'IMG' && img.complete && img.naturalWidth === 0) broken.push(src);
  }
  return {canvas: [c.width, c.height], objects, unnamed, assets, broken_assets: broken};
}
""".replace("__OVERFLOW_ROLES__", json.dumps(list(_OVERFLOW_ROLES)))

HTML_OVERLAY_JS = """
() => {
  const canvas = document.querySelector('[data-ph-canvas]') || document.body;
  const c = canvas.getBoundingClientRect();
  const colors = {panel: '#1f77b4', figure: '#2ca02c', title: '#9467bd', node: '#1f77b4', group: '#2ca02c'};
  const layer = document.createElement('div');
  layer.style.cssText = 'position:absolute;left:0;top:0;pointer-events:none;z-index:2147483647';
  for (const el of document.querySelectorAll('[data-ph-role][id]')) {
    const r = el.getBoundingClientRect();
    const color = colors[el.getAttribute('data-ph-role')] || '#ff7f0e';
    const box = document.createElement('div');
    box.style.cssText = `position:absolute;left:${r.left + scrollX}px;top:${r.top + scrollY}px;` +
      `width:${r.width}px;height:${r.height}px;outline:2px dashed ${color};`;
    const tag = document.createElement('span');
    tag.textContent = el.id;
    tag.style.cssText = `position:absolute;left:0;top:0;background:${color};color:#fff;` +
      'font:12px/1.2 monospace;padding:1px 3px';
    box.appendChild(tag);
    layer.appendChild(box);
  }
  document.body.appendChild(layer);
  return true;
}
"""


def scene_from_probe(probe: dict[str, Any]) -> Scene:
    """Build an exact-geometry scene from :data:`HTML_PROBE_JS` output."""
    width, height = probe.get("canvas", [0, 0])
    scene = Scene(
        kind="html", width=float(width), height=float(height), geometry="exact"
    )
    seen: set[str] = set()
    for item in probe.get("objects", []):
        object_id = item["id"]
        if object_id in seen:
            scene.duplicate_ids.append(object_id)
            continue
        seen.add(object_id)
        box = BBox.from_list(item["bbox"])
        text = " ".join((item.get("text") or "").split())
        scene.objects[object_id] = SceneObject(
            id=object_id,
            role=item.get("role") or "element",
            tag=item.get("tag", ""),
            bbox=box,
            frame=box
            if item.get("role") in ("panel", "group", "legend", "node")
            else None,
            label=item.get("label"),
            texts=[text] if text else [],
            parent=item.get("parent"),
            source=item.get("source"),
            min_font_size=item.get("min_font_size"),
            overflow=item.get("overflow"),
        )
    scene.unnamed_semantic = list(probe.get("unnamed", []))
    scene.assets = list(probe.get("assets", []))
    scene.duplicate_ids = sorted(set(scene.duplicate_ids))
    if broken := probe.get("broken_assets"):
        scene.warnings.append(f"images failed to load: {broken}")
    return scene


class _StructureParser(HTMLParser):
    _VOID = {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.scene = Scene(kind="html", width=0.0, height=0.0, geometry="none")
        self._stack: list[tuple[str, str | None]] = []
        self._seen: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        object_id, role = attributes.get("id"), attributes.get("data-ph-role")
        if tag in ("img", "object", "embed") and (
            src := attributes.get("src") or attributes.get("data")
        ):
            self.scene.assets.append(src)
        if "data-ph-canvas" in attributes:
            self.scene.width = float(attributes.get("data-ph-width") or 0)
            self.scene.height = float(attributes.get("data-ph-height") or 0)
        if role and not object_id:
            self.scene.unnamed_semantic.append(f"<{tag}>")
        elif object_id and "data-ph-canvas" not in attributes:
            if object_id in self._seen:
                self.scene.duplicate_ids.append(object_id)
            else:
                self._seen.add(object_id)
                parent = next((oid for _, oid in reversed(self._stack) if oid), None)
                self.scene.objects[object_id] = SceneObject(
                    id=object_id,
                    role=role or "element",
                    tag=tag,
                    parent=parent,
                    label=attributes.get("data-ph-label"),
                    source=attributes.get("data-ph-source"),
                )
        if tag not in self._VOID:
            semantic = object_id if (object_id and role) else None
            self._stack.append((tag, semantic))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index][0] == tag:
                del self._stack[index:]
                break

    def handle_data(self, data: str) -> None:
        text = " ".join(data.split())
        if not text:
            return
        for _, object_id in reversed(self._stack):
            if object_id:
                self.scene.objects[object_id].texts.append(text)
                break


def parse_html_structure(text: str) -> Scene:
    """Recover objects, text, and asset references from HTML without layout."""
    parser = _StructureParser()
    parser.feed(text)
    parser.close()
    scene = parser.scene
    scene.duplicate_ids = sorted(set(scene.duplicate_ids))
    for obj in scene.objects.values():
        if obj.label is None and obj.texts:
            obj.label = obj.texts[0]
    scene.warnings.append("no browser layout: geometry checks were skipped")
    return scene
