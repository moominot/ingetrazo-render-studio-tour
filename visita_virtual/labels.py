# SPDX-License-Identifier: GPL-3.0-or-later
"""Labels: 3D anchors in the model (position + text + icon) that the export projects onto every panorama that sees them.

A label is NOT a position on one panorama: it is a place of the model (where the person clicked). On export each anchor gets the
yaw/pitch it has from the eye of each point (``links.project_tags``: a ray against the geometry says whether that point sees it,
within a reasonable distance), and those angles are written to ``points[].tags`` of the manifest. So a label survives moving a
point and does not have to be put by hand in every panorama.

Where it lives: ``scene.plugin_data["ingetrazo_visita"]["labels"] = [{id, pos:[x,y,z], normal:[x,y,z]|None, text, icon}]``.
Every change is ONE undo step (``points.run``). The old ``tags`` field (``{point id: [tag]}``, already projected angles) stays
accepted as manual labels of one panorama.
"""
from __future__ import annotations

import math

from . import points as P

ICONS = ("info", "material", "door", "window", "light", "plant", "stairs", "star")
DEFAULT_ICON = "info"
#: A label farther than this (metres) from an eye is left out of that panorama (it would be a speck).
MAX_DIST = 15.0
#: Closer than this (metres) it would be on top of the viewer.
MIN_DIST = 0.4


# ---- Reading --------------------------------------------------------------------------
def _clean(raw) -> dict | None:
    if not isinstance(raw, dict) or not raw.get("id"):
        return None
    try:
        pos = [float(c) for c in raw["pos"]][:3]
        if len(pos) != 3 or not all(math.isfinite(c) for c in pos):
            return None
    except (KeyError, TypeError, ValueError):
        return None
    normal = raw.get("normal")
    try:
        normal = [float(c) for c in normal][:3] if normal is not None else None
        if normal is not None and (len(normal) != 3 or not all(math.isfinite(c) for c in normal)):
            normal = None
    except (TypeError, ValueError):
        normal = None
    icon = str(raw.get("icon") or DEFAULT_ICON)
    return {"id": str(raw["id"]), "pos": pos, "normal": normal, "text": str(raw.get("text") or ""),
            "icon": icon if icon in ICONS else DEFAULT_ICON}


def labels(scene) -> list:
    """The labels of the visit, as clean dicts (a copy)."""
    out = [_clean(r) for r in P.visit_data(scene).get("labels", []) or []]
    return [c for c in out if c]


def get(scene, label_id: str) -> dict | None:
    return next((x for x in labels(scene) if x["id"] == label_id), None)


def _next_id(scene) -> str:
    taken = {x["id"] for x in labels(scene)}
    n = 1
    while f"e{n}" in taken:
        n += 1
    return f"e{n}"


# ---- What a click on the model tells ---------------------------------------------------
def material_name(face, group=None) -> str:
    """The name of the material a face SHOWS (inside a painted group, the group's one for a default face), or ''."""
    try:
        from core.group import effective_material
        from core.materials import effective_attrs
        attrs = effective_attrs(getattr(face, "attrs", None) or {}, effective_material(group))
    except Exception:  # noqa: BLE001 - an old IngeTrazo without those: the face's own
        attrs = getattr(face, "attrs", None) or {}
    name = (attrs or {}).get("mat")
    return str(name).strip() if name else ""


def world_normal(face, group=None):
    """The outward normal of a face in world space as ``[x, y, z]``, or None when it cannot be told."""
    try:
        n = face.normal()
        m = getattr(group, "xform", None) if group is not None else None
        if m is not None:
            n = m.mapVector(n)
        length = math.sqrt(n.x() ** 2 + n.y() ** 2 + n.z() ** 2)
        if length < 1e-9:
            return None
        return [n.x() / length, n.y() / length, n.z() / length]
    except Exception:  # noqa: BLE001
        return None


def defaults_for(face, group=None) -> tuple:
    """``(text, icon)`` a new label on this face starts with: the material's name and the «material» icon, or empty text and «info»."""
    name = material_name(face, group) if face is not None else ""
    return (name, "material") if name else ("", DEFAULT_ICON)


# ---- Changing (one undo step each) ----------------------------------------------------
def _put(sc, items: list) -> None:
    P._put_data(sc, labels=items)


def _raw(sc) -> list:
    return [dict(x) for x in labels(sc)]


def add_label(history, scene, pos, normal=None, text: str = "", icon: str = DEFAULT_ICON) -> str | None:
    """A label at ``pos`` (metres). Returns its id (None when the step failed)."""
    made = {}

    def mutate(sc):
        items = _raw(sc)
        lid = _next_id(sc)
        items.append({"id": lid, "pos": [float(c) for c in pos],
                      "normal": [float(c) for c in normal] if normal is not None else None,
                      "text": str(text or ""), "icon": icon if icon in ICONS else DEFAULT_ICON})
        _put(sc, items)
        made["id"] = lid
    return made.get("id") if P.run(history, mutate) else None


def set_label(history, scene, label_id: str, text=None, icon=None) -> bool:
    cur = get(scene, label_id)
    if cur is None:
        return False
    icon = icon if icon in ICONS else None
    if (text is None or text == cur["text"]) and (icon is None or icon == cur["icon"]):
        return True                                            # nothing changes: no undo step

    def mutate(sc):
        items = _raw(sc)
        for it in items:
            if it["id"] == label_id:
                if text is not None:
                    it["text"] = str(text)
                if icon is not None:
                    it["icon"] = icon
        _put(sc, items)
    return P.run(history, mutate)


def remove_label(history, scene, label_id: str) -> bool:
    if get(scene, label_id) is None:
        return False
    return P.run(history, lambda sc: _put(sc, [x for x in _raw(sc) if x["id"] != label_id]))


# ---- Projection (export) ---------------------------------------------------------------
def project(points, anchors: list, geometry=None, max_dist: float = MAX_DIST, min_dist: float = MIN_DIST):
    """``(tags, seen_from)``: ``tags = {point id: [{yaw, pitch, text, icon, ...}]}`` for the manifest, and
    ``seen_from = {label id: [point ids]}`` (a label seen from none has an empty list).

    ``geometry``: whatever ``links.as_geometry`` takes (a scene, triangles, a file) or None (no occlusion test: every anchor in range)."""
    from . import links
    seen = {a["id"]: [] for a in anchors}
    if not points or not anchors:
        return {p.id: [] for p in points}, seen
    raw = links.project_tags(points, [dict(a, pos=tuple(a["pos"])) for a in anchors], geometry, max_dist=max_dist)
    tags = {}
    for p in points:
        out = []
        for t in raw.get(p.id, []):
            if t.get("dist", 0.0) < min_dist:
                continue
            a = anchors[t["anchor"]]
            seen[a["id"]].append(p.id)
            out.append({"yaw": t["yaw"], "pitch": t["pitch"], "text": a["text"], "icon": a["icon"]})
        tags[p.id] = out
    return tags, seen


def merge_manual(projected: dict, manual: dict | None) -> dict:
    """The projected tags plus the hand-made ones of the old ``tags`` field (``{point id: [tag]}``, already angles)."""
    out = {k: list(v) for k, v in (projected or {}).items()}
    for pid, items in (manual or {}).items():
        if pid in out:
            out[pid] += [dict(t) for t in items if isinstance(t, dict)]
    return out


def warnings_for(anchors: list, seen: dict) -> list:
    """``[(English text, values)]`` for the labels no panorama shows."""
    out = []
    for a in anchors:
        if not seen.get(a["id"]):
            out.append(("The label «{name}» is not seen from any point: it does not appear in the visit.",
                        {"name": a["text"] or a["id"]}))
    return out
