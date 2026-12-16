"""The points as scenes: made, changed, removed, one undo step each; the visit's data; the .igz round trip."""
import json
import math

import pytest

from fakes import FakeApp
from visita_virtual import points as P
from visita_virtual.model import FOLDER


@pytest.fixture()
def app(qapp):
    return FakeApp()


def add(app, x=2.0, y=3.0, name=None, look=None):
    return P.add_point(app.history, app.scene, app.viewport.camera, (x, y, 0.0), look, alt=1.6, name=name)


def test_add_makes_a_scene_in_the_folder(app):
    view = add(app)
    assert view in app.scene.saved_views
    assert view.folder == FOLDER == "Visita virtual"
    d = P.data_of(view)
    assert d["punt"] is True and d["id"] == "p1" and d["nom"] == "Point 1"
    assert d["alt_ull"] == 1.6 and d["enllacos_manuals"] == [] and d["enllacos_exclosos"] == []
    assert view.perspective is True
    assert P.eye_of(view) == pytest.approx((2.0, 3.0, 1.6), abs=1e-6)
    assert P.is_point(view)


def test_eye_follows_look_direction(app):
    view = add(app, look=(2.0, 13.0, 1.6))                # looks toward +Y, level
    assert math.degrees(view.yaw) % 360 == pytest.approx(270.0, abs=1e-4)   # forward = -(cos yaw, sin yaw) = +Y
    assert view.pitch == pytest.approx(0.0, abs=1e-6)
    assert P.eye_of(view) == pytest.approx((2.0, 3.0, 1.6), abs=1e-6)


def test_default_heading_is_the_cameras_level_heading(app):
    app.viewport.camera.yaw = math.radians(-90)           # eye at -Y of the target: looks toward +Y
    app.viewport.camera.pitch = math.radians(30)
    view = add(app)
    assert view.pitch == pytest.approx(0.0, abs=1e-6)
    assert math.cos(view.yaw) == pytest.approx(0.0, abs=1e-6) and math.sin(view.yaw) < 0


def test_names_ids_and_order(app):
    a, b, c = add(app), add(app, 5, 5), add(app, 6, 6, name="Kitchen")
    assert [P.data_of(v)["id"] for v in P.point_views(app.scene)] == ["p1", "p2", "p3"]
    assert [v.name for v in app.scene.saved_views] == ["Point 1", "Point 2", "Kitchen"]
    P.remove_point(app.history, app.scene, b)
    d = add(app, 7, 7)
    assert P.data_of(d)["id"] == "p2"                       # a free id is reused
    assert [p.id for p in P.points(app.scene)] == ["p1", "p3", "p2"]


def test_one_undo_step_for_each_action(app):
    add(app)
    assert len(app.history.undo_stack) == 1
    assert "order" in P.visit_data(app.scene)
    app.history.undo()
    assert app.scene.saved_views == [] and P.visit_data(app.scene) == {}
    app.history.redo()
    assert len(P.point_views(app.scene)) == 1 and P.visit_data(app.scene)["order"] == ["p1"]


def test_set_point_renames_scene_and_keeps_unique(app):
    a, b = add(app), add(app, 5, 5)
    P.set_point(app.history, app.scene, a, name="Sala", text="Hello")
    assert a.name == "Sala" and P.data_of(a)["nom"] == "Sala" and P.data_of(a)["text"] == "Hello"
    P.set_point(app.history, app.scene, b, name="Sala")
    assert b.name == "Sala 2" and P.data_of(b)["nom"] == "Sala"
    app.history.undo()
    assert b.name == "Point 2"


def test_extras_are_replaced_not_mutated(app):
    a = add(app)
    before = a.extras
    P.set_point(app.history, app.scene, a, text="x")
    assert a.extras is not before and P.data_of(a)["text"] == "x"
    app.history.undo()
    assert P.data_of(a)["text"] == ""


def test_remove_and_undo(app):
    a, b = add(app), add(app, 5, 5)
    P.remove_point(app.history, app.scene, a)
    assert P.point_views(app.scene) == [b] and "p1" not in P.visit_data(app.scene)["order"]
    app.history.undo()
    assert [P.data_of(v)["id"] for v in P.point_views(app.scene)] == ["p1", "p2"]


def test_update_takes_the_live_view_eye_and_direction(app):
    a = add(app)
    cam = app.viewport.camera
    from PySide6.QtGui import QVector3D as V
    cam.target, cam.distance, cam.pitch, cam.yaw = V(1, 1, 1.5), 1.0, 0.0, -1.0
    expected = cam.eye().toTuple()
    fwd = cam.forward()
    n = len(app.history.undo_stack)
    assert P.update_point(app.history, app.scene, a, cam) and len(app.history.undo_stack) == n + 1
    assert P.eye_of(a) == pytest.approx(expected, abs=1e-5)
    got = V(*[t - e for t, e in zip(a.target, P.eye_of(a))]).normalized()
    assert (got - fwd.normalized()).length() < 1e-4                                  # the direction is kept too
    assert P.data_of(a)["id"] == "p1" and a.perspective and P.is_point(a) and a.folder == FOLDER


def test_the_point_knows_where_it_looks_in_the_pages_convention(app):
    from PySide6.QtGui import QVector3D as V
    cam = app.viewport.camera
    a = add(app)
    for look, yaw in (((0, 1, 0), 0), ((1, 0, 0), 90), ((0, -1, 0), 180), ((-1, 0, 0), 270)):
        cam2 = P.eye_camera(cam, (2.0, 3.0, 1.6), look)
        a.recapture(app.scene, cam2, None)
        assert P.yaw_of(a) == pytest.approx(yaw, abs=0.2) and P.to_point(a).yaw == P.yaw_of(a)
    P.update_point(app.history, app.scene, a, P.eye_camera(cam, (2, 3, 1.6), (0, 0, -1)))
    assert P.yaw_of(a) == 0.0                                                         # straight down: no direction to say


def test_order_moves(app):
    a, b, c = add(app), add(app, 5, 5), add(app, 6, 6)
    assert P.move_in_order(app.history, app.scene, c, -1)
    assert [P.data_of(v)["id"] for v in P.point_views(app.scene)] == ["p1", "p3", "p2"]
    assert not P.move_in_order(app.history, app.scene, a, -1)


def test_visit_data_one_step_and_no_change_no_step(app):
    P.set_visit(app.history, app.scene, title="Casa", theme="fosc")
    assert P.visit_data(app.scene) == {"title": "Casa", "theme": "fosc"}
    n = len(app.history.undo_stack)
    P.set_visit(app.history, app.scene, title="Casa")        # nothing changed
    assert len(app.history.undo_stack) == n
    app.history.undo()
    assert P.visit_data(app.scene) == {}


def test_map_scene_with_section(app):
    add(app)
    view = P.make_map(app.history, app.scene, app.viewport.camera)
    assert view is not None and P.is_map(view) and view.perspective is False and view.folder == FOLDER
    assert view.section and view.section["active"] is not None
    assert len(app.scene.section_planes) == 1
    pl = app.scene.section_planes[0]
    assert pl.point.z() == pytest.approx(1.6, abs=1e-6) and pl.normal.z() > 0.99
    assert P.map_view(app.scene) is view and P.visit_data(app.scene)["map_scene"] == view.name
    app.history.undo()                                       # one step takes the scene and the plane away
    assert P.map_view(app.scene) is None and app.scene.section_planes == []


def test_choose_map_moves_the_flag(app):
    m = P.make_map(app.history, app.scene, app.viewport.camera)
    from core.saved_views import SavedView
    other = SavedView("Plan", extras={})
    app.scene.saved_views.append(other)
    P.choose_map(app.history, app.scene, other)
    assert P.is_map(other) and P.is_map(m)                      # a floor can have several maps
    assert [v.name for v in P.map_views(app.scene)] == [m.name, "Plan"] and P.map_id(m) != P.map_id(other)
    P.unset_map(app.history, app.scene, m)
    assert not P.is_map(m) and P.map_view(app.scene) is other


def test_to_visit(app):
    add(app, name="Hall")
    P.set_point(app.history, app.scene, P.point_views(app.scene)[0], text="Entrance")
    P.set_visit(app.history, app.scene, title="T", subtitle="S", info="I", theme="fosc")
    v = P.to_visit(app.scene)
    assert (v.title, v.subtitle, v.info, v.theme) == ("T", "S", "I", "fosc")
    p = v.points[0]
    assert (p.id, p.name, p.scene_name, p.text) == ("p1", "Hall", "Hall", "Entrance")
    assert p.eye == pytest.approx((2.0, 3.0, 1.6), abs=1e-6)


def test_render_studio_settings_force_360(app):
    from core import scene_extras
    scene_extras.register("render_studio", lambda s, c: {"version": 1, "output": {"projection": "normal", "format": "png"}},
                          lambda d, s: None)
    try:
        a = add(app)
        out = a.extras["render_studio"]["output"]
        assert out["projection"] == "360" and out["format"] == "png"
        assert P.has_render_studio(a)
        P.update_point(app.history, app.scene, a, app.viewport.camera)      # re-captured: still 360
        assert a.extras["render_studio"]["output"]["projection"] == "360"
    finally:
        scene_extras.unregister("render_studio")
    b = add(app, 5, 5)                                                      # without Render Studio: made all the same
    assert not P.has_render_studio(b) and P.is_point(b)


def test_survives_save_and_reopen(app, tmp_path):
    a = add(app, name="Hall")
    P.set_point(app.history, app.scene, a, text="Entrance")
    P.set_visit(app.history, app.scene, title="Casa", theme="fosc", size=4096)
    P.make_map(app.history, app.scene, app.viewport.camera)
    entry = json.loads(json.dumps(a.to_dict()))            # what the .igz holds for the scene
    from core.saved_views import SavedView
    again = SavedView.from_dict(entry)
    assert P.is_point(again) and P.data_of(again)["nom"] == "Hall" and P.data_of(again)["text"] == "Entrance"
    assert again.folder == FOLDER
    data = json.loads(json.dumps(app.scene.plugin_data[P.KEY]))
    assert data["title"] == "Casa" and data["size"] == 4096 and data["order"] == ["p1"]


def test_igz_round_trip(app, tmp_path):
    from core.scene import Scene
    from formats import igz
    a = add(app, name="Hall")
    P.set_point(app.history, app.scene, a, text="Entrance")
    add(app, 6, 3)
    P.set_visit(app.history, app.scene, title="Casa", theme="fosc")
    P.make_map(app.history, app.scene, app.viewport.camera)
    path = tmp_path / "visita.igz"
    igz.save_scene(app.scene, path)
    again = Scene()
    igz.load_into(again, path)
    assert [p.name for p in P.points(again)] == ["Hall", "Point 2"]
    assert P.points(again)[0].text == "Entrance"
    assert P.points(again)[0].eye == pytest.approx((2.0, 3.0, 1.6), abs=1e-5)
    assert P.visit_data(again)["title"] == "Casa" and P.map_view(again) is not None
    assert {v.folder for v in again.saved_views} == {FOLDER}
    assert P.to_visit(again).map_scene == P.map_view(again).name


def test_folder_is_made_for_real_and_undone_with_the_point(app):
    from core import scene_folders as SF
    assert FOLDER not in SF.folders_of(app.scene)
    add(app)
    assert app.scene.scene_folders == [FOLDER] and SF.scenes_in(app.scene, FOLDER)
    add(app, 5, 5)
    assert app.scene.scene_folders == [FOLDER]            # not listed twice
    app.history.undo()
    app.history.undo()
    assert FOLDER not in SF.folders_of(app.scene) and len(app.history.undo_stack) == 0


def test_each_point_has_its_own_eye_height(app):
    a, b = add(app, x=1.0), add(app, x=4.0)
    n = len(app.history.undo_stack)
    look = P.yaw_of(a)
    assert P.set_point_height(app.history, app.scene, a, 1.2) and len(app.history.undo_stack) == n + 1
    assert P.eye_of(a)[2] == pytest.approx(1.2, abs=1e-6) and P.point_alt(a) == 1.2
    assert P.eye_of(a)[:2] == pytest.approx((1.0, 3.0), abs=1e-6) and P.yaw_of(a) == look      # same spot, same look
    assert P.eye_of(b)[2] == pytest.approx(1.6, abs=1e-6)                                     # the other one is as it was
    app.history.undo()
    assert P.eye_of(a)[2] == pytest.approx(1.6, abs=1e-6) and P.point_alt(a) == 1.6
    n = len(app.history.undo_stack)
    assert P.set_point_height(app.history, app.scene, a, 1.6) and len(app.history.undo_stack) == n     # no change, no step


def plain_scene(app, name="Entrance"):
    from core.saved_views import SavedView
    view = SavedView.capture(name, app.scene, app.viewport.camera, None)
    app.scene.saved_views.append(view)
    return view


def test_a_point_can_be_linked_to_another_scene_in_one_undo_step(app):
    a, b = add(app, name="Hall"), add(app, 5, 5, name="Study")
    other = plain_scene(app)
    P.edit_point(app.history, app.scene, a, text="Big hall", links_manual=[P.data_of(b)["id"]])
    steps = len(app.history.undo_stack)
    assert P.edit_point(app.history, app.scene, a, scene_view=other)
    assert len(app.history.undo_stack) == steps + 1
    assert not P.is_point(a) and P.is_point(other)                              # the old scene is a plain scene again
    d = P.data_of(other)
    assert d["id"] == "p1" and d["nom"] == "Hall" and d["text"] == "Big hall" and d["enllacos_manuals"] == ["p2"]
    assert other.folder == FOLDER and [P.data_of(v)["id"] for v in P.point_views(app.scene)] == ["p1", "p2"]
    assert P.eye_of(P.point_views(app.scene)[0]) == pytest.approx(P.eye_of(other))
    app.history.undo()
    assert P.is_point(a) and not P.is_point(other)


def test_a_point_cannot_be_linked_to_a_point_or_a_map(app):
    a, b = add(app), add(app, 5, 5)
    assert not P.edit_point(app.history, app.scene, a, scene_view=b)
    assert P.is_point(a) and P.is_point(b)
    assert b not in P.free_scenes(app.scene) and plain_scene(app) in P.free_scenes(app.scene)
