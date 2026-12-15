"""Labels: 3D anchors with text and icon; one undo step each; kept in the document; projected on every panorama that sees them."""
import json
import math

import pytest

import house_model as H
from fakes import FakeApp, make_deps

H.qapp()
from visita_virtual import flow, labels as L, links, points as P  # noqa: E402
from visita_virtual.export import validate_manifest  # noqa: E402


@pytest.fixture()
def app(qapp):
    return FakeApp()


@pytest.fixture(scope="module")
def house():
    sc = H.build_house()
    return sc, H.add_point_scenes(sc)


# ---- the data ----------------------------------------------------------------------------------

def test_add_is_one_undo_step_and_keeps_the_fields(app):
    n = len(app.history.undo_stack)
    lid = L.add_label(app.history, app.scene, (1.0, 2.0, 0.5), (0, 0, 1), "Oak", "material")
    assert lid == "e1" and len(app.history.undo_stack) == n + 1
    assert L.labels(app.scene) == [{"id": "e1", "pos": [1.0, 2.0, 0.5], "normal": [0.0, 0.0, 1.0], "text": "Oak", "icon": "material"}]
    assert L.add_label(app.history, app.scene, (3, 3, 3)) == "e2"
    assert L.get(app.scene, "e2")["icon"] == "info" and L.get(app.scene, "e2")["normal"] is None
    app.history.undo()
    assert [x["id"] for x in L.labels(app.scene)] == ["e1"]
    app.history.undo()
    assert L.labels(app.scene) == []
    app.history.redo()
    assert [x["id"] for x in L.labels(app.scene)] == ["e1"]


def test_edit_and_remove_each_one_step(app):
    lid = L.add_label(app.history, app.scene, (0, 0, 0), None, "a", "info")
    n = len(app.history.undo_stack)
    assert L.set_label(app.history, app.scene, lid, text="b", icon="door")
    assert len(app.history.undo_stack) == n + 1 and L.get(app.scene, lid)["text"] == "b"
    assert L.set_label(app.history, app.scene, lid, text="b")           # nothing changed: no step
    assert len(app.history.undo_stack) == n + 1
    assert not L.set_label(app.history, app.scene, "nope", text="x")
    assert L.set_label(app.history, app.scene, lid, icon="not-an-icon") and L.get(app.scene, lid)["icon"] == "door"
    app.history.undo()
    assert L.get(app.scene, lid)["text"] == "a" and L.get(app.scene, lid)["icon"] == "info"
    assert L.remove_label(app.history, app.scene, lid) and L.labels(app.scene) == []
    app.history.undo()
    assert len(L.labels(app.scene)) == 1


def test_bad_entries_are_ignored(app):
    P._put_data(app.scene, labels=[{"id": "x"}, {"id": "y", "pos": [1, "a", 3]}, "junk",
                                   {"id": "ok", "pos": [1, 2, 3], "icon": "weird", "text": None}])
    assert L.labels(app.scene) == [{"id": "ok", "pos": [1.0, 2.0, 3.0], "normal": None, "text": "", "icon": "info"}]


def test_igz_round_trip_and_the_visit_carries_them(app, tmp_path):
    from core.scene import Scene
    from formats import igz
    L.add_label(app.history, app.scene, (1.5, 2.5, 0.75), (0, 1, 0), "Marès", "material")
    path = tmp_path / "v.igz"
    igz.save_scene(app.scene, path)
    again = Scene()
    igz.load_into(again, path)
    assert L.labels(again) == L.labels(app.scene)
    assert P.to_visit(again).labels[0]["text"] == "Marès"


def test_defaults_from_a_face(app):
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D as V
    m = Mesh()
    f = m.add_face([V(0, 0, 0), V(1, 0, 0), V(1, 1, 0), V(0, 1, 0)])
    assert L.defaults_for(f) == ("", "info")
    f.attrs["color"] = (0.5, 0.5, 0.5, 1.0)
    f.attrs["mat"] = "Oak"
    assert L.defaults_for(f) == ("Oak", "material")
    assert L.world_normal(f) == pytest.approx([0, 0, 1])


def test_the_label_takes_the_side_that_was_clicked(app):
    """A face has two sides: a click on the back gives the normal that looks at the viewer, so the label is not «seen from none»."""
    from core.mesh import Mesh
    from PySide6.QtGui import QMatrix4x4, QVector3D as V
    m = Mesh()
    f = m.add_face([V(0, 0, 0), V(1, 0, 0), V(1, 1, 0), V(0, 1, 0)])           # its normal is +Z
    assert L.world_normal(f, None, (0, 0, -1)) == pytest.approx([0, 0, 1])      # clicked from above: the ray goes down
    assert L.world_normal(f, None, (0, 0, 1)) == pytest.approx([0, 0, -1])      # clicked from below (its back): the other way
    class G:
        xform = QMatrix4x4()
    G.xform.scale(-1.0, 1.0, 1.0)                                               # a mirrored component: the mapped normal would lie
    assert L.world_normal(f, G, (0, 0, -1)) == pytest.approx([0, 0, 1])
    assert L.world_normal(f, G, (0, 0, 1)) == pytest.approx([0, 0, -1])


def test_a_label_on_the_back_of_a_wall_is_seen_from_the_side_it_was_clicked(house):
    sc, points = house
    eye = points[0].eye
    pos = (eye[0] + 2.0, eye[1], eye[2])
    toward_eye = (-1.0, 0.0, 0.0)
    for normal in (L.world_normal(_wall_face(pos, (1.0, 0.0, 0.0)), None, (1.0, 0.0, 0.0)), None):
        assert normal is None or normal[0] < 0                                  # looks at the viewer who clicked from the west
    anchors = [{"id": "l1", "pos": pos, "normal": [-1.0, 0.0, 0.0], "text": "x", "icon": "info"}]
    _tags, seen = L.project(points[:1], anchors, None)
    assert seen["l1"] == [points[0].id]


def _wall_face(pos, facing):
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D as V
    x, y, z = pos
    m = Mesh()
    # a small square at ``pos`` whose own normal points along ``facing`` (so the click came from the other side)
    return m.add_face([V(x, y - .5, z - .5), V(x, y + .5, z - .5), V(x, y + .5, z + .5), V(x, y - .5, z + .5)])


# ---- projection ----------------------------------------------------------------------------------

def test_angles_from_each_point_that_sees_the_anchor(house):
    sc, points = house
    anchors = [{"id": "e1", "pos": [4.0, 0.4, 0.75], "normal": [0, 0, 1], "text": "Table", "icon": "material"},
               {"id": "e2", "pos": [7.5, 1.0, 0.5], "normal": [0, 0, 1], "text": "Chest", "icon": "star"}]
    tags, seen = L.project(points, anchors, links.Geometry(tris=links.scene_triangles(sc)))
    t = {x["text"]: x for x in tags["sala_a"]}
    eye = H.EYES["sala_a"]
    assert t["Table"]["yaw"] == pytest.approx(math.degrees(math.atan2(4.0 - eye[0], 0.4 - eye[1])), abs=0.01)
    assert t["Table"]["pitch"] == pytest.approx(math.degrees(math.atan2(0.75 - eye[2], math.hypot(1.5, 1.6))), abs=0.01)
    assert t["Table"]["icon"] == "material" and t["Chest"]["icon"] == "star"
    assert seen["e1"] == ["sala_a", "sala_c"] and seen["e2"] == ["sala_a", "sala_b"]


def test_a_wall_in_between_hides_it(house):
    sc, points = house
    chest = [{"id": "e", "pos": [7.5, 1.0, 0.5], "normal": [0, 0, 1], "text": "Chest", "icon": "info"}]
    tags, seen = L.project(points, chest, links.Geometry(tris=links.scene_triangles(sc)))
    assert tags["sala_c"] == [] and "sala_c" not in seen["e"]


def test_too_far_and_too_near_are_left_out(house):
    sc, points = house
    geo = links.Geometry(tris=links.scene_triangles(sc))
    a = [{"id": "e", "pos": [4.0, 0.4, 0.75], "normal": [0, 0, 1], "text": "T", "icon": "info"}]
    assert L.project(points, a, geo, max_dist=2.0)[1]["e"] == []
    near = [{"id": "n", "pos": [2.5, 2.0, 1.3], "normal": None, "text": "N", "icon": "info"}]     # 0.3 m from the eye of A
    assert "sala_a" not in L.project(points, near, geo)[1]["n"]


def test_a_label_seen_from_nowhere_is_a_warning(house):
    sc, points = house
    outside = [{"id": "o", "pos": [30.0, 30.0, 1.0], "normal": None, "text": "Far", "icon": "info"}]
    _tags, seen = L.project(points, outside, links.Geometry(tris=links.scene_triangles(sc)))
    assert L.warnings_for(outside, seen) == [("The label «{name}» is not seen from any point: it does not appear in the visit.", {"name": "Far"})]


def test_manual_tags_are_kept():
    out = L.merge_manual({"a": [{"yaw": 1, "pitch": 0, "text": "x"}]}, {"a": [{"yaw": 5, "pitch": 1, "text": "hand"}], "zz": [{"x": 1}]})
    assert [t["text"] for t in out["a"]] == ["x", "hand"] and "zz" not in out


# ---- the flow -------------------------------------------------------------------------------------

def test_generate_writes_tags_to_the_manifest_and_warns(app, tmp_path):
    P.add_point(app.history, app.scene, app.viewport.camera, (2, 3, 0), None, alt=1.6)
    P.add_point(app.history, app.scene, app.viewport.camera, (6, 3, 0), None, alt=1.6)
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), "Wall", "material")
    L.add_label(app.history, app.scene, (50.0, 50.0, 1.5), None, "Lost", "star")
    visit = P.to_visit(app.scene)
    visit.tags = {"p1": [{"yaw": 10.0, "pitch": 0.0, "text": "by hand"}]}
    deps, calls = make_deps()
    res = flow.generate(app, visit, flow.Options(out_dir=tmp_path), deps=deps)
    manifest = next(c for c in calls.log if c[0] == "html")[1]
    by = {p["id"]: p["tags"] for p in manifest["points"]}
    assert [t["text"] for t in by["p1"]] == ["Wall", "by hand"] and [t["text"] for t in by["p2"]] == ["Wall"]
    assert by["p1"][0]["icon"] == "material"
    assert any(w[1].get("name") == "Lost" for w in res.warnings)
    assert [i for i in validate_manifest(manifest) if i["code"].startswith("tag")] == []
    json.dumps(manifest)
