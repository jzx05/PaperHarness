"""Object-level diff between two scenes, keyed by stable IDs.

``diff_revisions`` uses it to show what changed between two revisions: which
objects were added, removed, or changed, and which fields changed.

An object counts as changed only when its *own* content changes: its
attributes, its directly owned text, or its own frame (or box when it has no
frame). A group whose member node was renamed is not itself changed, so a
diff names the objects that actually changed rather than their containers.
HTML scenes record no text runs, so there an object's whole text is compared.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from paperharness.canvas.geometry import BBox
from paperharness.canvas.scene import Scene, SceneObject


@dataclass
class SceneDiff:
    """Objects added, removed, and changed between a base and a target scene."""

    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    #: Changed object ID to the names of the changed fields: ``role``, ``tag``,
    #: ``label``, ``parent``, ``edge_from``, ``edge_to``, ``source``, ``style``
    #: (presentation attributes), ``geometry`` (frame, else box), ``texts``.
    changed: dict[str, list[str]] = field(default_factory=dict)
    unchanged: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable summary; unchanged objects are only counted."""
        return {
            "added": self.added,
            "removed": self.removed,
            "changed": self.changed,
            "unchanged_count": len(self.unchanged),
        }


def diff_scenes(base: Scene, target: Scene, *, tolerance: float = 0.5) -> SceneDiff:
    """Compare two scenes object by object.

    Args:
        base: Scene to compare from.
        target: Scene to compare to.
        tolerance: Geometry changes up to this many canvas units are ignored.

    Returns:
        The diff. Plain ``element`` objects take part like semantic ones.
    """
    own_before, own_after = _own_texts(base), _own_texts(target)
    diff = SceneDiff()
    for object_id, before in base.objects.items():
        after = target.objects.get(object_id)
        if after is None:
            diff.removed.append(object_id)
            continue
        fields = _changed_fields(before, after, tolerance)
        texts_before = (
            before.texts if own_before is None else own_before.get(object_id, [])
        )
        texts_after = after.texts if own_after is None else own_after.get(object_id, [])
        if texts_before != texts_after:
            fields.append("texts")
        if fields:
            diff.changed[object_id] = fields
        else:
            diff.unchanged.append(object_id)
    diff.added = [
        object_id for object_id in target.objects if object_id not in base.objects
    ]
    return diff


def _own_texts(scene: Scene) -> dict[str, list[str]] | None:
    """Text grouped by nearest owning object; ``None`` when the scene has no text runs (HTML)."""
    if not scene.texts:
        return None
    owned: dict[str, list[str]] = {}
    for run in scene.texts:
        if run.owner:
            owned.setdefault(run.owner, []).append(run.text)
    return owned


def _changed_fields(
    before: SceneObject, after: SceneObject, tolerance: float
) -> list[str]:
    fields: list[str] = []
    for name in ("role", "tag", "label", "parent", "edge_from", "edge_to", "source"):
        if getattr(before, name) != getattr(after, name):
            fields.append(name)
    if before.attrs != after.attrs:
        fields.append("style")
    if _moved(before.frame or before.bbox, after.frame or after.bbox, tolerance):
        fields.append("geometry")
    return fields


def _moved(a: BBox | None, b: BBox | None, tolerance: float) -> bool:
    """Whether x, y, w, or h differ by more than ``tolerance``, or only one box exists."""
    if a is None or b is None:
        return (a is None) != (b is None)
    return any(
        abs(p - q) > tolerance for p, q in zip(a.to_list(3), b.to_list(3), strict=True)
    )
