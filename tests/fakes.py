"""Stand-ins for the other owners' modules, and a bare application for the panel."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QVector3D as V

from visita_virtual.model import Link


# ---- the modules of C and B (docs/CONTRACTE.md) ----------------------------------------
class Calls:
    def __init__(self) -> None:
        self.log: list = []


def make_deps(calls: Calls | None = None, cancel_after=None, fail_map=False, island=False):
    from visita_virtual import flow
    calls = calls if calls is not None else Calls()

    def render_panos(app, points, size=2048, out_dir=None, quality=85, progress=None, cancelled=None):
        calls.log.append(("panos", [p.id for p in points], size, quality))
        out = {}
        for i, p in enumerate(points):
            if cancelled is not None and cancelled():
                raise flow.Cancelled()
            f = Path(out_dir) / f"{p.id}.jpg"
            f.write_bytes(b"\xff\xd8fake")
            out[p.id] = f
            if progress:
                progress(i + 1, len(points), f"pano {p.name}")
        return out

    def compute_links(points, scene, max_dist=12.0, max_links=4, open_layers=None):
        calls.log.append(("links", max_dist, max_links))
        out = {p.id: [] for p in points}
        if island:
            return out
        for a, b in zip(points, points[1:]):
            out[a.id].append(Link(b.id, 90.0, 0.0, 3.0))
            out[b.id].append(Link(a.id, -90.0, 0.0, 3.0))
        return out

    def render_map(app, map_scene, points, out_path, width=1600):
        calls.log.append(("map", map_scene, width))
        if fail_map:
            raise RuntimeError("no blender")
        Path(out_path).write_bytes(b"\xff\xd8map")
        return {p.id: (0.1 * (i + 1), 0.5) for i, p in enumerate(points)}

    def build_html(manifest, assets, out_path, theme="clar", css_extra=None, image_format="jpeg", quality=85,
                   mode="single"):
        calls.log.append(("html", manifest, sorted(assets), theme, css_extra, image_format, mode))
        Path(out_path).write_text("<html>fake</html>", encoding="utf-8")
        return Path(out_path)

    return flow.Deps(render_panos=render_panos, compute_links=compute_links, render_map=render_map,
                     build_html=build_html), calls


# ---- a bare application ----------------------------------------------------------------
class FakeViewport:
    def __init__(self, scene, history, camera) -> None:
        self.scene, self.history, self.camera = scene, history, camera
        self.active_tool = None
        self.updates = 0

    def update(self):
        self.updates += 1

    def notify_scene_changed(self):
        pass

    def set_active_tool(self, tool):
        if self.active_tool is not None:
            self.active_tool.on_deactivate(self)
        self.active_tool = tool
        if tool is not None:
            tool.on_activate(self)

    def setFocus(self):  # noqa: N802
        pass

    def flash_status(self, *_a):
        pass

    def refresh_status_hint(self):
        pass


class FakeApp:
    def __init__(self) -> None:
        from core.camera import OrbitCamera
        from core.group import Group
        from core.history import History
        from core.mesh import Mesh
        from core.scene import Scene
        self.scene = Scene()
        mesh = Mesh()
        # a floor 10 × 8 and a wall
        mesh.add_face([V(0, 0, 0), V(10, 0, 0), V(10, 8, 0), V(0, 8, 0)])
        mesh.add_face([V(0, 0, 0), V(10, 0, 0), V(10, 0, 3), V(0, 0, 3)])
        self.scene.groups.append(Group(mesh, name="Casa"))
        self.history = History(self.scene)
        cam = OrbitCamera()
        cam.target = V(5, 4, 1.0)
        cam.distance = 15.0
        self.viewport = FakeViewport(self.scene, self.history, cam)
        self.window = None
        self.overlays: list = []
        self.listeners: list = []

    @property
    def key(self):
        return "visita_virtual"

    def add_overlay(self, fn):
        self.overlays.append(fn)

    def on_document_changed(self, fn):
        self.listeners.append(fn)

    def world_to_pixels(self, pts):
        import numpy as np
        a = np.asarray(pts, dtype=float)
        return a[:, 0] * 10.0, a[:, 1] * 10.0, np.ones(len(a), dtype=bool)


# ---- the tree of zones, as the panel shows it ------------------------------------------
def tree_rows(panel) -> list:
    """``[(kind, id, text)]`` of every row of the panel's tree, in order (a zone, then its points)."""
    out = []
    for z in panel.tree.zone_items():
        out.append(("zone", panel.tree.id_of(z), z.text(0)))
        for k in range(z.childCount()):
            c = z.child(k)
            out.append(("point", panel.tree.id_of(c), c.text(0)))
    return out


def label_rows(panel) -> list:
    """``[(kind, id, text)]`` of the label rows (under their points, or in the group of unseen ones), in tree order."""
    out = []
    def walk(item):
        for k in range(item.childCount()):
            c = item.child(k)
            if panel.tree.kind_of(c) == "label":
                out.append(("label", panel.tree.id_of(c), c.text(0)))
            walk(c)
    for top in panel.tree.top_items():
        walk(top)
    return out


def point_ids(panel) -> list:
    return [i for kind, i, _t in tree_rows(panel) if kind == "point"]


def two_zones(panel, app):
    """Two zones, two points on each, no maps. Returns the zones' ids."""
    from visita_virtual import points as P
    panel.add_floor()
    a = panel._floor
    for x in (1.0, 3.0):
        P.add_point(app.history, app.scene, app.viewport.camera, (x, 1.0, 0.0), None, floor=a)
    panel.add_floor()
    b = panel._floor
    for x in (5.0, 7.0):
        P.add_point(app.history, app.scene, app.viewport.camera, (x, 1.0, 3.0), None, floor=b)
    panel.refresh()
    return a, b


# ---- Render Studio, with and without its host API (no GPU, no Blender) ---------------------
class FakeSession:
    """What ``open_preview(host=…)`` gives back: the parts of Render Studio's ``HostSession`` the visit uses."""

    def __init__(self, rs, spec: dict) -> None:
        from types import SimpleNamespace
        self.rs = rs
        self.spec = SimpleNamespace(**{"on_close": None, **spec})
        self.alive = True
        self.dirty = False
        self.closed = None                      # (reason, restore)

    def _ctx(self):
        from types import SimpleNamespace
        return SimpleNamespace(camera=lambda: self.rs.camera, camera_changed=self.rs.camera_changed,
                               settings=lambda: dict(self.rs.settings), scene_data=lambda: dict(self.rs.settings),
                               dirty=self.dirty)

    def save(self) -> bool:
        action = next(a for a in self.spec.actions if a.get("primary"))
        ok = action["callback"](self._ctx())
        if ok is not False and action.get("closes", True):
            self.close("saved", restore=False)
        return ok is not False

    def close(self, reason="host", restore=False) -> None:
        if self.alive:
            self.alive, self.closed = False, (reason, restore)
            if callable(self.spec.on_close):
                self.spec.on_close(reason)

    def user_closes(self) -> bool:
        """X / Esc: asks ``confirm_close`` when there are changes."""
        if self.dirty and callable(self.spec.confirm_close):
            answer = self.spec.confirm_close(self._ctx())
            if answer == "cancel":
                return False
            if answer == "save":
                return self.save()
        self.close("discarded", restore=True)
        return True


class FakeRS:
    """Render Studio's panel: ``host_api_version=1`` with the API, absent (a plain ``open_preview()``) without it."""

    def __init__(self, camera, host_api: bool = True) -> None:
        self.camera, self.camera_changed = camera, False
        self.settings = {"output": {"projection": "360"}, "sky": {"turbidity": 3}}
        self.opened_plain = 0
        self.sessions: list = []
        if host_api:
            self.host_api_version = 1

    def open_preview(self, host=None):
        if host is None:
            self.opened_plain += 1
            return object()
        for old in self.sessions:
            old.close("replaced", restore=True)
        s = FakeSession(self, host)
        self.sessions.append(s)
        return s

    def studio_panel(self):
        return self


def install_fake_rs(app, rs) -> None:
    from types import SimpleNamespace
    dock = SimpleNamespace(widget=lambda: rs)
    app.window = SimpleNamespace(extension_panels=lambda: {"extension_render_studio": dock})
