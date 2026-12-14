# SPDX-License-Identifier: GPL-3.0-or-later
"""A small test house for the panorama, link and map tests: three rooms with doors, built with the core's own API.

::

    A (0..5 × 0..4)  --door at x=5, y 1.2..2.4-->  B (5..10 × 0..4)
    A               --door at y=4, x 2.0..3.2-->  C (0..5 × 4..8)

Eyes: A (2.5, 2, 1.6), B (7.5, 2, 1.6), C (2.5, 6, 1.6). B and C do not see each other (the walls are in between).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
REPO = Path(__file__).resolve().parents[1]
#: IngeTrazo's source (INGETRAZO_SRC) and, when Render Studio is not installed in the program, its repo (RENDER_STUDIO_SRC; by default the
#: sibling folder): both are only read.
for _p in (os.environ.get("INGETRAZO_SRC"), str(REPO),
           os.environ.get("RENDER_STUDIO_SRC") or str(REPO.parent / "ingetrazo-render-studio")):
    if _p and os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from PySide6.QtGui import QVector3D as V  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


def qapp():
    return QApplication.instance() or QApplication([])

H = 2.8
T = 0.1

EYES = {"sala_a": (2.5, 2.0, 1.6), "sala_b": (7.5, 2.0, 1.6), "sala_c": (2.5, 6.0, 1.6)}
NAMES = {"sala_a": "Sala A", "sala_b": "Sala B", "sala_c": "Sala C"}

_FACES = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))


def add_box(mesh, lo, hi, color) -> None:
    p = [V(hi[0] if a else lo[0], hi[1] if b else lo[1], hi[2] if c else lo[2])
         for c in (0, 1) for b in (0, 1) for a in (0, 1)]
    for f in _FACES:
        mesh.add_face([p[k] for k in f]).attrs["color"] = (*color, 1.0)


def build_house(sc=None):
    """The house in ``sc`` (a new scene by default)."""
    if sc is None:
        from core.scene import Scene
        sc = Scene()
    m = sc.mesh
    wall, wood, stone = (0.85, 0.83, 0.78), (0.55, 0.38, 0.22), (0.35, 0.45, 0.5)
    add_box(m, (0, 0, -0.1), (5, 8, 0), wood)
    add_box(m, (5, 0, -0.1), (10, 4, 0), stone)
    add_box(m, (-T, -T, H), (10 + T, 8 + T, H + 0.1), wall)
    # outer walls
    # south wall with a window in A (x 1.2..3.2) and one in B (x 6..8), sill 0.9, head 2.1
    for x0, x1 in ((-T, 1.2), (3.2, 6.0), (8.0, 10 + T)):
        add_box(m, (x0, -T, 0), (x1, T, H), wall)
    for x0, x1 in ((1.2, 3.2), (6.0, 8.0)):
        add_box(m, (x0, -T, 0), (x1, T, 0.9), wall)
        add_box(m, (x0, -T, 2.1), (x1, T, H), wall)
    add_box(m, (-T, T, 0), (T, 8 + T, H), wall)                   # west
    add_box(m, (10 - T, T, 0), (10 + T, 4, H), wall)              # east of B
    add_box(m, (-T, 8 - T, 0), (5 + T, 8 + T, H), wall)           # north of C
    add_box(m, (5 - T, 4, 0), (5 + T, 8 + T, H), wall)            # east of C
    add_box(m, (5 - T, 4 - T, 0), (10 + T, 4 + T, H), wall)       # north of B
    # A | B with a door (y 1.2..2.4, 2.1 high)
    add_box(m, (5 - T, T, 0), (5 + T, 1.2, H), wall)
    add_box(m, (5 - T, 2.4, 0), (5 + T, 4 - T, H), wall)
    add_box(m, (5 - T, 1.2, 2.1), (5 + T, 2.4, H), wall)
    # A | C with a door (x 2.0..3.2)
    add_box(m, (T, 4 - T, 0), (2.0, 4 + T, H), wall)
    add_box(m, (3.2, 4 - T, 0), (5 - T, 4 + T, H), wall)
    add_box(m, (2.0, 4 - T, 2.1), (3.2, 4 + T, H), wall)
    # something to look at
    add_box(m, (3.5, 0.4, 0), (4.5, 1.2, 0.75), (0.7, 0.1, 0.08))
    add_box(m, (7.0, 0.4, 0), (8.0, 1.2, 0.5), (0.1, 0.25, 0.7))
    add_box(m, (8.8, 2.8, 0), (9.1, 3.1, H), (0.1, 0.25, 0.7))
    add_box(m, (3.0, 6.5, 0), (4.0, 7.5, 0.5), (0.2, 0.6, 0.25))
    return sc


def add_point_scenes(sc, rs_settings: dict | None = None):
    """A scene per eye (what the extension makes): returns ``[Point]``. The camera of the scene is the eye."""
    from core.saved_views import SavedView
    from visita_virtual import model
    from visita_virtual.blender import jobs
    points = []
    for pid, eye in EYES.items():
        cam = jobs.eye_camera(eye)
        view = SavedView.capture(NAMES[pid], sc, cam)
        view.folder = model.FOLDER
        view.extras[model.EXTRAS_KEY] = {"punt": True, "nom": NAMES[pid]}
        if rs_settings is not None:
            view.extras["render_studio"] = dict(rs_settings)
        sc.saved_views.append(view)
        points.append(model.Point(id=pid, name=NAMES[pid], scene_name=NAMES[pid], eye=eye))
    return points


class FakeApp:
    """The slice of the extension handle the modules read."""

    def __init__(self, scene, doc_data=None):
        self.scene = scene
        self.viewport = None
        self.window = None
        self._data = doc_data or {}

    def document_data(self, default=None):
        return self._data or default


def add_map_scene(sc, name: str = "Mapa", cut_z: float = 1.6, flip: bool = True):
    """An isometric (parallel) scene that keeps a horizontal section at ``cut_z``: what the visit's map needs."""
    import math
    from core.camera import OrbitCamera
    from core.saved_views import SavedView
    from core.section import SectionPlane
    from visita_virtual import model
    sp = SectionPlane(V(0, 0, cut_z), V(0, 0, 1 if flip else -1), name="map cut", active=True)
    sc.section_planes.append(sp)
    cam = OrbitCamera()
    cam.perspective = False
    cam.target = V(5.0, 4.0, 0.0)
    cam.yaw, cam.pitch, cam.distance = math.radians(-60), math.radians(45), 9.0
    view = SavedView.capture(name, sc, cam)
    view.folder = model.FOLDER
    view.extras[model.EXTRAS_KEY] = {"mapa": True}
    sc.saved_views.append(view)
    sp.active = False                      # the model goes back as it was; the scene remembers the cut
    return view
