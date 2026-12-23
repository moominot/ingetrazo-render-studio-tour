# SPDX-License-Identifier: GPL-3.0-or-later
"""360° panoramas on the test house: real Blender (Cycles) through the core and Render Studio's job writer. Small pictures (512 × 256, draft
quality) so the whole file takes about a minute; the times at 2048 and 4096 are in docs/PANOS.md (measured by tests/isolated/run_in_ingetrazo.py)."""
from __future__ import annotations

import math
import os
import time

import pytest

import house_model as H

H.qapp()
from PySide6.QtGui import QImage  # noqa: E402

from visita_virtual import panos  # noqa: E402
from visita_virtual.blender import jobs  # noqa: E402

pytestmark = pytest.mark.skipif(jobs.find_blender() is None, reason="Blender not found")
needs_studio = pytest.mark.skipif(jobs.find_render_studio() is None, reason="Render Studio not found")

W = 512
RS = {"look": "clear", "quality": 0}


def make(rs=RS):
    sc = H.build_house()
    pts = H.add_point_scenes(sc, rs)
    return sc, pts, H.FakeApp(sc)


def red_yaw(path):
    """Mean yaw (degrees, 0 = +Y, clockwise) of the red pixels (the table) of an equirectangular picture."""
    im = QImage(str(path))
    xs = []
    for y in range(im.height()):
        for x in range(im.width()):
            c = im.pixelColor(x, y)
            if c.red() > 100 and c.red() > 2.2 * c.green() and c.red() > 2.2 * c.blue():
                xs.append(x)
    assert len(xs) > 20, "no red pixels: the table is missing from the picture"
    return (sum(xs) / len(xs) / im.width() - 0.5) * 360.0


@needs_studio
def test_three_panos_with_render_studio(tmp_path):
    sc, pts, app = make()
    calls = []
    res = panos.render_panos(app, pts, size=W, out_dir=tmp_path, quality=85, progress=lambda i, n, t: calls.append((i, n, t)))
    assert sorted(res) == ["sala_a", "sala_b", "sala_c"] and not res.errors and not res.cancelled
    for pid, path in res.items():
        assert path == tmp_path / f"{pid}.jpg" and path.read_bytes()[:3] == b"\xff\xd8\xff"          # a JPEG
        im = QImage(str(path))
        assert (im.width(), im.height()) == (W, W // 2)                                              # equirectangular 2:1
        assert res.timings[pid] > 0
    # orientation: centre of the picture = +Y; the red table of room A is at yaw atan2(1.5, -1.2) = 128.7 degrees from the eye of A
    assert red_yaw(res["sala_a"]) == pytest.approx(math.degrees(math.atan2(1.5, -1.2)), abs=6.0)
    # progress: per point, 1-based, ends with "done"
    assert calls[0][:2] == (0.0, 3) and calls[-1] == (3, 3, "done")          # the export of the first point, ..., done
    assert [c[0] for c in calls] == sorted(c[0] for c in calls)             # the share of the panoramas only grows
    assert any("Panorama 2 of 3" in c[2] for c in calls) and any("Exporting the model" in c[2] for c in calls)
    assert {c[0] for c in calls if c[2] != "done" and "Exporting" not in c[2]} <= {1.6, 2.3, 3.0}   # rendering: 30 % + 70 % · i / n


@needs_studio
def test_cache_redoes_only_what_changed(tmp_path):
    sc, pts, app = make()
    first = panos.render_panos(app, pts, size=W, out_dir=tmp_path)
    assert len(first.timings) == 3 and first.cached == []
    stamp = {p: (tmp_path / f"{p}.jpg").stat().st_mtime_ns for p in first}
    # nothing changed: nothing rendered (the quick path: the model is not even exported)
    t0 = time.monotonic()
    again = panos.render_panos(app, pts, size=W, out_dir=tmp_path)
    assert sorted(again.cached) == sorted(first) and again.timings == {}
    assert time.monotonic() - t0 < 2.0
    assert {p: (tmp_path / f"{p}.jpg").stat().st_mtime_ns for p in again} == stamp
    # another session (the quick memory is lost): the model is exported and found identical: still nothing rendered
    panos._QUICK.clear()
    third = panos.render_panos(app, pts, size=W, out_dir=tmp_path)
    assert sorted(third.cached) == sorted(first) and third.timings == {}
    # one point moves its eye: only that one
    pts[1].eye = (7.0, 2.0, 1.6)
    moved = panos.render_panos(app, pts, size=W, out_dir=tmp_path)
    assert list(moved.timings) == ["sala_b"] and sorted(moved.cached) == ["sala_a", "sala_c"]
    # one scene keeps another look: only that one
    sc.saved_views[2].extras["render_studio"] = {"look": "overcast", "quality": 0}
    look = panos.render_panos(app, pts, size=W, out_dir=tmp_path)
    assert list(look.timings) == ["sala_c"]
    # the model changes: every picture
    H.add_box(sc.mesh, (0.2, 0.2, 0), (0.6, 0.6, 0.5), (0.9, 0.9, 0.1))
    sc.version += 1                                    # (an edit through the commands bumps it; this test edits the mesh directly)
    model = panos.render_panos(app, pts, size=W, out_dir=tmp_path)
    assert sorted(model.timings) == ["sala_a", "sala_b", "sala_c"]
    # an edit that did not bump the version (another session, or a script) is still found by the model's own bytes
    H.add_box(sc.mesh, (0.2, 0.7, 0), (0.6, 1.1, 0.5), (0.9, 0.9, 0.1))
    stale = panos.render_panos(app, pts[:1], size=W, out_dir=tmp_path)
    assert stale.timings == {} and stale.cached == ["sala_a"]           # (quick token equal: trusted, documented; force= overrides)
    panos._QUICK.clear()
    model2 = panos.render_panos(app, pts[:1], size=W, out_dir=tmp_path)
    assert list(model2.timings) == ["sala_a"]
    # another size: every picture; and force
    big = panos.render_panos(app, pts[:1], size=W * 2, out_dir=tmp_path)
    assert list(big.timings) == ["sala_a"] and QImage(str(big["sala_a"])).width() == W * 2
    forced = panos.render_panos(app, pts[:1], size=W * 2, out_dir=tmp_path, force=True)
    assert list(forced.timings) == ["sala_a"]


@needs_studio
def test_cancel_stops_blender_and_keeps_what_was_done(tmp_path):
    sc, pts, app = make()
    state = {"n": 0}

    def progress(i, n, text):
        state["n"] = i

    res = panos.render_panos(app, pts, size=W, out_dir=tmp_path, progress=progress, cancelled=lambda: state["n"] >= 2)
    assert res.cancelled
    assert "sala_a" in res and "sala_c" not in res and not (tmp_path / "sala_c.jpg").exists()
    assert not list(tmp_path.glob("*.part"))


def test_missing_scene_and_no_blender_are_errors_not_crashes(tmp_path):
    sc, pts, app = make()
    from visita_virtual.model import Point
    ghost = Point(id="x", name="X", scene_name="no such scene", eye=(1, 1, 1.6))
    res = panos.render_panos(app, [ghost], size=W, out_dir=tmp_path)
    assert res.errors == {"x": "scene 'no such scene' not found"} and dict(res) == {}


def test_prepare_does_not_render(tmp_path):
    sc, pts, app = make()
    todo = panos.prepare_panos(app, pts, size=W, out_dir=tmp_path)
    assert [j.cached for j in todo] == [False] * 3 and all(j.job.is_file() and j.script.is_file() for j in todo)
    assert not list(tmp_path.glob("*.jpg"))
    import json
    data = json.loads(todo[0].job.read_text(encoding="utf-8"))
    assert data["width"] == W and data["height"] == W // 2
    assert data["camera"]["eye"] == pytest.approx(list(H.EYES["sala_a"]), abs=1e-4)
    assert data["camera"]["target"] == pytest.approx([2.5, 3.0, 1.6], abs=1e-4)               # looking at +Y
    if todo[0].how == "studio":
        assert data["studio"]["output"]["projection"] == "360"
    for j in todo:
        import shutil
        shutil.rmtree(j.work, ignore_errors=True)


def test_without_render_studio_the_core_makes_it(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "find_render_studio", lambda: None)
    sc, pts, app = make()
    res = panos.render_panos(app, pts[:1], size=W, out_dir=tmp_path, level=0)
    assert not res.errors, res.errors
    im = QImage(str(res["sala_a"]))
    assert (im.width(), im.height()) == (W, W // 2)
    # the window of the south wall (yaw 180: the two edges of the picture) shows the sky, bright; the plain daylight leaves the room itself dark
    left = im.pixelColor(1, int(0.53 * im.height()))
    assert left.lightness() > 120 and QImage(str(res["sala_a"])).pixelColor(im.width() - 2, int(0.53 * im.height())).lightness() > 120
    meta = (tmp_path / panos.CACHE_DIR / "sala_a.json").read_text(encoding="utf-8")
    assert '"how": "core"' in meta


def test_scene_without_own_settings_uses_the_documents_render_studio_settings():
    from types import SimpleNamespace
    from visita_virtual.blender import jobs
    doc = {"render_studio": {"settings": {"look": "interior", "sliders": {"clouds": 0.25}}}}
    scene = SimpleNamespace(plugin_data=doc)
    bare = SimpleNamespace(extras={})
    own = SimpleNamespace(extras={"render_studio": {"look": "clear"}})
    assert jobs._raw_settings(bare, scene)["look"] == "interior"
    assert jobs._raw_settings(own, scene)["look"] == "clear"
    assert jobs._raw_settings(bare, None) is None
    assert jobs.settings_digest(bare, scene) != jobs.settings_digest(bare, SimpleNamespace(plugin_data={}))


def test_the_render_studio_materials_of_the_document_reach_the_job():
    from types import SimpleNamespace
    from visita_virtual.blender import jobs
    glass = {"Glass": {"type": "glass", "double_sided": True}}
    scene = SimpleNamespace(plugin_data={"render_studio": {"materials": glass}, "visita_virtual": {"materials": {"other": {}}}})
    app = SimpleNamespace(scene=scene, document_data=lambda default=None: scene.plugin_data["visita_virtual"])     # (an extension's own data)
    kw = jobs._studio_kwargs(app, {}, 64, 32, {}, None)
    assert kw["materials"] == glass and kw["materials"] is not glass
    # a material changed in the editor: the picture is made again
    bare = SimpleNamespace(extras={})
    before = jobs.settings_digest(bare, scene)
    glass["Glass"]["double_sided"] = False
    assert jobs.settings_digest(bare, scene) != before
    assert jobs.document_materials(SimpleNamespace(plugin_data={})) == {}
