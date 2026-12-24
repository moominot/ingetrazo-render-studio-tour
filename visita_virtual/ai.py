# SPDX-License-Identifier: GPL-3.0-or-later
"""What an AI agent connected to IngeTrazo can do with the tour: a guide and named actions.

IngeTrazo hands them to the agent (``ExtensionApp.set_ai_guide`` / ``add_ai_action``, docs/plugins.md of IngeTrazo). An IngeTrazo
without them simply has no agent for the tour: :func:`register` does nothing there.

Every edit goes through :mod:`points`, as the panel's do, and IngeTrazo joins what one action does into ONE undo step. Generating is
the panel's own Generate: the action starts it and returns, and another one says how it goes. The texts are for the agent, in English.
"""
from __future__ import annotations

import copy
import html
import math
import re
from pathlib import Path

from . import flow, points as P
from .settings import SIZES

GUIDE = """\
Makes a 360 tour of the model: points where the visitor stands, linked with arrows, exported as ONE HTML file with a panorama \
rendered by Blender at each point.

Words: a POINT is an eye position with a name, a text and a first direction to look. A ZONE groups points (a floor, the garden) and \
has its own map. Points and zones have ids (p1, f1): use the ids, not the names. get_tour lists the points in the order of the \
tour, zone by zone: "the last one" is the last of that list. A point's name is the tour's own: a saved scene of the document can \
have the same name and does not change with it.

How to work:
1. get_tour: what there is already. Never add a point where one stands.
2. Find where people walk. get_scene_info gives the bounds; the screenshot tool with view "top" and fit true shows the plan (it has \
no scale: do not measure on it, check each spot with find_floors). For each place, \
call find_floors with x, y: it returns the heights where a person fits, so you get the right storey and not the roof. Keep \
0.5 m or more of clearance_m, and do not stand a point where water is true. A table top also counts as a floor: look at it.
3. add_points, all in one call: one per room, and one at each door or turn so that consecutive points see each other. \
Links are made by themselves between points in sight at up to 12 m; put points 3 to 6 m apart.
4. Check with show_point and then screenshot. Fix with edit_point. This moves the user's 3D view.
5. generate with quality "preview" first (small pictures); give points to try only some of them. Even a preview takes minutes for \
each point, and a final can take hours: it returns at once (its progress window is reported as a cancelled dialog: that is \
expected and stops nothing); ask generation_status every 30 s or more, and do not edit the document meanwhile: make every change, and get every answer \
you need from the user, before generating. The time left is a rough guess, and the bar can stand still while a map is drawn. When it \
is done, pictures has the panorama of each point, if you can open files, and warnings says which points are linked to nothing. Use \
"final" when the user is happy with the preview.

The light, the sky, the style and the hidden layers of each point are kept in its scene, with Render Studio's settings. A new point \
copies them from the nearest point there was, or from the one given in like; the first one takes what the 3D view and Render Studio \
have now. To change them the user goes to the panel. \
Labels and switches on the model are made by the user in the panel. Metres, Z up.\
"""

_NUM = {"type": "number"}
_ID = {"type": "string", "description": "point id, as get_tour gives it"}
_ZONE = {"type": "string", "description": "zone id; \"\" for no zone"}
_TEXT = {"type": "string"}
_LOOK = {"type": "array", "items": _NUM, "minItems": 3, "maxItems": 3,
         "description": "[x, y, z] to look at first (default: level, the way the 3D view looks)"}
_EYE = {"type": "number", "minimum": 0.3, "maximum": 5.0, "description": "eye height above the floor"}


def _args(required=(), **props) -> dict:
    return {"type": "object", "properties": props, "required": list(required)}


def _plain(text: str) -> str:
    """A message of the panel without its links and colours."""
    return html.unescape(re.sub(r"<[^>]*>", "", re.sub(r"<br\s*/?>", "\n", text or ""))).strip()


class TourActions:
    """The actions, on the panel that the user sees: what they change shows there at once."""

    MIN_ROOM = 1.9            # metres a person needs above a floor
    MAX_LAYERS = 60           # surfaces looked through along one vertical

    def __init__(self, app, panel) -> None:
        self.app, self.panel = app, panel
        self._ended = None                                # how the last generation asked for here ended
        finished = panel._on_finished

        def on_finished(result, error) -> None:
            self._ended = (result, error)
            finished(result, error)
        panel._on_finished = on_finished

    # ---- Helpers ---------------------------------------------------------------------------
    @property
    def scene(self):
        return self.app.scene

    @property
    def history(self):
        return self.app.viewport.history

    def _idle(self) -> None:
        if self.panel._worker is not None:
            raise RuntimeError("the tour is being generated: wait for it, or cancel_generation")

    def _view(self, pid: str):
        view = next((v for v in P.point_views(self.scene) if P.data_of(v).get("id") == pid), None)
        if view is None:
            raise ValueError(f"there is no point {pid!r}; get_tour lists them")
        return view

    def _zone(self, zid: str) -> str:
        if zid and all(f.id != zid for f in P.floors(self.scene)):
            raise ValueError(f"there is no zone {zid!r}; get_tour lists them")
        return zid

    def _did(self, ok, what: str) -> None:
        if not ok:
            raise RuntimeError(f"{what}: " + str(self.history.last_error or self.history.last_rejected or "it was refused"))

    def _point(self, view) -> dict:
        d = P.data_of(view)
        return {"id": d.get("id"), "name": d.get("nom") or view.name, "zone": P.floor_of(view), "text": d.get("text") or "",
                "eye": [round(c, 3) for c in P.eye_of(view)], "eye_height": round(P.point_alt(view), 3),
                "heading": P.yaw_of(view), "links_by_hand": list(d.get("enllacos_manuals") or []),
                "links_excluded": list(d.get("enllacos_exclosos") or [])}

    def _out(self, quality: str, folder: str | None) -> Path:
        """The file a generation writes, as the panel names it."""
        where = folder or self.panel.settings.out_dir
        if not where:
            raise ValueError("no folder was ever chosen: give an absolute folder")
        path = Path(where)
        if not path.is_absolute() or not path.is_dir():
            raise ValueError(f"the folder must be absolute and exist: {where!r}")
        name = P.visit_data(self.scene).get("file_name") or "visita.html"
        return path / (Path(name).stem + "-preview.html" if quality == "preview" else name)

    # ---- Looking ----------------------------------------------------------------------------
    def get_tour(self) -> dict:
        scene = self.scene
        visit, d = P.to_visit(scene), P.visit_data(scene)
        return {"title": visit.title, "subtitle": visit.subtitle, "info": visit.info, "theme": visit.theme,
                "picture_width": int(d.get("size") or 2048), "file_name": d.get("file_name") or "visita.html",
                "folder": self.panel.settings.out_dir or None,
                "zones": [{"id": f.id, "name": f.name, "color": f.color, "has_map": bool(f.map_scene)} for f in visit.floors],
                "points": [self._point(v) for v in P.point_views(scene)],
                "labels": len(visit.labels), "switches": len(getattr(visit, "actions", ())),
                "render_studio": self.panel._render_studio_here(), "generating": self.panel._worker is not None}

    def find_floors(self, x: float, y: float) -> dict:
        """The surfaces under (x, y) with room for a person, from the lowest."""
        lo, hi = self.scene.bounds()
        if lo is None:
            return {"floors": []}
        cast, floors = self.app.cast_ray, []
        z = hi.z() + 1.0
        for _k in range(self.MAX_LAYERS):
            down = cast((x, y, z), (0.0, 0.0, -1.0))
            if down is None:
                break
            z -= down
            room = cast((x, y, z + 0.02), (0.0, 0.0, 1.0))
            if room is None or room >= self.MIN_ROOM:
                floors.append({"z": round(z, 3), "headroom_m": None if room is None else round(room, 2),
                               "clearance_m": self._clearance(x, y, z + P.DEFAULT_EYE), "water": self._is_water(x, y, z)})
            z -= 0.005
        return {"floors": floors[::-1], "note": "headroom_m null: open sky. clearance_m: nearest wall or object at eye height, up to 5."}

    def _is_water(self, x, y, z) -> bool:
        """Whether the surface at ``z`` is water: a ray that goes on through water does not stop there."""
        if not hasattr(self.app, "face_finish"):
            return False
        there = self.app.cast_ray((x, y, z + 0.02), (0.0, 0.0, -1.0), 0.04,
                                  passable=lambda face, placement: self.app.face_finish(face, placement) == "water")
        return there is None

    def _clearance(self, x, y, z, reach: float = 5.0) -> float:
        hits = [self.app.cast_ray((x, y, z), (math.cos(a), math.sin(a), 0.0), reach)
                for a in (k * math.pi / 8 for k in range(16))]
        return round(min([h for h in hits if h is not None], default=reach), 2)

    def show_point(self, id: str) -> dict:  # noqa: A002 - the word the agent uses
        self._idle()
        view = self._view(id)
        scenes = getattr(getattr(self.app.window, "tray", None), "scenes", None)
        if scenes is not None and hasattr(scenes, "show_view"):
            scenes.show_view(view, animate=False)        # no glide: the agent's next call is the picture
        else:
            self.panel._show_scene(view)
        return {"shown": id, "eye": [round(c, 3) for c in P.eye_of(view)]}

    # ---- Editing ----------------------------------------------------------------------------
    def add_points(self, points: list) -> dict:
        self._idle()
        self.panel._studio_panel()               # its settings are kept in the scene only once its panel is built
        made, before = [], P.point_views(self.scene)
        for p in points:
            like = self._view(p["like"]) if p.get("like") else None
            view = P.add_point(self.history, self.scene, self.app.viewport.camera, (p["x"], p["y"], p["z"]),
                               tuple(p["look_at"]) if p.get("look_at") else None,
                               alt=p.get("eye_height", self.panel.settings.eye_height), name=(p.get("name") or "").strip() or None,
                               floor=self._zone(p.get("zone", "")))
            self._did(view, "the point could not be made")
            if like is None and before:
                like = min(before, key=lambda v: math.dist(P.eye_of(v), P.eye_of(view)))
            if like is not None:
                self._did(self._dress(view, like), "it did not take the look of the other point")
            if p.get("text"):
                self._did(P.set_point(self.history, self.scene, view, text=p["text"]), "its text was not kept")
            made.append(self._point(view))
        self.panel._done()
        return {"added": made}

    def _dress(self, view, like) -> bool:
        """``view`` takes the look of the point ``like``: style, shadows, what is hidden and the Render Studio settings."""
        def mutate(_scene):
            for name in ("style", "shadows", "hidden_layers", "hidden_objects", "hidden_shown", "section", "georef"):
                if hasattr(like, name):
                    setattr(view, name, copy.deepcopy(getattr(like, name)))
            if P.has_render_studio(like):
                view.extras = {**view.extras, P.RS_KEY: copy.deepcopy(like.extras[P.RS_KEY])}
                P.force_360(view)
        return P.run(self.history, mutate)

    def edit_point(self, id: str, name=None, text=None, zone=None, eye_height=None, position=None, look_at=None,  # noqa: A002
                   links_by_hand=None, links_excluded=None) -> dict:
        self._idle()
        view = self._view(id)
        for other in [*(links_by_hand or []), *(links_excluded or [])]:
            self._view(other)
        if zone is not None:
            self._zone(zone)
        P.edit_point(self.history, self.scene, view, name=name, text=text, floor=zone, alt=eye_height,
                     links_manual=links_by_hand, links_excluded=links_excluded)
        if position is not None or look_at is not None:
            self._did(self._aim(view, position, look_at), "the point was not moved")
        self.panel._done()
        return self._point(view)

    def _aim(self, view, position, look_at) -> bool:
        """The eye over another spot of the floor and/or looking elsewhere; the rest of the scene stays."""
        from PySide6.QtGui import QVector3D
        eye = P.eye_of(view)
        old = view.target
        ahead = tuple(old[k] - eye[k] for k in range(3))
        if position is not None:
            eye = (position[0], position[1], position[2] + P.point_alt(view))
        if look_at is not None:
            ahead = tuple(look_at[k] - eye[k] for k in range(3))
            if math.dist(ahead, (0.0, 0.0, 0.0)) < 1e-6:
                raise ValueError("look_at is the eye itself")
        cam = P.eye_camera(self.app.viewport.camera, eye, ahead)

        def mutate(_scene):
            state = view.camera_state()
            state.update(target=tuple(QVector3D(cam.target).toTuple()), distance=cam.distance, yaw=cam.yaw, pitch=cam.pitch)
            view.set_camera_state(state)
        return P.run(self.history, mutate)

    def remove_points(self, ids: list) -> dict:
        self._idle()
        for view in [self._view(i) for i in dict.fromkeys(ids)]:
            self._did(P.remove_point(self.history, self.scene, view), "a point was not removed")
        self.panel._done()
        return {"points_left": len(P.point_views(self.scene))}

    def _removal(self, ids: list) -> str:
        names = [self._point(self._view(i))["name"] for i in dict.fromkeys(ids)]
        return f"Remove {len(names)} point(s) of the tour: {', '.join(names)}?"

    def add_zone(self, name: str, color=None) -> dict:
        self._idle()
        zid = P.add_floor(self.history, self.scene, name)
        self._did(zid, "the zone could not be made")
        if color:
            self._did(P.set_floor_color(self.history, self.scene, zid, self._color(color)), "its colour was not kept")
        self.panel._done()
        return {"id": zid, "name": name}

    def edit_zone(self, id: str, name=None, color=None) -> dict:  # noqa: A002
        self._idle()
        P.edit_floor(self.history, self.scene, self._zone(id), name=name, color=self._color(color) if color else None)
        self.panel._done()
        return next({"id": f.id, "name": f.name, "color": f.color} for f in P.floors(self.scene) if f.id == id)

    @staticmethod
    def _color(text: str) -> str:
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", text):
            raise ValueError("color is #rrggbb")
        return text

    def set_tour(self, title=None, subtitle=None, info=None, theme=None, picture_width=None, file_name=None) -> dict:
        self._idle()
        new = {"title": title, "subtitle": subtitle, "info": info, "theme": theme, "size": picture_width,
               "file_name": None if file_name is None else flow.safe_file_name(file_name)}
        self._did(P.set_visit(self.history, self.scene, **{k: v for k, v in new.items() if v is not None}), "it was not kept")
        self.panel._done()
        return {k: v for k, v in self.get_tour().items() if k not in ("points", "zones")}

    # ---- Generating -------------------------------------------------------------------------
    def generate(self, quality: str = "preview", folder: str | None = None, points: list | None = None) -> dict:
        """The panel's Generate. ``folder`` is for this time only: the user's own stays chosen."""
        self._idle()
        if points is not None:
            if quality == "final":
                raise ValueError("points is only for a preview: the final tour has them all")
            for pid in points:
                self._view(pid)
        out = self._out(quality, folder)
        self._ended = None
        settings = self.panel.settings
        kept, settings.out_dir = settings.out_dir, str(out.parent)
        try:
            self.panel.generate_clicked(quick=quality == "preview", only=points)
        finally:
            settings.out_dir = kept
        if self.panel._worker is None and self._ended is None:       # it did not start: the panel says why
            raise RuntimeError(_plain(self.panel.message.text()) or "it did not start")
        return {"file": str(out), **self.generation_status()}

    def _overwrites(self, quality: str = "preview", folder: str | None = None, points: list | None = None):
        out = self._out(quality, folder)
        if quality == "final" and out.exists():
            return f"{out} already exists and would be replaced. Generate over it?"
        return None

    def generation_status(self) -> dict:
        said = _plain(self.panel.message.text())
        if self.panel._worker is not None:
            return {"state": "cancelling" if self.panel._cancel.is_set() else "running",
                    "percent": round(self.panel.progress.value() / 10), "message": said}
        if self._ended is None:
            return {"state": "idle"}
        result, error = self._ended
        if error is None:
            return {"state": "done", "file": str(result.html), "pictures": {k: str(v) for k, v in result.panos.items()},
                    "warnings": [text.format(**values) for text, values in result.warnings]}
        if isinstance(error, flow.Cancelled):
            return {"state": "cancelled", "message": said}
        return {"state": "failed", "message": str(error) or type(error).__name__}

    def cancel_generation(self) -> dict:
        if self.panel._worker is not None:
            self.panel._cancel.set()
        return self.generation_status()


def register(app, panel):
    """Offer the actions to the agent; ``None`` in an IngeTrazo that has no such thing."""
    if not hasattr(app, "add_ai_action"):
        return None
    t = TourActions(app, panel)
    app.set_ai_guide(GUIDE, title="Render Studio 360 Tour")
    add = app.add_ai_action
    ids = {"type": "array", "items": _ID, "minItems": 1}
    links = {"type": "array", "items": _ID}
    spot = {"type": "array", "items": _NUM, "minItems": 3, "maxItems": 3, "description": "[x, y, z] on the floor"}
    color = {"type": "string", "description": "#rrggbb"}

    add("get_tour", t.get_tour, "The tour as it is: title, zones, points with their ids and positions, output file.", changes="nothing")
    if hasattr(app, "cast_ray"):
        add("find_floors", t.find_floors, "The heights at x, y where a person can stand, with headroom, clearance and whether it is water.",
            params=_args(("x", "y"), x=_NUM, y=_NUM), changes="nothing")
    add("show_point", t.show_point, "Put the 3D view at a point's eye; then take a screenshot to check it.",
        params=_args(("id",), id=_ID), changes="nothing")
    add("add_points", t.add_points, "Add points to the tour, in visiting order. z is the FLOOR's height, not the eye's.",
        params=_args(("points",), points={"type": "array", "minItems": 1, "maxItems": 60, "items": _args(
            ("x", "y", "z", "name"), x=_NUM, y=_NUM, z=_NUM, name=_TEXT, text=_TEXT, zone=_ZONE, look_at=_LOOK, eye_height=_EYE,
            like={"type": "string", "description": "id of the point to copy the light and look from (default: the nearest)"})}))
    add("edit_point", t.edit_point, "Change a point: only what is given.",
        params=_args(("id",), id=_ID, name=_TEXT, text=_TEXT, zone=_ZONE, eye_height=_EYE, position=spot, look_at=_LOOK,
                     links_by_hand=links, links_excluded=links))
    add("remove_points", t.remove_points, "Remove points from the tour.", params=_args(("ids",), ids=ids), confirm=t._removal)
    add("add_zone", t.add_zone, "Add a zone (a floor, the garden); returns its id for add_points and edit_point.",
        params=_args(("name",), name=_TEXT, color=color))
    add("edit_zone", t.edit_zone, "Rename a zone or change its colour.", params=_args(("id",), id=_ZONE, name=_TEXT, color=color))
    add("set_tour", t.set_tour, "Title, texts, theme (clar = light, fosc = dark), picture width in pixels and file name.",
        params=_args((), title=_TEXT, subtitle=_TEXT, info=_TEXT, theme={"type": "string", "enum": ["clar", "fosc"]},
                     picture_width={"type": "integer", "enum": list(SIZES)}, file_name=_TEXT))
    add("generate", t.generate, "Start making the tour's HTML and return; follow it with generation_status. Asks to "
        "confirm only when a final tour would replace a file.",
        params=_args((), quality={"type": "string", "enum": ["preview", "final"], "default": "preview"},
                     folder={"type": "string", "description": "absolute; default: the one the user chose last"},
                     points={**ids, "description": "only these points, for a preview (default: all)"}),
        changes="outside", confirm=t._overwrites)
    add("generation_status", t.generation_status, "How the generation goes, and the file once it is done.", changes="nothing")
    add("cancel_generation", t.cancel_generation, "Stop the generation. What was rendered is kept for the next one.", changes="outside")
    return t
