# SPDX-License-Identifier: GPL-3.0-or-later
"""The map of the visit: the scene of the map (an isometric view, with its section) rendered by Blender, and where each point falls on
the picture. See docs/PANOS.md.
"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path

from .blender import jobs

_log = logging.getLogger(__name__)

#: Width / height of the map picture.
ASPECT = 3.0 / 2.0


def map_camera(view, aspect: float = ASPECT):
    """The map scene's camera, in the shape of the picture (its ``aspect``)."""
    from core.camera import OrbitCamera
    cam = OrbitCamera()
    view.apply_camera(cam)
    cam.aspect = aspect
    return cam


def project_points(camera, points, z=None) -> dict:
    """``{point id: (x, y)}``: where each point's eye falls on the picture of ``camera``, as fractions of the picture (0..1, from the
    top left, y down). ``z``: use this height instead of the eye's (a marker on the floor, say). Points behind the camera or out of
    the picture come out of 0..1 or ``None`` (only when they are behind it)."""
    from PySide6.QtGui import QVector4D
    m = camera.projection_matrix() * camera.view_matrix()
    out = {}
    for p in points:
        x, y, ez = (float(c) for c in p.eye)
        v = m.map(QVector4D(x, y, ez if z is None else float(z), 1.0))
        if v.w() <= 1e-12:
            out[p.id] = None
            continue
        out[p.id] = (round((v.x() / v.w() + 1.0) / 2.0, 5), round((1.0 - v.y() / v.w()) / 2.0, 5))
    return out


def render_map(app, map_scene_name: str, points, out_path, width: int = 1600, aspect: float = ASPECT, z=None,
               cancelled=None, level=None, quality: int = 88) -> dict:
    """Render the map scene to ``out_path`` (JPEG, or PNG by the extension) and return ``{point id: (x, y)}``, the normalised
    coordinates (0..1, origin top left) of every point on that picture, from the camera of the scene (orthographic or not). The map
    can be made again without touching the panoramas. Runs on the GUI thread, which stays alive while Blender works.
    The look is the map scene's Render Studio settings (an ordinary picture: the section the scene keeps cuts the model)."""
    view = jobs.find_view(app.scene, map_scene_name)
    if view is None:
        raise ValueError(f"map scene {map_scene_name!r} not found")
    out_path = Path(out_path)
    width = int(width)
    height = max(2, round(width / aspect))
    cam = map_camera(view, aspect)
    coords = project_points(cam, points, z)
    found = jobs.find_blender(app)
    if found is None:
        raise jobs.RenderError("Blender was not found")
    work = jobs.work_dir("map")
    try:
        job, script, _how = jobs.write_job(app, view, cam, work, width, height, projection="normal", jpeg_quality=quality,
                                           level=level, final_name="map.jpg")
        jobs.run_blender(jobs.argv_for(found, script, job), cancelled=cancelled, timeout=1800)
        made = work / ("map.jpg" if out_path.suffix.lower() in (".jpg", ".jpeg") else "render.png")
        if not made.is_file():
            raise jobs.RenderError("Blender ended without the map picture")
        if made.suffix.lower() in (".jpg", ".jpeg"):
            jobs.lay_lines(made, work / jobs.LINES_NAME)           # the style's outlines (and the rim of the cut), over the picture
        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(made, out_path)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return coords
