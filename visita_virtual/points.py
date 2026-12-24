# SPDX-License-Identifier: GPL-3.0-or-later
"""The points of a visit: IngeTrazo scenes in the «Visita virtual» folder.

A point is a scene (``SavedView``) whose ``extras["ingetrazo_visita"]`` says
``punt: true``; the camera of the scene is the eye. The data of the whole
visit (title, theme, order…) lives in ``scene.plugin_data["ingetrazo_visita"]``.

Everything that changes the document goes through :class:`VisitCommand`, so
one action is one undo step however many things it touches (scenes, folder,
visit data, the section plane of the map).
"""
from __future__ import annotations

import copy
import json
import math
import re

from core.history import Command

from .model import EXTRAS_KEY, FOLDER, Floor, MapDef, Point, Visit
from .texts import tr

KEY = EXTRAS_KEY
DEFAULT_EYE = 1.6
RS_KEY = "render_studio"


# ---- Reading --------------------------------------------------------------------------
def data_of(view) -> dict:
    """The visit's data of a scene (``{}`` when the scene is none of ours)."""
    d = (getattr(view, "extras", None) or {}).get(KEY)
    return d if isinstance(d, dict) else {}


def is_point(view) -> bool:
    return bool(data_of(view).get("punt"))


def is_map(view) -> bool:
    return bool(data_of(view).get("mapa"))


def visit_data(scene) -> dict:
    """What the document keeps of the visit (a copy)."""
    raw = (getattr(scene, "plugin_data", None) or {}).get(KEY)
    return json.loads(json.dumps(raw)) if isinstance(raw, dict) else {}


def eye_of(view) -> tuple:
    """Where the eye of the scene is, as ``OrbitCamera.eye`` says it."""
    cp, sp = math.cos(view.pitch), math.sin(view.pitch)
    cy, sy = math.cos(view.yaw), math.sin(view.yaw)
    t, d = view.target, view.distance
    return (t[0] + d * cp * cy, t[1] + d * cp * sy, t[2] + d * sp)


def point_views(scene) -> list:
    """The scenes that are points, in the visit's order: floor by floor (a point without floor last), and inside each floor
    the order of the visit (the order of the scene list for any the order does not name)."""
    views = [v for v in scene.saved_views if is_point(v)]
    order = [i for i in visit_data(scene).get("order", []) if isinstance(i, str)]
    rank = {pid: n for n, pid in enumerate(order)}
    fl = {f["id"]: n for n, f in enumerate(visit_data(scene).get("floors", [])) if isinstance(f, dict) and f.get("id")}
    return sorted(views, key=lambda v: (fl.get(floor_of(v), len(fl)), rank.get(data_of(v).get("id"), len(rank))))


def floor_of(view) -> str:
    """The id of the floor a point or map scene belongs to (``""``: none)."""
    return str(data_of(view).get("planta") or "")


def map_view(scene, floor: str = ""):
    """The first map scene of a floor (``""``: the one of a visit without floors)."""
    return next((v for v in scene.saved_views if is_map(v) and floor_of(v) == floor), None)


def map_views(scene) -> list:
    """Every map scene, floor by floor (the maps of no floor last), in the order of the scene list inside a floor."""
    fl = {f["id"]: n for n, f in enumerate(visit_data(scene).get("floors", [])) if isinstance(f, dict) and f.get("id")}
    return sorted((v for v in scene.saved_views if is_map(v)), key=lambda v: fl.get(floor_of(v), len(fl)))


def map_id(view) -> str:
    """The id of a map (stable when it is renamed). Maps of the first version have none: their floor's id, or ``main``."""
    d = data_of(view)
    return str(d.get("mid") or d.get("planta") or "main")


#: The colours of the floors, in order (they read on a light and on a dark panel).
FLOOR_COLORS = ("#3b82c4", "#d9731f", "#2e8b57", "#8e5bb5", "#c4453b", "#2a9d9d", "#b59b2e", "#d0679a")


def _floor_color_at(raw, n: int) -> str:
    """The colour a document gives its floor ``n``, only when it is a ``#rrggbb``: it ends up in the exported page."""
    c = str(raw or "")
    return c if re.fullmatch(r"#[0-9A-Fa-f]{6}", c) else FLOOR_COLORS[n % len(FLOOR_COLORS)]


def floors(scene) -> list:
    """The floors of the visit, in order."""
    out = []
    for n, f in enumerate(x for x in visit_data(scene).get("floors", []) if isinstance(x, dict) and x.get("id")):
        mv = map_view(scene, f["id"])
        out.append(Floor(id=str(f["id"]), name=str(f.get("name") or f["id"]),
                         map_scene=mv.name if mv is not None else "", folder=str(f.get("folder") or ""),
                         color=_floor_color_at(f.get("color"), n)))
    return out


def floor_color(scene, floor: str) -> str:
    """The colour of a floor (``""`` for no floor)."""
    return next((f.color for f in floors(scene) if f.id == floor), "")


def map_point_ids(scene, view) -> list:
    """The ids of the points a map shows: every one (``tots``), the ones ticked (``punts``), or by default the ones of its floor
    (a map of no floor: every one). In the visit's order."""
    d = data_of(view)
    ids = [data_of(v).get("id") for v in point_views(scene)]
    if d.get("tots"):
        return ids
    if isinstance(d.get("punts"), list):
        keep = set(d["punts"])
        return [i for i in ids if i in keep]
    floor = floor_of(view)
    return [data_of(v).get("id") for v in point_views(scene) if not floor or floor_of(v) == floor]


def maps(scene) -> list:
    return [MapDef(id=map_id(v), name=v.name, scene=v.name, floor=floor_of(v), point_ids=map_point_ids(scene, v))
            for v in map_views(scene)]


def floor_folder(scene, floor: str) -> str:
    """The scene folder of a floor (the visit's own folder when there is none)."""
    return next((f.folder for f in floors(scene) if f.id == floor and f.folder), FOLDER)


def to_point(view) -> Point:
    d = data_of(view)
    return Point(id=str(d.get("id") or view.name), name=str(d.get("nom") or view.name),
                 scene_name=view.name, eye=eye_of(view), text=str(d.get("text") or ""),
                 links_manual=list(d.get("enllacos_manuals") or []),
                 links_excluded=list(d.get("enllacos_exclosos") or []), floor=floor_of(view),
                 yaw=yaw_of(view))


def points(scene) -> list:
    return [to_point(v) for v in point_views(scene)]


def names(scene) -> dict:
    """``{point id: its name}``, in the visit's order."""
    return {p.id: p.name for p in points(scene)}


def to_visit(scene) -> Visit:
    from . import actions as A, labels as L
    d = visit_data(scene)
    mv = map_view(scene)
    return Visit(title=str(d.get("title", "")), subtitle=str(d.get("subtitle", "")),
                 info=str(d.get("info", "")), theme=str(d.get("theme", "clar")),
                 map_scene=mv.name if mv is not None else "", points=points(scene), floors=floors(scene),
                 maps=maps(scene), tags=dict(d.get("tags") or {}), labels=L.labels(scene), actions=A.actions(scene))


def has_render_studio(view) -> bool:
    return isinstance((getattr(view, "extras", None) or {}).get(RS_KEY), dict)


# ---- The one undo step ----------------------------------------------------------------
def _state(scene) -> dict:
    data = getattr(scene, "plugin_data", None) or {}
    return {
        "views": list(scene.saved_views),
        "dicts": [(v, dict(v.__dict__)) for v in scene.saved_views],
        "folders": list(getattr(scene, "scene_folders", None) or []),
        "parents": dict(getattr(scene, "scene_folder_parents", None) or {}),
        "data": json.loads(json.dumps(data[KEY])) if KEY in data else None,
        "planes": [(p, p.active) for p in getattr(scene, "section_planes", [])],
    }


def _restore(scene, st: dict) -> None:
    for v, d in st["dicts"]:
        v.__dict__.clear()
        v.__dict__.update(d)
    scene.saved_views[:] = st["views"]
    if hasattr(scene, "scene_folders"):
        scene.scene_folders = list(st["folders"])
        scene.scene_folder_parents = dict(st["parents"])
    if st["data"] is None:
        scene.plugin_data.pop(KEY, None)
    else:
        scene.plugin_data[KEY] = json.loads(json.dumps(st["data"]))
    if hasattr(scene, "section_planes"):
        scene.section_planes[:] = [p for p, _a in st["planes"]]
        for p, active in st["planes"]:
            p.active = active
        if hasattr(scene, "bump_sections"):
            scene.bump_sections()


_ADOPTERS: list = []          # weak references to ``fn(scene, version_before)``: who must know an edit left the model alone


def add_adopter(fn) -> None:
    """``fn(scene, before)`` is called after every visit edit (do, undo, redo) with the version the document had before it. The
    panel gives it ``SeenIndex.adopt``: our edits bump ``scene.version`` without touching the geometry, so the triangles the index
    collected stay and are not collected again. Held weakly (a bound method of a panel that is gone drops out)."""
    import weakref
    _ADOPTERS.append(weakref.WeakMethod(fn) if hasattr(fn, "__self__") else (lambda: fn))


def _adopted(scene, before: int) -> None:
    for ref in list(_ADOPTERS):
        fn = ref()
        if fn is None:
            _ADOPTERS.remove(ref)
            continue
        try:
            fn(scene, before)
        except Exception:  # noqa: BLE001 - a courtesy to the index; an edit never fails because of it
            pass


class VisitCommand(Command):
    """``mutate(scene)`` as ONE undo step: scenes, their data, the folder, the
    visit's data and the section plane all go back together."""

    keeps_paint = True
    keeps_groups = True

    def __init__(self, mutate) -> None:
        self.mutate = mutate
        self._before = None
        self._after = None

    def do(self, scene) -> None:
        before = scene.version                      # (restoring the planes bumps it too: the version to adopt is this one)
        if self._after is None:
            self._before = _state(scene)
            try:
                self.mutate(scene)
            except Exception:
                _restore(scene, self._before)
                raise
            self._after = _state(scene)
        else:
            _restore(scene, self._after)
        scene.version += 1
        _adopted(scene, before)

    def undo(self, scene) -> None:
        before = scene.version
        _restore(scene, self._before)
        scene.version += 1
        _adopted(scene, before)


def run(history, mutate) -> bool:
    """Execute ``mutate`` as one undo step; False when it failed."""
    return bool(history.execute(VisitCommand(mutate)))


# ---- Small helpers ---------------------------------------------------------------------
def unique_scene_name(scene, base: str) -> str:
    taken = {v.name for v in scene.saved_views}
    if base not in taken:
        return base
    n = 2
    while f"{base} {n}" in taken:
        n += 1
    return f"{base} {n}"


def _ensure_folder(scene) -> None:
    """The folder «Visita virtual» really exists in the document (the Scenes tab shows it), and the
    scenes are in the tree's order; undone together with whatever called this."""
    from core import scene_folders as SF
    if FOLDER not in (getattr(scene, "scene_folders", None) or []):
        if FOLDER in SF.folders_of(scene):          # only named by a scene: list it, keep the name
            scene.scene_folders = SF.folders_of(scene)
        else:
            SF.add_folder(scene, FOLDER)
    SF.sync_order(scene)


def _next_id(scene) -> str:
    from .rich_text import view_refs
    taken = {data_of(v).get("id") for v in scene.saved_views}
    for a in visit_data(scene).get("labels") or []:       # a label's link to a deleted view must not take to a new one instead
        taken.update(view_refs(a.get("text")) if isinstance(a, dict) else ())
    n = 1
    while f"p{n}" in taken:
        n += 1
    return f"p{n}"


def _put_data(scene, **fields) -> None:
    data = visit_data(scene)
    data.update(fields)
    scene.plugin_data[KEY] = data


def _set_extras(view, **fields) -> None:
    """Our data in the scene, in a NEW dict (the undo keeps the old one)."""
    extras = dict(view.extras)
    extras[KEY] = {**data_of(view), **fields}
    view.extras = extras


def force_360(view) -> bool:
    """The scene's Render Studio settings say «360° panorama»; False when
    Render Studio left nothing in the scene (it is not here)."""
    rs = view.extras.get(RS_KEY)
    if not isinstance(rs, dict):
        return False
    out = dict(rs.get("output") or {})
    out["projection"] = "360"
    extras = dict(view.extras)
    extras[RS_KEY] = {**rs, "output": out}
    view.extras = extras
    return True


def heading(camera) -> tuple:
    """The way the camera looks, level (x, y); +Y when it looks straight down."""
    f = camera.forward()
    flat = math.hypot(f.x(), f.y())
    return (f.x() / flat, f.y() / flat) if flat > 0.15 else (0.0, 1.0)


def eye_camera(camera, eye, direction):
    """A copy of ``camera`` put at ``eye`` looking along ``direction``, in
    perspective, for a scene to keep (the live camera is not touched)."""
    from PySide6.QtGui import QVector3D
    cam = copy.copy(camera)
    try:
        cam.locked = False
        cam.lock_parts = frozenset()
    except AttributeError:
        pass
    dx, dy, dz = direction
    n = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    dx, dy, dz = dx / n, dy / n, dz / n
    cam.perspective = True
    cam.two_point = False
    cam.distance = 1.0
    cam.pitch = max(-math.radians(89), min(math.radians(89), math.asin(max(-1.0, min(1.0, -dz)))))
    cam.yaw = math.atan2(-dy, -dx) if abs(math.cos(cam.pitch)) > 1e-9 else getattr(camera, "yaw", 0.0)
    cam.target = QVector3D(eye[0] + dx, eye[1] + dy, eye[2] + dz)
    return cam


# ---- Making and changing points --------------------------------------------------------
def add_point(history, scene, camera, base, look_at=None, alt=DEFAULT_EYE, name=None, style=None, floor=""):
    """A new point standing at ``base`` (a point on the floor) with the eye
    ``alt`` above it, looking at ``look_at`` or level along the camera's
    heading. Returns the scene made (``None`` if it failed)."""
    from core.saved_views import SavedView
    made = []
    eye = (base[0], base[1], base[2] + alt)
    if look_at is not None and math.dist(look_at, eye) > 1e-6:
        direction = (look_at[0] - eye[0], look_at[1] - eye[1], look_at[2] - eye[2])
    else:
        hx, hy = heading(camera)
        direction = (hx, hy, 0.0)

    def mutate(sc):
        pid = _next_id(sc)
        n = len(point_views(sc)) + 1
        label = name or tr("Point {n}", n=n)
        cam = eye_camera(camera, eye, direction)
        view = SavedView.capture(unique_scene_name(sc, label), sc, cam, style)
        view.folder = floor_folder(sc, floor)
        _set_extras(view, punt=True, planta=floor, id=pid, nom=label, text="", alt_ull=float(alt), orientacio=0,
                    enllacos_manuals=[], enllacos_exclosos=[])
        force_360(view)
        sc.saved_views.append(view)
        _ensure_folder(sc)
        _put_data(sc, order=[*visit_data(sc).get("order", []), pid])
        _join_zone_maps(sc, view)
        made.append(view)

    return made[0] if run(history, mutate) and made else None


def update_point(history, scene, view, camera, style=None) -> bool:
    """The scene takes the live view as its own, like the core's «Update scene»: where you stand and look, the layers, style,
    shadows and Render Studio settings. It stays a 360° point."""
    def mutate(sc):
        cam = eye_camera(camera, tuple(camera.eye().toTuple()), tuple(camera.forward().toTuple()))
        view.recapture(sc, cam, style)
        force_360(view)
    return run(history, mutate)


def update_point_from_host(history, scene, view, camera, settings=None, camera_changed=False, style=None) -> bool:
    """«Save the point's settings» of Render Studio's window (host API): the scene takes the layers and style of the live view and
    the Render Studio ``settings`` the window holds (a dict in the document's format). ``camera`` is the camera of the window; it is
    used only when the user navigated (``camera_changed``): otherwise the point keeps its own eye and direction exactly as they are.
    ONE undo step; it stays a 360° point."""
    def mutate(sc):
        keep = None if camera_changed else view.camera_state()
        cam = eye_camera(camera, tuple(camera.eye().toTuple()), tuple(camera.forward().toTuple()))
        view.recapture(sc, cam, style)
        if keep is not None:
            view.set_camera_state(keep)
        if isinstance(settings, dict) and settings:
            extras = dict(view.extras)
            extras[RS_KEY] = copy.deepcopy(settings)
            view.extras = extras
        force_360(view)
    return run(history, mutate)


def update_map_from_host(history, scene, view, camera, settings=None, camera_changed=False, style=None) -> bool:
    """«Save the map's settings» of Render Studio's window (host API): the map scene takes the layers, the section, the style and the
    Render Studio ``settings`` the window holds. Its camera (parallel, from above) stays as it is unless the user navigated
    (``camera_changed``). ONE undo step; unlike a point it is never forced to 360°."""
    def mutate(sc):
        keep = None if camera_changed else view.camera_state()
        cam = copy.copy(camera)
        try:
            cam.locked, cam.lock_parts = False, frozenset()
        except AttributeError:
            pass
        view.recapture(sc, cam, style)
        if keep is not None:
            view.set_camera_state(keep)
        if isinstance(settings, dict) and settings:
            extras = dict(view.extras)
            extras[RS_KEY] = copy.deepcopy(settings)
            view.extras = extras
    return run(history, mutate)


def point_alt(view) -> float:
    """The eye height of a point above its floor."""
    return float(data_of(view).get("alt_ull") or DEFAULT_EYE)


def set_point_height(history, scene, view, alt: float) -> bool:
    """The point's eye goes to ``alt`` metres above the same spot of the floor; where it looks does not change."""
    alt = float(alt)
    if abs(alt - point_alt(view)) < 1e-9:
        return True

    def mutate(sc):
        dz = alt - point_alt(view)
        state = view.camera_state()
        x, y, z = state["target"]
        state["target"] = (x, y, z + dz)
        view.set_camera_state(state)
        _set_extras(view, alt_ull=alt)
    return run(history, mutate)


def yaw_of(view) -> float:
    """Where the saved camera looks, in the page's convention: degrees, 0 = +Y of the model, clockwise seen from above
    (0 when it looks straight down or up)."""
    cp = math.cos(view.pitch)
    fx, fy = -cp * math.cos(view.yaw), -cp * math.sin(view.yaw)
    if math.hypot(fx, fy) < 0.15:
        return 0.0
    return round(math.degrees(math.atan2(fx, fy)) % 360.0, 1) % 360.0


def set_point(history, scene, view, name=None, text=None, links_manual=None, links_excluded=None) -> bool:
    """New name (the scene is renamed too, kept unique) and/or text."""
    def mutate(sc):
        fields = {}
        if name is not None and name.strip():
            fields["nom"] = name.strip()
            if view.name != name.strip():
                view.name = unique_scene_name(sc, name.strip())
        if text is not None:
            fields["text"] = text
        if links_manual is not None:
            fields["enllacos_manuals"] = list(links_manual)
        if links_excluded is not None:
            fields["enllacos_exclosos"] = list(links_excluded)
        _set_extras(view, **fields)
    return run(history, mutate)


def remove_point(history, scene, view) -> bool:
    def mutate(sc):
        pid = data_of(view).get("id")
        sc.saved_views[:] = [v for v in sc.saved_views if v is not view]
        _put_data(sc, order=[i for i in visit_data(sc).get("order", []) if i != pid])
        acts = visit_data(sc).get("actions")
        if acts:                                  # its actions go with it (the scenes of their options stay)
            _put_data(sc, actions=[a for a in acts if not isinstance(a, dict) or a.get("point") != pid])
    return run(history, mutate)


def move_in_order(history, scene, view, step: int) -> bool:
    """One place up (``-1``) or down (``1``) among the points of its own floor."""
    views = point_views(scene)
    ids = [data_of(v).get("id") for v in views]
    pid = data_of(view).get("id")
    if pid not in ids:
        return False
    same = [data_of(v).get("id") for v in views if floor_of(v) == floor_of(view)]
    at = same.index(pid)
    to = at + step
    if not 0 <= to < len(same):
        return False
    a, b = same[at], same[to]
    ids[ids.index(a)], ids[ids.index(b)] = b, a
    return run(history, lambda sc: _put_data(sc, order=ids))


# ---- The visit's own data --------------------------------------------------------------
def set_visit(history, scene, **fields) -> bool:
    """Title, subtitle, info, theme, export settings… (a changed value only)."""
    current = visit_data(scene)
    if all(current.get(k) == v for k, v in fields.items()):
        return True
    return run(history, lambda sc: _put_data(sc, **fields))


# ---- The maps --------------------------------------------------------------------------
def _next_map_id(scene) -> str:
    taken = {map_id(v) for v in scene.saved_views if is_map(v)}
    n = 1
    while f"m{n}" in taken:
        n += 1
    return f"m{n}"


def _new_map(sc, camera, floor, eye_z, alt, style, name):
    """A map scene inside a mutation (see :func:`make_map`)."""
    from PySide6.QtGui import QVector3D
    from core.saved_views import SavedView
    lo, hi = sc.bounds()
    cam = copy.copy(camera)
    try:
        cam.locked, cam.lock_parts = False, frozenset()
    except AttributeError:
        pass
    cam.set_view("iso")
    cam.perspective = False
    cam.two_point = False
    if lo is not None:
        cam.fit_box(lo, hi)
    zs = [eye_of(v)[2] for v in point_views(sc) if floor_of(v) == floor]
    z = eye_z if eye_z is not None else (sorted(zs)[len(zs) // 2] if zs else ((lo.z() if lo is not None else 0.0) + alt))
    try:
        from core.section import SectionPlane
        plane = SectionPlane(QVector3D(0, 0, z), QVector3D(0, 0, 1), name="Visita virtual")
        sc.section_planes.append(plane)
        sc.set_active_section(plane)
        if hasattr(sc, "bump_sections"):
            sc.bump_sections()
    except Exception:  # noqa: BLE001 - no sections in this IngeTrazo: the map goes without the cut
        pass
    label = name or (tr("Map") if not floor else tr("Map {zone}", zone=_floor_name(sc, floor)))
    view = SavedView.capture(unique_scene_name(sc, label), sc, cam, style)
    view.folder = floor_folder(sc, floor)
    _set_extras(view, mapa=True, planta=floor, mid=_next_map_id(sc))
    sc.saved_views.append(view)
    _ensure_folder(sc)
    if not floor and not visit_data(sc).get("map_scene"):
        _put_data(sc, map_scene=view.name)
    return view


def make_map(history, scene, camera, eye_z=None, alt=DEFAULT_EYE, style=None, name=None, floor=""):
    """A map scene: isometric, parallel, the model cut at eye height by a section plane (the model's active one; it is made
    here and goes with the undo). A floor can have several maps. Returns the scene (``None`` if it failed)."""
    made = []
    run_ok = run(history, lambda sc: made.append(_new_map(sc, camera, floor, eye_z, alt, style, name)))
    return made[0] if run_ok and made else None


def floors_without_map(scene) -> list:
    """The floors that have points and no map scene."""
    have = {floor_of(v) for v in scene.saved_views if is_map(v)}
    used = {floor_of(v) for v in point_views(scene)}
    return [f for f in floors(scene) if f.id in used and f.id not in have]


def ensure_floor_maps(history, scene, camera, alt=DEFAULT_EYE, style=None) -> list:
    """A map for every floor that has points and none: isometric, cut at the height of that floor's eyes. ONE undo step.
    Returns the names of the scenes made (empty: nothing to do, or it failed)."""
    todo = [f.id for f in floors_without_map(scene)]
    if not todo:
        return []
    made = []

    def mutate(sc):
        for fid in todo:
            made.append(_new_map(sc, camera, fid, None, alt, style, None).name)

    return made if run(history, mutate) else []


def choose_map(history, scene, view, floor="") -> bool:
    """An existing scene is a map of the floor from now on (the floor's other maps stay)."""
    def mutate(sc):
        extras = {"mapa": True, "planta": floor}
        if not data_of(view).get("mid"):
            extras["mid"] = _next_map_id(sc)
        _set_extras(view, **extras)
        if not floor and not visit_data(sc).get("map_scene"):
            _put_data(sc, map_scene=view.name)
    return run(history, mutate)


def unset_map(history, scene, view) -> bool:
    """The scene is no longer a map (it stays as a scene)."""
    def mutate(sc):
        _set_extras(view, mapa=False)
        if visit_data(sc).get("map_scene") == view.name:
            nxt = next((v for v in sc.saved_views if is_map(v) and v is not view and not floor_of(v)), None)
            _put_data(sc, map_scene=nxt.name if nxt is not None else "")
    return run(history, mutate)


def set_map_points(history, scene, view, ids=None, everyone=False) -> bool:
    """Which points a map shows: ``everyone`` (all of them), a list of ids, or ``None`` (the default: its floor's)."""
    def mutate(sc):
        _set_extras(view, tots=bool(everyone), punts=None if ids is None else list(ids))
    return run(history, mutate)


def toggle_map_point(history, scene, view, pid: str, on: bool) -> bool:
    """One point shown or not in a map (the list becomes explicit)."""
    now = map_point_ids(scene, view)
    new = [i for i in now if i != pid] + ([pid] if on and pid not in now else [])
    return set_map_points(history, scene, view, new)


# ---- Floors (plantes) -------------------------------------------------------------------
def _floor_name(scene, floor: str) -> str:
    return next((f.name for f in floors(scene) if f.id == floor), floor)


def _move_to_folder(scene, view, folder: str) -> None:
    view.folder = folder


def add_floor(history, scene, name=None) -> str:
    """A new floor: a sub-folder of «Visita virtual» that will hold its points and its map scene.
    Returns its id (``""`` if it failed)."""
    from core import scene_folders as SF
    made = []

    def mutate(sc):
        _ensure_folder(sc)
        taken = {f.get("id") for f in visit_data(sc).get("floors", []) if isinstance(f, dict)}
        n = 1
        while f"f{n}" in taken:
            n += 1
        fid = f"f{n}"
        label = (name or "").strip() or tr("Zone {n}", n=len(taken) + 1)
        folder = SF.add_folder(sc, label, parent=FOLDER)
        _put_data(sc, floors=[*visit_data(sc).get("floors", []), {"id": fid, "name": label, "folder": folder}])
        made.append(fid)

    return made[0] if run(history, mutate) and made else ""


def set_floor_color(history, scene, floor: str, color: str) -> bool:
    def mutate(sc):
        items = visit_data(sc).get("floors", [])
        for f in items:
            if f.get("id") == floor:
                f["color"] = color
        _put_data(sc, floors=items)
    return run(history, mutate)


def next_floor_color(scene, floor: str) -> str:
    """The colour after the floor's own in the palette."""
    cur = floor_color(scene, floor)
    k = FLOOR_COLORS.index(cur) if cur in FLOOR_COLORS else -1
    return FLOOR_COLORS[(k + 1) % len(FLOOR_COLORS)]


def rename_floor(history, scene, floor: str, name: str) -> bool:
    name = (name or "").strip()
    if not name:
        return False

    def mutate(sc):
        from core import scene_folders as SF
        items = visit_data(sc).get("floors", [])
        for f in items:
            if f.get("id") == floor:
                f["name"] = name
                if f.get("folder") and SF.rename_folder(sc, f["folder"], name):
                    f["folder"] = name
        _put_data(sc, floors=items)
    return run(history, mutate)


def remove_floor(history, scene, floor: str) -> bool:
    """The floor goes; its scenes stay, back in the visit's folder and without a floor."""
    def mutate(sc):
        keep = []
        for f in visit_data(sc).get("floors", []):
            if f.get("id") == floor:
                continue
            keep.append(f)
        for v in sc.saved_views:
            if floor_of(v) == floor:
                _set_extras(v, planta="")
                v.folder = FOLDER
        _put_data(sc, floors=keep)
    return run(history, mutate)


def set_point_floor(history, scene, view, floor: str) -> bool:
    """The point goes to a floor, at the end of it (its scene moves to the floor's folder)."""
    if floor_of(view) == floor:
        return True
    return move_point(history, scene, view, floor)


def _join_zone_maps(sc, view) -> None:
    """A point that enters a floor shows on that floor's maps that list their points one by one (a map left on its default
    already shows the floor's points)."""
    pid, floor = data_of(view).get("id"), floor_of(view)
    for m in sc.saved_views:
        d = data_of(m)
        if is_map(m) and floor_of(m) == floor and isinstance(d.get("punts"), list) and not d.get("tots") \
                and pid not in d["punts"]:
            _set_extras(m, punts=[*d["punts"], pid])


def _layout(sc) -> dict:
    """``{floor id or "": [point ids]}`` in the visit's order (a point of a floor that is gone counts as without floor)."""
    known = {f.id for f in floors(sc)}
    lay = {f: [] for f in [*[f.id for f in floors(sc)], ""]}
    for v in point_views(sc):
        lay[floor_of(v) if floor_of(v) in known else ""].append(data_of(v).get("id"))
    return lay


def _place(sc, view, floor: str, index=None) -> None:
    """Inside a mutation: the point goes to ``floor`` at ``index`` (``None``: the end); its scene follows to the floor's folder."""
    pid = data_of(view).get("id")
    lay = _layout(sc)
    for ids in lay.values():
        if pid in ids:
            ids.remove(pid)
    dest = lay.setdefault(floor, [])
    dest.insert(len(dest) if index is None else max(0, min(int(index), len(dest))), pid)
    if floor_of(view) != floor:
        _set_extras(view, planta=floor)
        view.folder = floor_folder(sc, floor)
        _join_zone_maps(sc, view)
        _ensure_folder(sc)
    _put_data(sc, order=[i for ids in lay.values() for i in ids])


def move_point(history, scene, view, floor: str, index=None) -> bool:
    """Drag and drop of a point: to ``floor`` (``""``: none) at place ``index`` among that floor's points (``None``: the end),
    its scene to the floor's folder. ONE undo step; ``False`` (no step) when nothing would change."""
    pid = data_of(view).get("id")
    lay = _layout(scene)
    same = floor_of(view) == floor
    if same:
        ids = [i for i in lay.get(floor, []) if i != pid]
        at = len(ids) if index is None else max(0, min(int(index), len(ids)))
        ids.insert(at, pid)
        if ids == lay.get(floor, []):
            return False
    return run(history, lambda sc: _place(sc, view, floor, index))


def move_floor(history, scene, floor: str, index: int) -> bool:
    """Drag and drop of a floor: it goes to place ``index`` among the floors (so do its points, its maps, the tabs of the page
    and the order of the manifest). ONE undo step; ``False`` when nothing changes."""
    items = visit_data(scene).get("floors", [])
    ids = [f.get("id") for f in items]
    if floor not in ids:
        return False
    rest = [i for i in ids if i != floor]
    rest.insert(max(0, min(int(index), len(rest))), floor)
    if rest == ids:
        return False

    def mutate(sc):
        by = {f.get("id"): f for f in visit_data(sc).get("floors", [])}
        _put_data(sc, floors=[by[i] for i in rest if i in by])
    return run(history, mutate)


KEEP = object()          # «leave it as it is» for the optional fields of :func:`edit_point`


def free_scenes(scene) -> list:
    """The scenes that are neither a point nor a map: the ones a point can be linked to."""
    return [v for v in scene.saved_views if not is_point(v) and not is_map(v)]


def edit_point(history, scene, view, name=None, text=None, floor=None, alt=None, links_manual=None, links_excluded=None,
               open_layers=KEEP, scene_view=None) -> bool:
    """Everything the point's window can change (name, text, floor, eye height, links, the visit's door layers), as ONE undo
    step. A field left ``None`` is not touched. ``scene_view``: another scene (neither point nor map) the point is linked to from
    now on: it takes the point's data (id, name, text, zone, links) and its eye; the old scene stays as a plain scene.
    ``False`` (no step) when nothing differs."""
    d = data_of(view)
    changes = []
    if scene_view is not None and scene_view is not view and not is_point(scene_view) and not is_map(scene_view):
        changes.append("scene")
    if name is not None and name.strip() and name.strip() != (d.get("nom") or view.name):
        changes.append("name")
    if text is not None and text != (d.get("text") or ""):
        changes.append("text")
    if floor is not None and floor != floor_of(view):
        changes.append("floor")
    if alt is not None and abs(float(alt) - point_alt(view)) > 1e-9:
        changes.append("alt")
    if links_manual is not None and list(links_manual) != list(d.get("enllacos_manuals") or []):
        changes.append("manual")
    if links_excluded is not None and list(links_excluded) != list(d.get("enllacos_exclosos") or []):
        changes.append("excluded")
    if open_layers is not KEEP and (list(open_layers or []) != list(visit_data(scene).get("open_layers") or [])):
        changes.append("doors")
    if not changes:
        return False

    def mutate(sc):
        fields = {}
        target = view
        if "scene" in changes:                    # the data moves to the chosen scene; the old one is a plain scene again
            target = scene_view
            extras = dict(view.extras)
            extras.pop(KEY, None)
            if d.get("sid"):                      # the id by which an action's option knows a scene stays with that scene
                extras[KEY] = {"sid": d["sid"]}
            view.extras = extras
            _set_extras(target, **{k: copy.deepcopy(x) for k, x in d.items() if k != "sid"})
            force_360(target)
            target.folder = view.folder
        if "name" in changes:
            fields["nom"] = name.strip()
            if "scene" not in changes:
                view.name = unique_scene_name(sc, name.strip())
        if "text" in changes:
            fields["text"] = text
        if "manual" in changes:
            fields["enllacos_manuals"] = list(links_manual)
        if "excluded" in changes:
            fields["enllacos_exclosos"] = list(links_excluded)
        if "alt" in changes:
            if "scene" not in changes:            # a linked scene keeps its own eye: only the number is kept
                dz = float(alt) - point_alt(view)
                state = view.camera_state()
                x, y, z = state["target"]
                state["target"] = (x, y, z + dz)
                view.set_camera_state(state)
            fields["alt_ull"] = float(alt)
        if fields:
            _set_extras(target, **fields)
        if "scene" in changes:
            _ensure_folder(sc)
        if "floor" in changes:
            _place(sc, target, floor)
        if "doors" in changes:
            _put_data(sc, open_layers=list(open_layers) if open_layers else None)

    return run(history, mutate)


def edit_floor(history, scene, floor: str, name=None, color=None) -> bool:
    """A floor's name and colour in ONE undo step (``False``, no step, when nothing differs)."""
    cur = next((f for f in floors(scene) if f.id == floor), None)
    if cur is None:
        return False
    name = (name or "").strip() or None
    if (name is None or name == cur.name) and (color is None or color == cur.color):
        return False

    def mutate(sc):
        from core import scene_folders as SF
        items = visit_data(sc).get("floors", [])
        for f in items:
            if f.get("id") != floor:
                continue
            if name is not None and name != f.get("name"):
                f["name"] = name
                if f.get("folder") and SF.rename_folder(sc, f["folder"], name):
                    f["folder"] = name
            if color is not None:
                f["color"] = color
        _put_data(sc, floors=items)
    return run(history, mutate)
