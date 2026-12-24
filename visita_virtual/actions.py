# SPDX-License-Identifier: GPL-3.0-or-later
"""Actions: buttons placed on the model, like the labels, that change the panorama of ONE point without moving the eye.

An action has options («On» / «Off», «Morning» / «Noon» / «Night», one sofa or another). The FIRST option is what the point already
shows; every other one is a scene of its own (layers, hidden objects, light, hour, style and Render Studio settings), rendered from the
eye of the point whatever camera that scene keeps. A point can have several actions.

Actions are not combined: choosing an option of one puts the others back. They can be CHAINED instead: an action with ``when`` =
``[action id, option id]`` is only there while that option is shown, and its first option is that very picture.

Where it lives: ``scene.plugin_data["ingetrazo_visita"]["actions"] = [{id, point, pos, normal, name, icon, when, options: [{id, name,
scene}]}]``. ``scene`` is the id the option's scene keeps in its own extras (``sid``), so it survives a new name; the first option has
none. The same scene can serve several points («Night»): each one renders it from its own eye. Every change is ONE undo step.
"""
from __future__ import annotations

import copy

from . import labels as L, points as P
from .model import Point
from .texts import tr

ICONS = ("light", "sun", "furniture", "material", "plant", "swap")
DEFAULT_ICON = "light"
MAX_OPTIONS = 12


# ---- Reading --------------------------------------------------------------------------
def _clean(raw) -> dict | None:
    base = L._clean(raw)                       # id, position and normal follow the same rules as a label's
    if base is None or not raw.get("point"):
        return None
    options, seen = [], set()
    for o in raw.get("options") or []:
        if isinstance(o, dict) and o.get("id") and str(o["id"]) not in seen:
            seen.add(str(o["id"]))
            options.append({"id": str(o["id"]), "name": str(o.get("name") or "").strip(),
                            "scene": str(o.get("scene") or "") if options else ""})
    if not options:
        return None
    when = raw.get("when")
    when = [str(when[0]), str(when[1])] if isinstance(when, (list, tuple)) and len(when) == 2 else None
    icon = str(raw.get("icon") or "")
    return {"id": base["id"], "point": str(raw["point"]), "pos": base["pos"], "normal": base["normal"],
            "name": str(raw.get("name") or "").strip(), "icon": icon if icon in ICONS else DEFAULT_ICON, "when": when,
            "options": options[:MAX_OPTIONS]}


def actions(scene) -> list:
    """The actions of the visit, as clean dicts (a copy)."""
    out = [_clean(r) for r in P.visit_data(scene).get("actions", []) or []]
    return [c for c in out if c]


def get(scene, action_id: str) -> dict | None:
    return next((a for a in actions(scene) if a["id"] == action_id), None)


def title(action: dict) -> str:
    return action["name"] or tr("Action")


def option(action: dict, option_id: str) -> dict | None:
    return next((o for o in action["options"] if o["id"] == option_id), None)


def scene_of(scene, sid: str):
    """The scene (``SavedView``) an option shows, by its id (``None``: it was deleted)."""
    return next((v for v in scene.saved_views if sid and P.data_of(v).get("sid") == sid), None)


def option_view(scene, action_id: str, option_id: str):
    """The scene behind an option; for the first one, the one of the picture it starts from (the point's, or the chained option's)."""
    items = {a["id"]: a for a in actions(scene)}
    for _k in range(len(items) + 1):
        a = items.get(action_id)
        o = option(a, option_id) if a else None
        if o is None:
            return None
        if o["scene"]:
            return scene_of(scene, o["scene"])
        parent = condition(items, a)
        if parent is None:
            return next((v for v in P.point_views(scene) if P.data_of(v).get("id") == a["point"]), None)
        action_id, option_id = parent
    return None


def condition(items: dict, action: dict):
    """``(action id, option id)`` the action hangs from, or ``None``: always there. One that points at something that is gone, at
    another point's action or, in the end, at itself does not count."""
    first, seen, cur = None, {action["id"]}, action
    while cur["when"]:
        parent = items.get(cur["when"][0])
        if parent is None or parent["point"] != action["point"] or option(parent, cur["when"][1]) is None:
            break
        if parent["id"] in seen:
            return None
        first = first or tuple(cur["when"])
        seen.add(parent["id"])
        cur = parent
    return first


def possible_parents(scene, point_id: str, action_id: str = "") -> list:
    """The actions of the point one can be chained to: not itself nor the ones that hang from it."""
    items = {a["id"]: a for a in actions(scene)}

    def hangs(a):
        while a is not None:
            if a["id"] == action_id:
                return True
            up = condition(items, a)
            a = items.get(up[0]) if up else None
        return False
    return [a for a in items.values() if a["point"] == point_id and not hangs(a)]


def point_scene_choices(scene) -> list:
    """The scenes an option can use: the ones that are neither a point nor a map."""
    return P.free_scenes(scene)


# ---- Changing (one undo step each) ----------------------------------------------------
def _put(sc, items: list) -> None:
    P._put_data(sc, actions=items)


def _free_id(taken, letter: str) -> str:
    n = 1
    while f"{letter}{n}" in taken:
        n += 1
    return f"{letter}{n}"


def _sid(sc, view) -> str:
    """The id a scene keeps for the options (given to it the first time)."""
    sid = P.data_of(view).get("sid")
    if not sid:
        sid = _free_id({P.data_of(v).get("sid") for v in sc.saved_views}, "s")
        P._set_extras(view, sid=sid)
    return str(sid)


def _new_scene(sc, source, label: str):
    """A plain scene that starts as a copy of ``source`` (everything it shows and its Render Studio settings)."""
    view = copy.copy(source)
    view.__dict__ = copy.deepcopy(source.__dict__)
    view.extras.pop(P.KEY, None)
    view.name = P.unique_scene_name(sc, label)
    P.force_360(view)
    sc.saved_views.append(view)
    P._ensure_folder(sc)
    return view


NEW = object()           # an option's ``view``: make its scene, a copy of what the action starts from


def save_action(history, scene, action_id=None, point=None, pos=None, normal=None, name=None, icon=None, when=None, options=None):
    """Make an action (``action_id`` None: ``point`` and ``pos`` are needed) or change one, as ONE undo step. ``options``: all of them in
    order, ``[{id or None, name, view}]``, where ``view`` is a scene, :data:`NEW` or ``None`` (as it is; the first one always).
    ``when``: ``(action id, option id)`` or ``None``. Returns the action's id (``None``: it failed)."""
    made = {}

    def mutate(sc):
        items = actions(sc)
        if action_id is None:
            aid = _free_id({a["id"] for a in items}, "a")
            act = {"id": aid, "point": str(point), "pos": [float(c) for c in pos],
                   "normal": [float(c) for c in normal] if normal is not None else None, "options": []}
            items.append(act)
        else:
            aid = action_id
            act = next(a for a in items if a["id"] == aid)
        act.update(name=(name or "").strip(), icon=icon if icon in ICONS else DEFAULT_ICON, when=list(when) if when else None)
        old = {o["id"]: o for o in act["options"]}
        taken = set(old) | {o.get("id") for o in options}
        point_view = next(v for v in P.point_views(sc) if P.data_of(v).get("id") == act["point"])
        source = (option_view(sc, *when) if when else None) or point_view
        out = []
        for o in options:
            oid = o.get("id") or _free_id(taken, "o")
            taken.add(oid)
            label = (o.get("name") or "").strip()
            sid = old.get(oid, {}).get("scene", "")
            view = o.get("view")
            if not out:
                sid = ""                                       # the first one is what is already there
            elif view is NEW:
                sid = _sid(sc, _new_scene(sc, source, f"{P.data_of(point_view).get('nom') or point_view.name} · {label or oid}"))
            elif view is not None:
                sid = _sid(sc, view)
            out.append({"id": oid, "name": label, "scene": sid})
        act["options"] = out
        _put(sc, items)
        made["id"] = aid
    return made.get("id") if P.run(history, mutate) else None


def remove_action(history, scene, action_id: str) -> bool:
    """The action goes; the scenes of its options stay in the Scenes tab. The ones chained to it are always there from then on."""
    if get(scene, action_id) is None:
        return False

    def mutate(sc):
        items = [a for a in actions(sc) if a["id"] != action_id]
        for a in items:
            if a["when"] and a["when"][0] == action_id:
                a["when"] = None
        _put(sc, items)
    return P.run(history, mutate)


def update_option(history, scene, view, camera, settings=None, style=None) -> bool:
    """The option's scene takes what the 3D view shows (layers, hidden objects, light, style, Render Studio settings). Its camera does
    not matter (the panorama is made from the eye of the point) and stays."""
    def mutate(sc):
        keep = view.camera_state()
        view.recapture(sc, camera, style)
        view.set_camera_state(keep)
        if isinstance(settings, dict) and settings:
            view.extras = {**view.extras, P.RS_KEY: copy.deepcopy(settings)}
        P.force_360(view)
    return P.run(history, mutate)


# ---- The export ------------------------------------------------------------------------
def view_id(point_id: str, sid: str) -> str:
    return f"{point_id}__{sid}"


def plan(scene, points: list, items: list) -> tuple:
    """``(extra points, warnings)``: the pictures the options need besides the points' own, as :class:`Point` objects that stand at the
    eye of their point and show the option's scene (one per point and scene, however many options use it)."""
    out, warnings, by = {}, [], {p.id: p for p in points}
    for a in items:
        p = by.get(a["point"])
        if p is None:
            continue
        for o in a["options"][1:]:
            view = scene_of(scene, o["scene"])
            if view is None:
                warnings.append(("The option «{option}» of «{name}» has no scene: it is left out.",
                                 {"option": o["name"] or o["id"], "name": title(a)}))
                continue
            vid = view_id(p.id, o["scene"])
            out.setdefault(vid, Point(id=vid, name=f"{p.name} · {o['name'] or view.name}", scene_name=view.name, eye=p.eye))
    return list(out.values()), warnings


def manifest_fields(points: list, items: list, ready) -> tuple:
    """``({point id: {"actions": […], "views": […]}}, warnings)`` for the page. ``ready``: the ids of the pictures there are. An option
    without its picture is left out, and so is an action left with a single option, with what hangs from it."""
    from .links import yaw_pitch
    out, warnings, ready = {}, [], set(ready)
    known = {a["id"]: a for a in items}
    for p in points:
        mine = [a for a in items if a["point"] == p.id]
        kept: dict = {}
        for a in mine:
            opts = [a["options"][0]] + [o for o in a["options"][1:] if o["scene"] and view_id(p.id, o["scene"]) in ready]
            if len(opts) > 1:
                kept[a["id"]] = opts
            else:
                warnings.append(("The action «{name}» has only one option: it does not appear in the visit.", {"name": title(a)}))

        def path(a):
            """The choices that lead to the action (``{action: option}``, the first options not said), or None: it cannot be reached."""
            up = condition(known, a)
            if up is None:
                return {}
            before = path(known[up[0]])
            opts = kept.get(up[0])
            if before is None or opts is None or up[1] not in {o["id"] for o in opts}:
                return None
            return before if up[1] == opts[0]["id"] else {**before, up[0]: up[1]}

        acts, views = [], []
        for a in mine:
            opts = kept.get(a["id"])
            base = path(a) if opts else None
            if base is None:
                continue
            yaw, pitch = yaw_pitch(p.eye, a["pos"])
            item = {"id": a["id"], "yaw": round(yaw, 2), "pitch": round(max(-90.0, min(90.0, pitch)), 2), "name": a["name"], "icon": a["icon"],
                    "options": [{"id": o["id"], "name": o["name"] or tr("Option {n}", n=k)} for k, o in enumerate(opts, 1)]}
            up = condition(known, a)
            if up:
                item["when"] = list(up)
            acts.append(item)
            views += [{"id": view_id(p.id, o["scene"]), "scene": o["scene"], "set": {**base, a["id"]: o["id"]}} for o in opts[1:]]
        if acts:
            out[p.id] = {"actions": acts, "views": views}
    return out, warnings


def warnings_for(points: list, items: list, scene, project) -> list:
    """The actions their own point does not see: they are in the page all the same (or their pictures could not be reached)."""
    eyes = {p.id: p for p in points}
    anchors = [{"id": a["id"], "pos": a["pos"], "normal": a["normal"], "text": "", "icon": "info"} for a in items if a["point"] in eyes]
    if not anchors:
        return []
    _tags, seen = project(points, anchors, scene)
    import math
    return [("The action «{name}» is not seen from «{point}»: its button floats in front of what hides it.",
             {"name": title(a), "point": eyes[a["point"]].name}) for a in items
            if a["point"] in eyes and a["point"] not in seen.get(a["id"], []) and math.dist(eyes[a["point"]].eye, a["pos"]) <= L.MAX_DIST]
