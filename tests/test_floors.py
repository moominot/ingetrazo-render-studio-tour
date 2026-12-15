"""Floors (plantes): a floor is a sub-folder of scenes with its own map scene; the page gets a tab for each."""
import re
import sys
from pathlib import Path

import pytest

from fakes import FakeApp, make_deps
from visita_virtual import flow, points as P
from visita_virtual.model import FOLDER

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_export import JPEG, PNG, codes, manifest  # noqa: E402
from visita_virtual.export import build_html, validate_manifest  # noqa: E402


@pytest.fixture()
def app(qapp):
    return FakeApp()


def add(app, floor="", x=2.0, y=3.0, z=0.0, name=None):
    return P.add_point(app.history, app.scene, app.viewport.camera, (x, y, z), None, alt=1.6, name=name, floor=floor)


def test_a_floor_is_a_subfolder_and_undoes_in_one_step(app):
    n = len(app.history.undo_stack)
    fid = P.add_floor(app.history, app.scene, "Ground")
    assert fid == "f1" and len(app.history.undo_stack) == n + 1
    f = P.floors(app.scene)[0]
    assert (f.id, f.name) == ("f1", "Ground") and f.folder != FOLDER
    from core import scene_folders as SF
    assert SF.folder_parent(app.scene, f.folder) == FOLDER
    app.history.undo()
    assert P.floors(app.scene) == [] and f.folder not in SF.folders_of(app.scene)


def test_points_and_map_go_to_the_floor_folder(app):
    a, b = P.add_floor(app.history, app.scene, "Ground"), P.add_floor(app.history, app.scene, "Upper")
    p1, p2 = add(app, a, z=0.0), add(app, b, z=3.0)
    fa, fb = P.floors(app.scene)
    assert (p1.folder, p2.folder) == (fa.folder, fb.folder)
    assert P.floor_of(p1) == a and P.floor_of(p2) == b
    m1 = P.make_map(app.history, app.scene, app.viewport.camera, floor=a)
    m2 = P.make_map(app.history, app.scene, app.viewport.camera, floor=b)
    assert P.map_view(app.scene, a) is m1 and P.map_view(app.scene, b) is m2 and P.map_view(app.scene, "") is None
    assert m1.folder == fa.folder and m2.folder == fb.folder
    assert app.scene.section_planes[-1].point.z() == pytest.approx(4.6, abs=1e-6)   # the cut follows the floor's own eyes
    v = P.to_visit(app.scene)
    assert [(f.id, f.map_scene) for f in v.floors] == [(a, m1.name), (b, m2.name)]
    assert [p.floor for p in v.points] == [a, b]


def test_move_a_point_to_another_floor_and_remove_the_floor(app):
    a = P.add_floor(app.history, app.scene, "Ground")
    p = add(app)
    assert P.set_point_floor(app.history, app.scene, p, a) and P.floor_of(p) == a and p.folder == P.floors(app.scene)[0].folder
    assert P.rename_floor(app.history, app.scene, a, "Planta baixa")
    f = P.floors(app.scene)[0]
    assert f.name == "Planta baixa" and p.folder == f.folder == "Planta baixa"
    P.remove_floor(app.history, app.scene, a)
    assert P.floors(app.scene) == [] and P.floor_of(p) == "" and p.folder == FOLDER and P.is_point(p)


def test_flow_draws_one_map_per_floor(app, tmp_path):
    a, b = P.add_floor(app.history, app.scene, "Ground"), P.add_floor(app.history, app.scene, "Upper")
    add(app, a, name="Hall"), add(app, a, name="Lounge", x=5), add(app, b, z=3.0, name="Bed")
    P.make_map(app.history, app.scene, app.viewport.camera, floor=a)
    P.make_map(app.history, app.scene, app.viewport.camera, floor=b)
    deps, calls = make_deps()
    res = flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    maps = [c for c in calls.log if c[0] == "map"]
    assert len(maps) == 2
    html = next(c for c in calls.log if c[0] == "html")
    manifest_, assets = html[1], html[2]
    assert [f["id"] for f in manifest_["floors"]] == [a, b] and "map" not in manifest_
    assert [m["floor"] for m in manifest_["maps"]] == [a, b]
    assert [p.get("floor") for p in manifest_["points"]] == [a, a, b]
    assert "__map:m1" in assets and "__map:m2" in assets and "__map" not in assets
    assert all(len(p["pos"]) == 1 for p in manifest_["points"])             # each point is on the map of its floor
    assert [sorted(p["pos"]) for p in manifest_["points"]] == [["m1"], ["m1"], ["m2"]]


def test_a_floor_whose_map_fails_goes_without_a_tab(app, tmp_path):
    a = P.add_floor(app.history, app.scene, "Ground")
    add(app, a)
    P.make_map(app.history, app.scene, app.viewport.camera, floor=a)
    deps, calls = make_deps(fail_map=True)
    res = flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    m = next(c for c in calls.log if c[0] == "html")[1]
    assert m["maps"] == [] and "pos" not in m["points"][0] and "__map:m1" not in next(c for c in calls.log if c[0] == "html")[2]
    assert res.warnings and "Map" in res.warnings[0][1]["name"]


def test_a_visit_without_floors_is_as_before(app, tmp_path):
    add(app)
    P.make_map(app.history, app.scene, app.viewport.camera)
    deps, calls = make_deps()
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    m = next(c for c in calls.log if c[0] == "html")[1]
    assert m["map"] == {"image": True, "north": 0} and "floors" not in m


def _floors_manifest():
    m = manifest()
    m.pop("map")
    m["floors"] = [{"id": "f1", "name": "Ground"}, {"id": "f2", "name": "Upper", "north": 90}]
    m["points"][0]["floor"], m["points"][1]["floor"] = "f1", "f2"
    return m


@pytest.fixture
def assets2(tmp_path):
    out = {}
    for k, data in (("a", JPEG), ("b", JPEG), ("__map:f1", PNG), ("__map:f2", PNG)):
        f = tmp_path / (k.replace(":", "_") + ".img")
        f.write_bytes(data)
        out[k] = f
    return out


def test_floors_validate(assets2):
    assert validate_manifest(_floors_manifest(), assets2) == []
    m = _floors_manifest()
    m["points"][0]["floor"] = "nope"
    assert "floor_unknown" in codes(validate_manifest(m))
    m = _floors_manifest()
    m["floors"].append({"id": "f1", "name": "Again"})
    assert "floor_duplicate" in codes(validate_manifest(m))
    del assets2["__map:f2"]
    assert "map_image_missing" in codes(validate_manifest(_floors_manifest(), assets2))


def test_the_page_carries_every_floor_map_and_its_tabs(tmp_path, assets2):
    out = build_html(_floors_manifest(), assets2, tmp_path / "v.html")
    text = out.read_text(encoding="utf-8")
    assert '"floors"' in text and 'id="ftabs"' in text and text.count("data:image") >= 4
    assert "__map:f1" in text and "__map:f2" in text
    folder = build_html(_floors_manifest(), assets2, tmp_path / "w.html", mode="folder")
    assert len(list((tmp_path / "panos").glob("*.js"))) == 4
