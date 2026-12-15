"""Maps that show the points they are told to (of any floor), and the manifest and the page that carry them."""
import sys
from pathlib import Path

import pytest

from fakes import FakeApp, make_deps
from visita_virtual import flow, points as P

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_export import JPEG, PNG, codes, manifest  # noqa: E402
from visita_virtual.export import build_html, validate_manifest  # noqa: E402


@pytest.fixture()
def app(qapp):
    return FakeApp()


def add(app, floor="", x=2.0, z=0.0, name=None):
    return P.add_point(app.history, app.scene, app.viewport.camera, (x, 3.0, z), None, alt=1.6, name=name, floor=floor)


def two_floors(app):
    a, b = P.add_floor(app.history, app.scene, "Ground"), P.add_floor(app.history, app.scene, "Upper")
    for x in (1.0, 2.0):
        add(app, a, x=x)
    for x in (3.0, 4.0):
        add(app, b, x=x, z=3.0)
    return a, b


def ids(app):
    return [P.data_of(v)["id"] for v in P.point_views(app.scene)]


# ---- the data ---------------------------------------------------------------------------
def test_points_are_in_floor_order_and_each_floor_has_a_colour(app):
    a, b = P.add_floor(app.history, app.scene, "Ground"), P.add_floor(app.history, app.scene, "Upper")
    add(app, b, name="Up 1")
    add(app, a, name="Ground 1")
    add(app, "", name="Loose")
    add(app, b, name="Up 2")
    assert [v.name for v in P.point_views(app.scene)] == ["Ground 1", "Up 1", "Up 2", "Loose"]     # floors, then no floor
    ca, cb = (f.color for f in P.floors(app.scene))
    assert ca != cb and ca in P.FLOOR_COLORS
    P.set_floor_color(app.history, app.scene, a, "#123456")
    assert P.floors(app.scene)[0].color == "#123456" and P.floor_color(app.scene, a) == "#123456"
    assert P.floor_color(app.scene, "") == ""


def test_reordering_stays_inside_the_floor(app):
    two_floors(app)
    first = ids(app)
    v = P.point_views(app.scene)[1]
    assert not P.move_in_order(app.history, app.scene, v, 1)                  # the last of the floor does not cross
    assert P.move_in_order(app.history, app.scene, v, -1)
    assert ids(app) == [first[1], first[0], *first[2:]]
    n = len(app.history.undo_stack)
    assert P.move_in_order(app.history, app.scene, P.point_views(app.scene)[2], 1)
    assert len(app.history.undo_stack) == n + 1


def test_a_map_shows_its_floor_by_default_all_or_a_list(app):
    a, b = two_floors(app)
    m = P.make_map(app.history, app.scene, app.viewport.camera, floor=a)
    i = ids(app)
    assert P.map_point_ids(app.scene, m) == i[:2]
    assert P.set_map_points(app.history, app.scene, m, everyone=True) and P.map_point_ids(app.scene, m) == i
    assert P.set_map_points(app.history, app.scene, m, [i[3], i[0]]) and P.map_point_ids(app.scene, m) == [i[0], i[3]]
    assert P.toggle_map_point(app.history, app.scene, m, i[1], True) and P.map_point_ids(app.scene, m) == [i[0], i[1], i[3]]
    assert P.toggle_map_point(app.history, app.scene, m, i[0], False) and P.map_point_ids(app.scene, m) == [i[1], i[3]]
    assert P.set_map_points(app.history, app.scene, m, None) and P.map_point_ids(app.scene, m) == i[:2]
    P.remove_point(app.history, app.scene, P.point_views(app.scene)[0])
    assert P.map_point_ids(app.scene, m) == i[1:2]                            # a point that is gone is not shown
    x = P.maps(app.scene)[0]
    assert (x.floor, x.point_ids) == (a, i[1:2]) and P.to_visit(app.scene).maps[0].id == P.map_id(m)


def test_a_floor_can_have_several_maps_and_a_map_of_no_floor_shows_everything(app):
    a, b = two_floors(app)
    m1 = P.make_map(app.history, app.scene, app.viewport.camera, floor=a)
    m2 = P.make_map(app.history, app.scene, app.viewport.camera, floor=a, name="Translucent")
    assert P.is_map(m1) and P.is_map(m2) and P.map_id(m1) != P.map_id(m2)
    free = P.make_map(app.history, app.scene, app.viewport.camera, name="Section")
    assert P.map_point_ids(app.scene, free) == ids(app)
    assert [v.name for v in P.map_views(app.scene)] == [m1.name, "Translucent", "Section"]


def test_ensure_floor_maps_makes_only_the_missing_ones_in_one_step(app):
    a, b = two_floors(app)
    P.make_map(app.history, app.scene, app.viewport.camera, floor=a)
    assert [f.id for f in P.floors_without_map(app.scene)] == [b]
    n = len(app.history.undo_stack)
    made = P.ensure_floor_maps(app.history, app.scene, app.viewport.camera)
    assert len(made) == 1 and len(app.history.undo_stack) == n + 1 and P.map_view(app.scene, b) is not None
    assert P.ensure_floor_maps(app.history, app.scene, app.viewport.camera) == []
    app.history.undo()
    assert P.map_view(app.scene, b) is None and P.map_view(app.scene, a) is not None


def test_an_empty_floor_gets_no_map(app):
    P.add_floor(app.history, app.scene, "Empty")
    assert P.floors_without_map(app.scene) == [] and P.ensure_floor_maps(app.history, app.scene, app.viewport.camera) == []


# ---- the flow ---------------------------------------------------------------------------
def test_flow_asks_each_map_for_its_own_points_and_writes_pos_per_map(app, tmp_path):
    a, b = two_floors(app)
    m1 = P.make_map(app.history, app.scene, app.viewport.camera, floor=a)
    m2 = P.make_map(app.history, app.scene, app.viewport.camera, floor=b)
    P.set_map_points(app.history, app.scene, m2, everyone=True)                # the upper map shows all four
    deps, calls = make_deps()
    asked = []
    inner = deps._fakes["render_map"]
    deps._fakes["render_map"] = lambda app_, scene, pts, out, width=1600: (
        asked.append((scene, [p.id for p in pts])), inner(app_, scene, pts, out, width))[1]
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    i = ids(app)
    assert asked == [(m1.name, i[:2]), (m2.name, i)]
    m = next(c for c in calls.log if c[0] == "html")[1]
    assert [x["id"] for x in m["maps"]] == [P.map_id(m1), P.map_id(m2)] and [x["floor"] for x in m["maps"]] == [a, b]
    assert [sorted(p["pos"]) for p in m["points"]] == [["m1", "m2"], ["m1", "m2"], ["m2"], ["m2"]]
    assert m["floors"][0]["color"] and m["floors"][0]["color"] != m["floors"][1]["color"]


def test_the_manifest_of_a_visit_without_floors_keeps_the_first_shape():
    from visita_virtual.model import Point, Visit
    visit = Visit(points=[Point("a", "A", "A"), Point("b", "B", "B")])
    m = flow.build_manifest(visit, {}, {"main": {"a": (0.2, 0.3)}}, "ca", default_title="t")
    assert m["map"] == {"image": True, "north": 0} and m["points"][0]["map"] == [0.2, 0.3] and "maps" not in m
    two = flow.build_manifest(visit, {}, {"m1": {"a": (0.2, 0.3)}, "m2": {"a": (0.5, 0.5), "b": (0.1, 0.1)}}, "ca")
    assert "map" not in two and [x["id"] for x in two["maps"]] == ["m1", "m2"] and two["points"][1]["pos"] == {"m2": [0.1, 0.1]}


def test_a_point_outside_the_frame_of_a_map_is_left_off_that_map_not_an_error():
    from visita_virtual.export.manifest import validate_manifest
    from visita_virtual.model import Point, Visit
    visit = Visit(points=[Point("p1", "A", "A"), Point("p2", "B", "B")])
    m = flow.build_manifest(visit, {}, {"m1": {"p1": (0.2, 0.3), "p2": (-0.1527, 0.0321)}, "m2": {"p2": (0.4, 0.5)}}, "ca", default_title="t")
    assert m["points"][0]["pos"] == {"m1": [0.2, 0.3]} and m["points"][1]["pos"] == {"m2": [0.4, 0.5]}
    assert "map_pos_range" not in codes(validate_manifest(m))
    only = flow.build_manifest(visit, {}, {"m1": {"p2": (1.2, 0.5)}}, "ca", default_title="t")
    assert "pos" not in only["points"][1] and "map" not in only["points"][1]


def test_the_flow_warns_of_the_points_a_map_does_not_reach(app, tmp_path):
    a, b = two_floors(app)
    P.make_map(app.history, app.scene, app.viewport.camera, floor=a)
    deps, calls = make_deps()
    inner = deps._fakes["render_map"]
    deps._fakes["render_map"] = lambda app_, scene, pts, out, width=1600: {**inner(app_, scene, pts, out, width), pts[0].id: (-0.15, 0.03)}
    result = flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    first = P.to_visit(app.scene).points[0].name
    hits = [w for w in result.warnings if "outside its view" in w[0]]
    assert len(hits) == 1 and first in hits[0][1]["names"]
    m = next(c for c in calls.log if c[0] == "html")[1]
    assert "map_pos_range" not in codes(__import__("visita_virtual.export.manifest", fromlist=["x"]).validate_manifest(m))


# ---- the manifest and the page ------------------------------------------------------------
def _maps_manifest():
    m = manifest()
    m.pop("map")
    m["floors"] = [{"id": "f1", "name": "Ground", "color": "#3b82c4"}, {"id": "f2", "name": "Upper", "color": "#d9731f"}]
    m["maps"] = [{"id": "m1", "name": "Ground", "floor": "f1"}, {"id": "m2", "name": "All, see-through", "floor": "f2", "north": 90}]
    m["points"][0].pop("map", None)
    m["points"][1].pop("map", None)
    m["points"][0].update(floor="f1", pos={"m1": [0.2, 0.3], "m2": [0.5, 0.5]})
    m["points"][1].update(floor="f2", pos={"m2": [0.6, 0.4]})
    return m


@pytest.fixture
def assets3(tmp_path):
    out = {}
    for k, data in (("a", JPEG), ("b", JPEG), ("__map:m1", PNG), ("__map:m2", PNG)):
        f = tmp_path / (k.replace(":", "_") + ".img")
        f.write_bytes(data)
        out[k] = f
    return out


def test_maps_and_pos_validate(assets3):
    assert validate_manifest(_maps_manifest(), assets3) == []        # (no «__map:f1» needed: the maps carry the images)
    m = _maps_manifest()
    m["points"][0]["pos"]["zzz"] = [0.1, 0.1]
    assert "map_unknown" in codes(validate_manifest(m))
    m = _maps_manifest()
    m["points"][0]["pos"]["m1"] = [1.5, 0.1]
    assert "map_pos_range" in codes(validate_manifest(m))
    m = _maps_manifest()
    m["points"][0]["pos"] = [0.1, 0.1]
    assert "pos_invalid" in codes(validate_manifest(m))
    m = _maps_manifest()
    m["maps"].append({"id": "m1", "name": "Again"})
    assert "map_duplicate" in codes(validate_manifest(m))
    m = _maps_manifest()
    m["maps"][0]["floor"] = "nope"
    assert "map_floor_unknown" in codes(validate_manifest(m))
    m = _maps_manifest()
    m["maps"] = "x"
    assert "maps_invalid" in codes(validate_manifest(m))
    del assets3["__map:m2"]
    assert "map_image_missing" in codes(validate_manifest(_maps_manifest(), assets3))


def test_the_page_carries_every_map(tmp_path, assets3):
    out = build_html(_maps_manifest(), assets3, tmp_path / "v.html")
    text = out.read_text(encoding="utf-8")
    assert '"maps"' in text and '"pos"' in text and "__map:m1" in text and "__map:m2" in text and text.count("data:image") >= 4
    build_html(_maps_manifest(), assets3, tmp_path / "w.html", mode="folder")
    assert len(list((tmp_path / "panos").glob("*.js"))) == 4


def test_page_script_parses_with_node():
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("no node here")
    js = Path(__file__).resolve().parents[1] / "visita_virtual" / "export" / "templates" / "visor.js"
    assert subprocess.run([node, "--check", str(js)], capture_output=True).returncode == 0


def test_the_manifest_carries_the_yaw_and_the_page_uses_it(tmp_path):
    from visita_virtual.model import Point, Visit
    visit = Visit(points=[Point("a", "A", "A", yaw=90.0), Point("b", "B", "B")])
    m = flow.build_manifest(visit, {}, None, "ca", default_title="t")
    assert m["points"][0]["yaw"] == 90.0 and "yaw" not in m["points"][1]             # nothing to say: nothing written
    bad = flow.build_manifest(visit, {}, None, "ca", default_title="t")
    bad["points"][0]["yaw"] = "x"
    assert "not_number" in codes(validate_manifest(bad))
    js = (Path(__file__).resolve().parents[1] / "visita_virtual" / "export" / "templates" / "visor.js").read_text(encoding="utf-8")
    assert 'typeof p.yaw === "number"' in js
