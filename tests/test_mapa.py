# SPDX-License-Identifier: GPL-3.0-or-later
"""The map: where the points fall on the picture (checked against markers in the rendered picture) and the render of the isometric scene with its section."""
from __future__ import annotations

import pytest

import house_model as H

H.qapp()
from PySide6.QtGui import QImage, QVector3D as V  # noqa: E402

from visita_virtual import mapa  # noqa: E402
from visita_virtual.blender import jobs  # noqa: E402
from visita_virtual.model import Point  # noqa: E402

needs_blender = pytest.mark.skipif(jobs.find_blender() is None, reason="Blender not found")


def test_project_points_geometry():
    from core.camera import OrbitCamera
    cam = OrbitCamera()
    cam.perspective = False
    cam.target = V(5.0, 4.0, 0.0)
    cam.yaw, cam.pitch, cam.distance = -1.0471975512, 0.7853981634, 9.0     # -60 deg, 45 deg
    cam.aspect = 1.5
    pts = [Point("c", "c", "c", (5.0, 4.0, 0.0)), Point("hi", "hi", "hi", (5.0, 4.0, 3.0)), Point("far", "far", "far", (9.0, 4.0, 0.0))]
    xy = mapa.project_points(cam, pts)
    assert xy["c"] == pytest.approx((0.5, 0.5), abs=1e-4)                    # the orbit target is the centre of the picture
    assert xy["hi"][0] == pytest.approx(0.5, abs=1e-4) and xy["hi"][1] < 0.5  # higher = up the picture (y grows downward)
    assert xy["far"] != xy["c"]
    flat = mapa.project_points(cam, pts, z=0.0)
    assert flat["hi"] == pytest.approx(flat["c"], abs=1e-4)                  # ``z`` replaces the height of every eye
    # the picture is 1.5 wide for 1 high: 4 m along a horizontal axis moves x by 4 m / (2 * half_w)
    half_h = 9.0 * 0.41421356237                                             # tan(22.5 deg), the default 45 deg field of view
    assert abs(xy["far"][0] - 0.5) <= 4.0 / (2 * half_h * 1.5) + 1e-4


def test_normalised_between_zero_and_one_for_the_house_points():
    sc = H.build_house()
    pts = H.add_point_scenes(sc)
    view = H.add_map_scene(sc)
    xy = mapa.project_points(mapa.map_camera(view), pts)
    for pid, (x, y) in xy.items():
        assert 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0, (pid, x, y)


@needs_blender
def test_render_map_and_points_land_on_their_markers(tmp_path):
    """Each point has a flat magenta marker on the floor under its eye; the point projected at the marker's height must fall on it."""
    sc = H.build_house()
    for eye in H.EYES.values():
        H.add_box(sc.mesh, (eye[0] - 0.25, eye[1] - 0.25, 0.0), (eye[0] + 0.25, eye[1] + 0.25, 0.03), (1.0, 0.0, 1.0))
    pts = H.add_point_scenes(sc, {"look": "clear", "quality": 0})
    view = H.add_map_scene(sc)
    view.extras["render_studio"] = {"look": "clear", "quality": 0, "section": {"cap": False}}
    app = H.FakeApp(sc)
    out = tmp_path / "mapa.jpg"
    xy = mapa.render_map(app, "Mapa", pts, out, width=1200, z=0.03)
    im = QImage(str(out))
    assert (im.width(), im.height()) == (1200, 800) and out.read_bytes()[:3] == b"\xff\xd8\xff"
    for pid, (x, y) in xy.items():
        px, py = x * im.width(), y * im.height()
        hit = []
        for yy in range(max(0, int(py) - 40), min(im.height(), int(py) + 40)):
            for xx in range(max(0, int(px) - 40), min(im.width(), int(px) + 40)):
                c = im.pixelColor(xx, yy)
                if c.red() > 150 and c.blue() > 150 and c.green() < 0.8 * min(c.red(), c.blue()):
                    hit.append((xx, yy))
        assert len(hit) > 30, f"no magenta marker near the point {pid} at {px:.0f},{py:.0f}"
        cx, cy = sum(h[0] for h in hit) / len(hit), sum(h[1] for h in hit) / len(hit)
        assert abs(cx - px) < 6 and abs(cy - py) < 6, (pid, (cx, cy), (px, py))


def test_unknown_map_scene(tmp_path):
    sc = H.build_house()
    with pytest.raises(ValueError):
        mapa.render_map(H.FakeApp(sc), "nope", [], tmp_path / "m.jpg")
