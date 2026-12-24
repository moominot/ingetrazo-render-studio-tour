# SPDX-License-Identifier: GPL-3.0-or-later
"""Labels: 3D anchors in the model (position + text + icon) that the export projects onto every panorama that sees them.

A label is NOT a position on one panorama: it is a place of the model (where the person clicked). On export each anchor gets the
yaw/pitch it has from the eye of each point (``links.project_tags``: a ray against the geometry says whether that point sees it,
within a reasonable distance), and those angles are written to ``points[].tags`` of the manifest. So a label survives moving a
point and does not have to be put by hand in every panorama.

Where it lives: ``scene.plugin_data["ingetrazo_visita"]["labels"] = [{id, pos:[x,y,z], normal:[x,y,z]|None, text, icon}]``.
``text`` is what the person wrote: plain text (several lines allowed) or a little HTML (``rich_text``); the export derives from it the
plain ``text`` and, when there is markup or more than one line, the cleaned ``html`` of the manifest's tags.
Every change is ONE undo step (``points.run``). The old ``tags`` field (``{point id: [tag]}``, already projected angles) stays
accepted as manual labels of one panorama.
"""
from __future__ import annotations

import math

from core.history import Command

from . import points as P, rich_text as R

#: Where the pictures of the labels are kept in the document: ``{sha1: "data:image/jpeg;base64,…"}``. A label only names them
#: (``images: [{id, ref, alt, w, h}]``, and ``[img id]`` in its text), so the visit's data stays small to copy at every undo step;
#: the store only grows (an undo finds the picture it needs).
MEDIA_KEY = "ingetrazo_visita_media"
ICONS = ("info", "material", "door", "window", "light", "plant", "stairs", "star",
         "lift", "arrow", "place", "furniture", "bed", "bath", "kitchen", "water")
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
    out = {"id": str(raw["id"]), "pos": pos, "normal": normal, "text": R._norm(raw.get("text")),
           "icon": icon if icon in ICONS else DEFAULT_ICON}
    images = _clean_images(raw.get("images"))
    if images:
        out["images"] = images                                 # (only a label that has pictures carries the key)
    if raw.get("visible") is False:
        out["visible"] = False                                 # (only a hidden label carries the key)
    return out


def _clean_images(raw) -> list:
    out, seen = [], set()
    for i in raw if isinstance(raw, list) else []:
        try:
            n = int(i["id"])
            ref = str(i["ref"])
            if n in seen or not ref:
                continue
            seen.add(n)
            out.append({"id": n, "ref": ref, "alt": str(i.get("alt") or "")[:R.MAX_ALT],
                        "w": max(0, int(i.get("w") or 0)), "h": max(0, int(i.get("h") or 0))})
        except (KeyError, TypeError, ValueError):
            continue
    return out


def media(scene) -> dict:
    """The pictures stored in the document (``{ref: data URI}``). Not a copy: do not change it."""
    store = (getattr(scene, "plugin_data", None) or {}).get(MEDIA_KEY)
    return store if isinstance(store, dict) else {}


def add_media(scene, data_uri: str) -> str:
    """Keep a picture in the document and return the name (``ref``) a label uses for it."""
    import hashlib
    ref = hashlib.sha1(data_uri.encode("ascii", "replace")).hexdigest()[:20]
    if not isinstance(scene.plugin_data.get(MEDIA_KEY), dict):
        scene.plugin_data[MEDIA_KEY] = {}
    scene.plugin_data[MEDIA_KEY].setdefault(ref, data_uri)
    return ref


def resolved_images(scene, label: dict) -> list:
    """The pictures of a label ready for :func:`rich_text.expand_images` (``[{id, src, alt, w, h}]``; one whose picture is lost is left out)."""
    store = media(scene)
    return [{"id": i["id"], "ref": i["ref"], "src": store[i["ref"]], "alt": i["alt"], "w": i["w"], "h": i["h"]}
            for i in label.get("images") or [] if i["ref"] in store]


def orphan_media(scene) -> list:
    """The names of the stored pictures that no label uses (hidden ones count as using theirs)."""
    used = {i["ref"] for a in labels(scene) for i in a.get("images") or []}
    return [r for r in media(scene) if r not in used]


class PruneMedia(Command):
    """Takes the unused pictures out of the document as ONE undo step that also puts them back: an older step that needs a picture
    (the undo of a label's removal, say) can only be reached by undoing this one first, so nothing is ever lost."""

    keeps_paint = True
    keeps_groups = True

    def __init__(self, refs) -> None:
        self.refs = list(refs)
        self._saved: dict = {}

    def do(self, scene) -> None:
        store = scene.plugin_data.get(MEDIA_KEY)
        if not isinstance(store, dict):
            return
        for r in self.refs:
            if r in store:
                self._saved[r] = store.pop(r)
        if not store:
            scene.plugin_data.pop(MEDIA_KEY, None)

    def undo(self, scene) -> None:
        if self._saved:
            if not isinstance(scene.plugin_data.get(MEDIA_KEY), dict):
                scene.plugin_data[MEDIA_KEY] = {}
            scene.plugin_data[MEDIA_KEY].update(self._saved)


def prune_media(history, scene) -> int:
    """Remove the pictures no label uses, undoably (see :class:`PruneMedia`); the number removed (no step when there are none)."""
    refs = orphan_media(scene)
    if not refs or not history.execute(PruneMedia(refs)):
        return 0
    return len(refs)


def with_media(scene, anchors: list) -> list:
    """The anchors with their pictures resolved (``media``), for the export."""
    return [dict(a, media=resolved_images(scene, a)) for a in anchors]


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


def world_normal(face, group=None, ray=None):
    """The normal of the side of a face the viewer is looking at, in world space as ``[x, y, z]``, or None when it cannot be told.

    The normal is rebuilt from the face as placed (a mirrored or stretched component would turn a mapped normal the wrong way).
    ``ray`` is the direction the click went along, from the eye into the model: a face has two sides and the label belongs to
    the one that was clicked, so the normal is turned against the ray. (Without it a label on the back of a face looked away from
    every point and was seen from none.)"""
    try:
        from core.snap import face_plane_world
        _p, n = face_plane_world(face, getattr(group, "xform", None) if group is not None else None)
        length = math.sqrt(n.x() ** 2 + n.y() ** 2 + n.z() ** 2)
        if length < 1e-9:
            return None
        out = [n.x() / length, n.y() / length, n.z() / length]
        if ray is not None and sum(out[k] * float(ray[k]) for k in range(3)) > 0.0:
            out = [-c for c in out]
        return out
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
                      "text": R._norm(text), "icon": icon if icon in ICONS else DEFAULT_ICON})
        _put(sc, items)
        made["id"] = lid
    return made.get("id") if P.run(history, mutate) else None


def set_label(history, scene, label_id: str, text=None, icon=None, images=None) -> bool:
    """``images``: the label's pictures as ``[{id, alt, w, h, ref}]``; an entry with ``data`` (a data URI) instead of ``ref`` is new and
    its picture is stored in the document. All of text, icon and pictures change in ONE undo step."""
    cur = get(scene, label_id)
    if cur is None:
        return False
    icon = icon if icon in ICONS else None
    text = None if text is None else R._norm(text)
    if images is not None:
        fixed = []
        for i in images:
            i = dict(i)
            if i.get("data"):
                i["ref"] = add_media(scene, i.pop("data"))
            fixed.append(i)
        images = _clean_images(fixed)
    if ((text is None or text == cur["text"]) and (icon is None or icon == cur["icon"])
            and (images is None or images == (cur.get("images") or []))):
        return True                                            # nothing changes: no undo step

    def mutate(sc):
        items = _raw(sc)
        for it in items:
            if it["id"] == label_id:
                if text is not None:
                    it["text"] = R._norm(text)
                if icon is not None:
                    it["icon"] = icon
                if images is not None:
                    it["images"] = images
                    if not images:
                        it.pop("images")
        _put(sc, items)
    return P.run(history, mutate)


def is_visible(label: dict) -> bool:
    return label.get("visible", True) is not False


def visible_labels(items: list) -> list:
    """The labels that are shown (in the 3D view and in the page)."""
    return [a for a in items if is_visible(a)]


def set_visible(history, scene, label_id: str, on: bool) -> bool:
    """Show or hide a label (ONE undo step; ``False``, no step, when it is already so or does not exist)."""
    cur = get(scene, label_id)
    if cur is None or is_visible(cur) == bool(on):
        return False

    def mutate(sc):
        items = _raw(sc)
        for it in items:
            if it["id"] == label_id:
                if on:
                    it.pop("visible", None)
                else:
                    it["visible"] = False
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
    names = {p.id: p.name or p.id for p in points}        # what a link to a view says: the name the point has now
    raw = links.project_tags(points, [dict(a, pos=tuple(a["pos"])) for a in anchors], geometry, max_dist=max_dist)
    tags = {}
    for p in points:
        out = []
        for t in raw.get(p.id, []):
            if t.get("dist", 0.0) < min_dist:
                continue
            a = anchors[t["anchor"]]
            seen[a["id"]].append(p.id)
            out.append({"yaw": t["yaw"], "pitch": t["pitch"], **R.export_fields(a["text"], a.get("media"), by_ref=True, views=names), "icon": a["icon"]})
        tags[p.id] = out
    return tags, seen


#: The labels' ``html`` in the page, all panoramas together, above this many bytes is worth a warning.
WEIGHT_WARN = 2_000_000


def tags_weight(projected: dict, images=None) -> int:
    """Bytes the projected tags take in the page: their ``html`` and ``text`` (once per panorama that shows them) plus the
    ``images`` dictionary (each picture once)."""
    return (sum(len(t.get("html", "")) + len(t.get("text", "")) for items in (projected or {}).values() for t in items)
            + sum(len(v) for v in (images or {}).values()))


def used_images(scene_or_media, anchors: list, tags: dict) -> dict:
    """``{ref: data URI}``: only the pictures that the projected ``tags`` really use (a label no panorama sees costs nothing)."""
    store = scene_or_media if isinstance(scene_or_media, dict) else media(scene_or_media)
    known = {i["ref"]: i["src"] for a in anchors for i in a.get("media") or [] if i.get("ref")}
    out = {}
    for items in (tags or {}).values():
        for t in items:
            for ref in R.image_refs(t.get("html")):
                src = known.get(ref) or store.get(ref)
                if src and R.safe_image_src(src):
                    out[ref] = src
    return out


def merge_manual(projected: dict, manual: dict | None) -> dict:
    """The projected tags plus the hand-made ones of the old ``tags`` field (``{point id: [tag]}``, already angles)."""
    out = {k: list(v) for k, v in (projected or {}).items()}
    for pid, items in (manual or {}).items():
        if pid in out:
            out[pid] += [dict(t) for t in items if isinstance(t, dict)]
    return out


def warnings_for(anchors: list, seen: dict, names=None) -> list:
    """``[(English text, values)]`` for the labels no panorama shows and, with ``names`` (``{point id: name}``), for the ones that link
    to a point that is gone."""
    out = []
    for a in anchors:
        if not seen.get(a["id"]):
            out.append(("The label «{name}» is not seen from any point: it does not appear in the visit.",
                        {"name": R.first_line(a["text"], views=names) or a["id"]}))
        elif names is not None and any(i not in names for i in R.view_refs(a["text"])):
            out.append(("The label «{name}» links to a view that is gone: that button is left out.",
                        {"name": R.first_line(a["text"], views=names) or a["id"]}))
    return out


# ---- «Seen from N points», without making anyone wait --------------------------------------------
class SeenIndex:
    """Who sees each label, worked out a little at a time so that the interface never freezes.

    The expensive part is the model's triangles (seconds on a big model): they are collected in slices of a few milliseconds
    (:meth:`step`) and KEPT, keyed by the document's ``scene.version``. Our own edits bump that version without touching the
    geometry: :meth:`adopt` tells the index so, and the triangles stay. After that a label costs a handful of rays, and only the
    labels whose place changed (or all of them when a point moved) are cast again, one point at a time.
    ``seen`` is ``{label id: [point ids]}`` and ``ready`` says it is complete for what :meth:`want` was given."""

    def __init__(self, max_tris: int = 600_000, slice_faces: int = 1500) -> None:
        self.max_tris, self.slice_faces = max_tris, slice_faces
        self.seen: dict = {}
        self.ready = False
        self.too_big = False
        self.tris = None
        self.tris_version = None
        self._building = None                  # (generator of faces, [arrays], total, version)
        self._pairs: dict = {}                 # (label id, point id, what they were at) -> seen?
        self._wanted: tuple = ((), ())
        self._scene = None
        self.stats = {"triangles_s": 0.0, "rays_s": 0.0, "builds": 0}

    # -- what the caller says ----------------------------------------------------------
    def want(self, scene, anchors: list, points: list) -> None:
        """What to work out: the labels and the points as they are now (call again whenever they or the document change)."""
        self._scene = scene
        self._wanted = (list(anchors), list(points))
        ver = getattr(scene, "version", 0)
        if self.tris_version is not None and ver != self.tris_version:
            self.drop_triangles()
        self.ready = False

    def adopt(self, scene, before: int) -> None:
        """Our own edit took the document from version ``before`` to the one it has now and left the model alone: keep the triangles."""
        now = getattr(scene, "version", 0)
        if self.tris_version == before:
            self.tris_version = now
        if self._building is not None and self._building[3] == before:
            self._building = self._building[:3] + (now,)

    def drop_triangles(self) -> None:
        self.tris = self.tris_version = self._building = None
        self.too_big = False
        self._pairs.clear()
        self.seen = {}

    # -- the work ------------------------------------------------------------------------
    def step(self, budget: float = 0.012) -> bool:
        """Work for about ``budget`` seconds. True while there is more to do (call again soon), False when ready (or hopeless)."""
        import time
        end = time.perf_counter() + budget
        scene = self._scene
        if scene is None or self.too_big:
            return False
        anchors, points = self._wanted
        if not points:                         # nobody to see anything
            self.seen = {a["id"]: [] for a in anchors}
            self.ready = True
            return False
        ver = getattr(scene, "version", 0)
        if self.tris is not None and self.tris_version != ver:      # the model changed under us: collect it again
            self.drop_triangles()
        if self.tris is None:
            t0 = time.perf_counter()
            if self._building is None or self._building[3] != ver:
                from . import links
                self._building = (links.scene_faces(scene), [], 0, ver)
                self.stats["builds"] += 1
            gen, chunks, total, bver = self._building
            from . import links
            done = False
            while time.perf_counter() < end:
                faces = []
                for f in gen:
                    faces.append(f)
                    if len(faces) >= self.slice_faces:
                        break
                else:
                    done = True
                if faces:
                    import numpy as np
                    arr = np.asarray(links.face_triangles(faces), dtype=np.float64).reshape(-1, 3, 3)
                    chunks.append(arr)
                    total += len(arr)
                    if total > self.max_tris:
                        self.too_big, self._building = True, None
                        return False
                if done:
                    break
            self._building = (gen, chunks, total, bver)
            self.stats["triangles_s"] += time.perf_counter() - t0
            if not done:
                return True
            import numpy as np
            self.tris = np.concatenate(chunks) if chunks else np.zeros((0, 3, 3))
            self.tris_version, self._building = bver, None
            if bver != ver:                    # the document moved while we collected: start again
                self.drop_triangles()
                return True
        t0 = time.perf_counter()
        from . import links
        geo = links.Geometry(tris=self.tris)
        eyes = tuple((p.id, tuple(round(c, 3) for c in p.eye)) for p in points)
        keys = {a["id"]: (tuple(a["pos"]), tuple(a["normal"] or ()), eyes) for a in anchors}
        more = False
        for a in anchors:
            for p in points:
                pair = (a["id"], p.id, keys[a["id"]])
                if pair in self._pairs:
                    continue
                if time.perf_counter() >= end:
                    more = True
                    break
                _t, seen = project([p], [a], geo)
                self._pairs[pair] = bool(seen[a["id"]])
            if more:
                break
        self.stats["rays_s"] += time.perf_counter() - t0
        if more:
            return True
        self.seen = {a["id"]: [p.id for p in points if self._pairs.get((a["id"], p.id, keys[a["id"]]))] for a in anchors}
        self._pairs = {k: v for k, v in self._pairs.items() if keys.get(k[0]) == k[2]}
        self.ready = True
        return False
