# SPDX-License-Identifier: GPL-3.0-or-later
"""Links between points (by visibility) and tags (3D anchors → angles). See docs/PANOS.md.

Angles: degrees, yaw 0 = +Y of the model, growing clockwise seen from above; pitch 0 = horizon, + up.

Two ray-cast backends behind one function (:func:`first_hits`):

* **numpy** (Möller–Trumbore on the triangles, with a bounding-box cut per ray): no Blender, instant on a house, the default up to
  :data:`NUMPY_MAX_TRIS` triangles;
* **Blender** (BVH of ``mathutils``): O(log n) per ray, for big models and for a ``.glb`` / ``.blend`` given as geometry.

The graph logic (distance, 3 heights, redundancy, k nearest, connectivity, manual and excluded links) is plain Python on a
visibility function, and is tested without either.
"""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

from .model import Link

NUMPY_MAX_TRIS = 150_000
#: A ray that hits something this close (metres) before its target still reaches it (the target sits on a surface or in a doorway).
TOLERANCE = 0.05
#: Heights, relative to the eye, at which a link is tested: it stands when ``MIN_FREE`` of them are clear.
HEIGHTS = (-0.5, 0.0, 0.5)
MIN_FREE = 2
REDUNDANT_DEG = 25.0

NOT_JOINED = "Some points cannot be joined: every link between the groups is set to Never."
JOINED = "«{a}» and «{b}» do not see each other: they were linked, as the nearest pair, so that every point can be reached."
UNREACHABLE = "«{a}» cannot be reached from «{b}» by the links (some are set to Never)."


class LinksResult(dict):
    """``{point id: [Link]}``, plus ``warnings`` (text), ``notes`` (the same warnings as ``(English text, {hole: point id})``, for the
    panel to translate and to name the points), ``proposed`` (``[(a, b)]``: pairs joined only to keep the graph in one piece,
    not seen from each other) and ``components`` (the groups of ids before joining)."""

    def __init__(self):
        super().__init__()
        self.warnings: list = []
        self.notes: list = []
        self.proposed: list = []
        self.components: list = []

    def warn(self, key: str, **ids) -> None:
        self.notes.append((key, ids))
        self.warnings.append(key.format(**ids))


# ---- Angles ------------------------------------------------------------------------------------

def yaw_pitch(a, b) -> tuple:
    """(yaw, pitch) in degrees of the direction from ``a`` to ``b`` (yaw in -180..180]."""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    yaw = math.degrees(math.atan2(dx, dy))
    if yaw <= -180.0:
        yaw += 360.0
    return yaw, math.degrees(math.atan2(dz, math.hypot(dx, dy)))


def _angle_between(u, v) -> float:
    nu, nv = math.sqrt(sum(c * c for c in u)), math.sqrt(sum(c * c for c in v))
    if nu < 1e-12 or nv < 1e-12:
        return 0.0
    c = sum(p * q for p, q in zip(u, v)) / (nu * nv)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


# ---- Geometry in, ray casts --------------------------------------------------------------------

#: Layer (tag) names that look like doors; the links see through them when the visit names no layers of its own.
OPEN_WORDS = ("porta", "portes", "puerta", "puertas", "door", "doors", "portal")


#: BIM classes (IFC) the links always see through: a door tagged in the BIM panel, closed or not, is a way between two points.
OPEN_IFC_CLASSES = ("IfcDoor",)


def _bim_class(entity) -> str:
    """The IFC class an entity carries (a group's ``ifc``, a face's ``attrs['ifc']``), or ''."""
    tag = getattr(entity, "ifc", None)
    if tag is None:
        attrs = getattr(entity, "attrs", None)
        tag = attrs.get("ifc") if isinstance(attrs, dict) or hasattr(attrs, "get") else None
    if isinstance(tag, dict):
        return str(tag.get("class") or "")
    return str(tag or "")


def _is_open(entity, skip_layers, skip_classes) -> bool:
    return _layer_of(entity) in skip_layers or _bim_class(entity) in skip_classes


def default_open_layers(scene) -> list:
    """The scene's layers whose name says «door»: what the links see through when the person has not chosen."""
    out = []
    for layer in getattr(scene, "layers", None) or []:
        name = str(getattr(layer, "name", "") or "")
        low = name.lower()
        if any(w in low for w in OPEN_WORDS):
            out.append(name)
    return out


def _layer_of(entity) -> str:
    try:
        from core.layers import layer_of
        return str(layer_of(entity) or "")
    except ImportError:
        return str(getattr(entity, "layer", "") or "")


def scene_faces(scene, skip_layers=(), skip_classes=OPEN_IFC_CLASSES):
    """The faces :func:`scene_triangles` takes, one by one (a generator: a caller can work through them a few at a time)."""
    from formats.meshexport import world_faces
    skip = {str(n) for n in (skip_layers or ()) if n}
    classes = {str(c) for c in (skip_classes or ()) if c}
    if (skip or classes) and hasattr(scene, "loose_mesh"):
        from formats.meshexport import _group_faces
        for f in scene.loose_mesh.faces:
            if scene.entity_visible(f) and not _is_open(f, skip, classes):
                yield f
        for g in getattr(scene, "groups", []):
            if scene.entity_visible(g) and not _is_open(g, skip, classes) and not getattr(g, "billboard", False):
                for f, _a in _group_faces(g, scene):
                    if _bim_class(f) not in classes:
                        yield f
    else:
        yield from world_faces(scene)


def face_triangles(faces) -> list:
    """The triangles of some faces as ``[((x, y, z), (x, y, z), (x, y, z)), ...]`` (world space)."""
    from formats.meshexport import export_triangles
    out = []
    for face in faces:
        for a, b, c in export_triangles(face):
            out.append(((a.x(), a.y(), a.z()), (b.x(), b.y(), b.z()), (c.x(), c.y(), c.z())))
    return out


def scene_triangles(scene, skip_layers=(), skip_classes=OPEN_IFC_CLASSES):
    """The scene's renderable triangles in world space as an ``(N, 3, 3)`` float array (what is shown: hidden groups stay out).
    ``skip_layers``: names of layers (tags) left out, so that a ray goes through what is on them (a closed door that is a link, not a wall).
    ``skip_classes``: the same for BIM (IFC) classes: by default what is tagged ``IfcDoor`` in the BIM panel.
    Only the loose geometry and each group or component as a whole are told by layer or class."""
    import numpy as np
    return np.asarray(face_triangles(scene_faces(scene, skip_layers, skip_classes)), dtype=np.float64).reshape(-1, 3, 3)


def _numpy_first_hits(tris, origins, targets):
    import numpy as np
    n = len(origins)
    out = np.full(n, np.inf)
    if len(tris) == 0:
        return out
    lo, hi = tris.min(axis=1), tris.max(axis=1)
    v0 = tris[:, 0]
    e1, e2 = tris[:, 1] - v0, tris[:, 2] - v0
    for i in range(n):
        o, t = origins[i], targets[i]
        d = t - o
        length = float(np.linalg.norm(d))
        if length < 1e-9:
            continue
        d = d / length
        rlo, rhi = np.minimum(o, t) - 1e-6, np.maximum(o, t) + 1e-6
        idx = np.nonzero(np.all((hi >= rlo) & (lo <= rhi), axis=1))[0]
        if idx.size == 0:
            continue
        p = np.cross(d, e2[idx])
        det = np.einsum("ij,ij->i", e1[idx], p)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = o - v0[idx]
        u = np.einsum("ij,ij->i", s, p) * inv
        q = np.cross(s, e1[idx])
        v = (q @ d) * inv
        tt = np.einsum("ij,ij->i", e2[idx], q) * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1.0 + 1e-9) & (tt > 1e-6) & (tt < length)
        if hit.any():
            out[i] = float(tt[hit].min())
    return out


def _blender_first_hits(model: Path, origins, targets, found=None, cancelled=None):
    import numpy as np
    from .blender import jobs
    found = found or jobs.find_blender()
    if found is None:
        raise RuntimeError("Blender was not found (needed to cast rays on a big model)")
    work = jobs.work_dir("rays")
    try:
        out = work / "hits.json"
        rays = [[*map(float, o), *map(float, t)] for o, t in zip(origins, targets)]
        (work / "rays.json").write_text(json.dumps({"model": str(model), "rays": rays, "out": str(out)}), encoding="utf-8")
        script = work / "links_bpy.py"
        shutil.copyfile(jobs.HERE / "links_bpy.py", script)
        jobs.run_blender(jobs.argv_for(found, script, work / "rays.json"), cancelled=cancelled, timeout=900)
        hits = json.loads(out.read_text(encoding="utf-8"))["hits"]
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return np.asarray([np.inf if h is None else h for h in hits], dtype=np.float64)


class Geometry:
    """What the rays are cast on: triangles (numpy) or a model file (Blender). Build it with :func:`as_geometry`."""

    def __init__(self, tris=None, model: Path | None = None, found=None, cancelled=None):
        self.tris, self.model, self.found, self.cancelled = tris, model, found, cancelled

    def first_hits(self, origins, targets):
        import numpy as np
        origins, targets = np.asarray(origins, dtype=np.float64), np.asarray(targets, dtype=np.float64)
        if len(origins) == 0:
            return np.zeros(0)
        if self.model is not None:
            return _blender_first_hits(self.model, origins, targets, self.found, self.cancelled)
        return _numpy_first_hits(self.tris, origins, targets)


def as_geometry(source, found=None, cancelled=None, numpy_max: int = NUMPY_MAX_TRIS, skip_layers=()) -> Geometry:
    """``source``: an ``(N, 3, 3)`` array of triangles, a ``.glb`` / ``.blend`` path, an IngeTrazo scene, or a :class:`Geometry`.
    A scene with more than ``numpy_max`` triangles is written as a GLB and cast with Blender."""
    if isinstance(source, Geometry):
        return source
    if isinstance(source, (str, Path)):
        return Geometry(model=Path(source), found=found, cancelled=cancelled)
    if hasattr(source, "shape"):
        return Geometry(tris=source)
    tris = scene_triangles(source, skip_layers)
    if len(tris) <= numpy_max * 4:      # (the Blender path casts on the whole model, doors included: numpy goes further so that they can be left out)
        return Geometry(tris=tris)
    from formats.gltf import save_glb
    from .blender import jobs
    glb = jobs.work_dir("model") / "model.glb"
    save_glb(source, glb)
    return Geometry(model=glb, found=found, cancelled=cancelled)


# ---- Visibility --------------------------------------------------------------------------------

def visible_pairs(eyes: dict, geometry: Geometry, max_dist: float = 12.0, heights=HEIGHTS, min_free: int = MIN_FREE) -> set:
    """The ordered pairs ``(a, b)`` of ids that see each other: within ``max_dist`` and with ``min_free`` of the rays at the
    ``heights`` (relative to each eye) clear."""
    ids = list(eyes)
    rays, owner = [], []
    for a in ids:
        for b in ids:
            if a == b or math.dist(eyes[a], eyes[b]) > max_dist:
                continue
            for dz in heights:
                rays.append(((eyes[a][0], eyes[a][1], eyes[a][2] + dz), (eyes[b][0], eyes[b][1], eyes[b][2] + dz)))
                owner.append((a, b))
    if not rays:
        return set()
    import numpy as np
    org = np.asarray([r[0] for r in rays])
    tgt = np.asarray([r[1] for r in rays])
    hits = geometry.first_hits(org, tgt)
    lengths = np.linalg.norm(tgt - org, axis=1)
    free: dict = {}
    for (a, b), h, ln in zip(owner, hits, lengths):
        free[(a, b)] = free.get((a, b), 0) + (1 if h >= ln - TOLERANCE else 0)
    return {k for k, n in free.items() if n >= min(min_free, len(heights))}


# ---- The graph ---------------------------------------------------------------------------------

def build_links(eyes: dict, visible: set, manual: dict | None = None, excluded: dict | None = None, max_dist: float = 12.0,
                max_links: int = 4, redundant_deg: float = REDUNDANT_DEG) -> LinksResult:
    """The links from the eyes and the visibility (pure logic).

    Per point: the visible points within ``max_dist`` by distance; a farther one in nearly the same direction (< ``redundant_deg``
    from a nearer one kept) is dropped as redundant; the ``max_links`` nearest are kept; links the person added (``manual``) are
    always there and links excluded (``excluded``) never. Every link comes back (a ↔ b) unless the other end excluded it; and if the
    graph is still in pieces, the nearest pair of points between the pieces is joined (reported in ``proposed``/``warnings``); a point that
    the links cannot reach from the first one (one-way exclusions) is reported in ``warnings``.
    """
    manual, excluded = manual or {}, excluded or {}
    res = LinksResult()
    ids = list(eyes)
    chosen: dict = {a: [] for a in ids}

    def vec(a, b):
        return tuple(eyes[b][i] - eyes[a][i] for i in range(3))

    for a in ids:
        cands = sorted((b for b in ids if b != a and (a, b) in visible and b not in excluded.get(a, ())),
                       key=lambda b: math.dist(eyes[a], eyes[b]))
        kept = []
        for b in cands:
            if any(_angle_between(vec(a, b), vec(a, k)) < redundant_deg for k in kept):
                continue
            kept.append(b)
        chosen[a] = kept[:max_links]
        for b in manual.get(a, ()):
            if b in eyes and b != a and b not in chosen[a]:
                chosen[a].append(b)

    def has(a, b):
        return b in chosen[a]

    for a in ids:                                      # both ways, unless the other end said no
        for b in list(chosen[a]):
            if not has(b, a) and a not in excluded.get(b, ()):
                chosen[b].append(a)

    def components():
        parent = {a: a for a in ids}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for a in ids:
            for b in chosen[a]:
                parent[find(a)] = find(b)
        groups: dict = {}
        for a in ids:
            groups.setdefault(find(a), []).append(a)
        return list(groups.values())

    comps = components()
    res.components = [list(c) for c in comps]
    while len(comps) > 1:
        best = None
        for i, c1 in enumerate(comps):
            for c2 in comps[i + 1:]:
                for a in c1:
                    for b in c2:
                        if b in excluded.get(a, ()) and a in excluded.get(b, ()):
                            continue
                        d = math.dist(eyes[a], eyes[b])
                        if best is None or d < best[0]:
                            best = (d, a, b)
        if best is None:
            res.warn(NOT_JOINED)
            break
        _d, a, b = best
        for x, y in ((a, b), (b, a)):
            if y not in excluded.get(x, ()) and y not in chosen[x]:
                chosen[x].append(y)
        res.proposed.append((a, b))
        res.warn(JOINED, a=a, b=b)
        comps = components()

    if ids:                                            # one-way links (a person's exclusions) can leave a point unreachable: say so
        seen, todo = {ids[0]}, [ids[0]]
        while todo:
            for b in chosen[todo.pop()]:
                if b not in seen:
                    seen.add(b)
                    todo.append(b)
        for a in ids:
            if a not in seen:
                res.warn(UNREACHABLE, a=a, b=ids[0])

    for a in ids:
        out = []
        for b in sorted(chosen[a], key=lambda b: math.dist(eyes[a], eyes[b])):
            yaw, pitch = yaw_pitch(eyes[a], eyes[b])
            out.append(Link(to=b, yaw=round(yaw, 2), pitch=round(pitch, 2), dist=round(math.dist(eyes[a], eyes[b]), 2)))
        res[a] = out
    return res


def compute_links(points, scene_geometry_or_blend, max_dist: float = 12.0, max_links: int = 4, found=None,
                  cancelled=None, open_layers=None) -> LinksResult:
    """``{point id: [Link]}`` for ``points`` (their ``eye``, ``links_manual``, ``links_excluded``) from the visibility between
    them on ``scene_geometry_or_blend`` (see :func:`as_geometry`). The result also carries ``warnings`` and ``proposed``."""
    eyes = {p.id: tuple(float(c) for c in p.eye) for p in points}
    if open_layers is None:
        open_layers = default_open_layers(scene_geometry_or_blend)
    geom = as_geometry(scene_geometry_or_blend, found, cancelled, skip_layers=open_layers)
    vis = visible_pairs(eyes, geom, max_dist)
    manual = {p.id: list(getattr(p, "links_manual", ()) or ()) for p in points}
    excluded = {p.id: list(getattr(p, "links_excluded", ()) or ()) for p in points}
    return build_links(eyes, vis, manual, excluded, max_dist, max_links)


# ---- Tags --------------------------------------------------------------------------------------

def project_tags(points, anchors, scene_geometry_or_blend=None, max_dist: float | None = None, found=None, cancelled=None) -> dict:
    """``{point id: [{"yaw", "pitch", "text", "dist", "anchor"}]}``: each 3D anchor as the angles it has from each point that sees it.

    ``anchors``: dicts ``{"pos": (x, y, z), "text": "...", "normal": (x, y, z) optional}`` (objects with ``pos`` / ``text`` work too).
    An anchor is seen when the ray from the eye reaches it (a hit within a few centimetres before it is the surface it sits on) and,
    when it has a ``normal``, when that face looks at the eye. ``max_dist`` limits how far a tag shows (None: no limit).
    Without geometry every anchor in range counts as seen. ``anchor`` is the anchor's index in ``anchors``."""
    import numpy as np

    def get(a, key, default=None):
        return a.get(key, default) if isinstance(a, dict) else getattr(a, key, default)

    geom = as_geometry(scene_geometry_or_blend, found, cancelled) if scene_geometry_or_blend is not None else None
    rays, owner = [], []
    for p in points:
        eye = tuple(float(c) for c in p.eye)
        for i, an in enumerate(anchors):
            pos = tuple(float(c) for c in get(an, "pos"))
            d = math.dist(eye, pos)
            if d < 1e-6 or (max_dist is not None and d > max_dist):
                continue
            nrm = get(an, "normal")
            if nrm is not None and sum((eye[k] - pos[k]) * nrm[k] for k in range(3)) <= 0.0:
                continue                                  # the face looks away
            rays.append((eye, pos))
            owner.append((p.id, i, d))
    out = {p.id: [] for p in points}
    if not rays:
        return out
    if geom is not None:
        org = np.asarray([r[0] for r in rays])
        tgt = np.asarray([r[1] for r in rays])
        hits = geom.first_hits(org, tgt)
    else:
        hits = np.full(len(rays), np.inf)
    for (pid, i, d), (eye, pos), h in zip(owner, rays, hits):
        if h < d - TOLERANCE:
            continue
        yaw, pitch = yaw_pitch(eye, pos)
        out[pid].append({"yaw": round(yaw, 2), "pitch": round(pitch, 2), "text": get(anchors[i], "text", "") or "",
                         "dist": round(d, 2), "anchor": i})
    return out
