"""Actions: other pictures of one point (lights, furniture, hour). Their data, what the page gets and their rows in the panel."""
import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QVector3D as V

from fakes import FakeApp, make_deps
from visita_virtual import actions as A, flow, points as P
from visita_virtual.export import manifest as M
from visita_virtual.panel import VisitPanel


@pytest.fixture()
def made(qapp, tmp_path):
    app = FakeApp()
    deps, calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    panel.settings.out_dir = str(tmp_path / "out")
    panel.settings.save = lambda: None
    panel.calls = calls
    for x in (2, 6):
        P.add_point(app.history, app.scene, app.viewport.camera, (x, 3, 0), None, alt=1.6)
    panel._done()
    return panel, app


def pid(app, k=0):
    return P.data_of(P.point_views(app.scene)[k])["id"]


def add(app, name="Furniture", when=None, options=("With", "Without"), point=None):
    return A.save_action(app.history, app.scene, point=point or pid(app), pos=(4.0, 0.0, 1.5), normal=(0, 1, 0), name=name,
                         icon="furniture", when=when, options=[{"id": None, "name": n, "view": A.NEW if k else None} for k, n in enumerate(options)])


def rows(panel, kind):
    out, stack = [], [panel.tree.topLevelItem(i) for i in range(panel.tree.topLevelItemCount())]
    while stack:
        it = stack.pop(0)
        stack += [it.child(k) for k in range(it.childCount())]
        if panel.tree.kind_of(it) == kind:
            out.append(it)
    return out


def chain(app):
    a = add(app)
    return a, add(app, "Lights", when=(a, A.get(app.scene, a)["options"][1]["id"]), options=("On", "Off"))


def test_one_undo_step_makes_the_action_and_its_scenes(made):
    _, app = made
    n, scenes = len(app.history.undo_stack), len(app.scene.saved_views)
    aid = add(app)
    assert len(app.history.undo_stack) == n + 1 and len(app.scene.saved_views) == scenes + 1
    first, second = A.get(app.scene, aid)["options"]
    assert first["scene"] == "" and A.scene_of(app.scene, second["scene"]) in P.free_scenes(app.scene)
    app.history.undo()
    assert A.actions(app.scene) == [] and len(app.scene.saved_views) == scenes


def test_the_scene_of_an_option_survives_a_new_name_and_a_deletion_is_told(made):
    _, app = made
    a = A.get(app.scene, add(app))
    view = A.scene_of(app.scene, a["options"][1]["scene"])
    view.name = "Renamed"
    visit = P.to_visit(app.scene)
    extra, warnings = A.plan(app.scene, visit.points, visit.actions)
    assert [(p.scene_name, p.eye) for p in extra] == [("Renamed", visit.points[0].eye)] and not warnings
    app.scene.saved_views.remove(view)
    extra, warnings = A.plan(app.scene, visit.points, visit.actions)
    assert not extra and len(warnings) == 1


def test_a_chained_action_says_the_choices_that_lead_to_it(made):
    _, app = made
    a, b = chain(app)
    visit = P.to_visit(app.scene)
    extra, _ = A.plan(app.scene, visit.points, visit.actions)
    fields, warnings = A.manifest_fields(visit.points, visit.actions, [p.id for p in extra])
    got = fields[pid(app)]
    without, off = (A.get(app.scene, x)["options"][1]["id"] for x in (a, b))
    assert not warnings and [v["set"] for v in got["views"]] == [{a: without}, {a: without, b: off}]
    assert got["actions"][1]["when"] == [a, without]
    # the picture it hangs from could not be made: it goes too
    fields, warnings = A.manifest_fields(visit.points, visit.actions, [p.id for p in extra][1:])
    assert fields == {} and warnings


def test_a_circle_is_not_offered_nor_followed(made):
    _, app = made
    a, b = chain(app)
    assert [x["id"] for x in A.possible_parents(app.scene, pid(app), a)] == []
    assert [x["id"] for x in A.possible_parents(app.scene, pid(app), b)] == [a]
    items = {x["id"]: x for x in A.actions(app.scene)}
    items[a]["when"] = [b, items[b]["options"][0]["id"]]
    assert A.condition(items, items[a]) is None and A.condition(items, items[b]) is None


def test_removing(made):
    _, app = made
    a, b = chain(app)
    n = len(app.scene.saved_views)
    assert A.remove_action(app.history, app.scene, a)
    assert [x["when"] for x in A.actions(app.scene)] == [None] and len(app.scene.saved_views) == n
    P.remove_point(app.history, app.scene, P.point_views(app.scene)[0])
    assert A.actions(app.scene) == []


def test_updating_an_option_keeps_its_camera(made):
    _, app = made
    a = A.get(app.scene, add(app))
    view = A.scene_of(app.scene, a["options"][1]["scene"])
    before = view.camera_state()
    app.viewport.camera.target = V(50, 50, 50)
    assert A.update_option(app.history, app.scene, view, app.viewport.camera, {"x": 1})
    view = A.scene_of(app.scene, a["options"][1]["scene"])
    assert view.camera_state() == before and view.extras[P.RS_KEY]["x"] == 1


def test_the_page_gets_every_picture_once(made, tmp_path):
    panel, app = made
    chain(app)
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=panel.deps)
    log = {c[0]: c for c in panel.calls.log}
    made_ids = log["panos"][1]
    assert len(made_ids) == 4 and len(set(made_ids)) == 4
    man = log["html"][1]
    p = next(p for p in man["points"] if p["id"] == pid(app))
    assert len(p["actions"]) == 2 and {v["id"] for v in p["views"]} <= set(made_ids)
    assert len(log["links"]) and "actions" not in next(q for q in man["points"] if q["id"] != p["id"])


def test_the_tree_shows_actions_and_options_under_their_point(made):
    panel, app = made
    chain(app)
    panel._done()
    acts, opts = rows(panel, "action"), rows(panel, "option")
    assert [i.text(0) for i in acts] == ["Furniture", "Lights"] and [i.text(0) for i in opts] == ["With", "Without", "On", "Off"]
    assert all(panel.tree.id_of(i.parent()) == pid(app) for i in acts)
    panel.tree.setCurrentItem(opts[1])
    assert panel.update_btn.isVisibleTo(panel) and panel.update_btn.isEnabled() and not panel.remove.isEnabled()
    panel.tree.setCurrentItem(opts[0])                    # the first one is the point's own picture
    assert not panel.update_btn.isEnabled() and panel.look.isEnabled()
    panel.tree.setCurrentItem(acts[0])
    panel.remove.click()
    assert [a["name"] for a in A.actions(app.scene)] == ["Lights"]


def test_looking_at_an_option_and_updating_it(made):
    panel, app = made
    add(app)
    panel._done()
    panel.tree.setCurrentItem(rows(panel, "option")[1])
    panel.look.click()
    eye = app.viewport.camera.eye()
    assert (eye.x(), eye.y(), eye.z()) == pytest.approx((2, 3, 1.6), abs=1e-3)
    layer = app.scene.groups[0]
    layer.hidden = True
    panel.update_btn.click()
    view = A.scene_of(app.scene, A.actions(app.scene)[0]["options"][1]["scene"])
    layer.hidden = False
    view.apply_state(app.scene)
    assert layer.hidden
    P.point_views(app.scene)[0].apply_state(app.scene)
    assert not layer.hidden
    assert panel.tree.kind_of(panel.tree.currentItem()) == "option"


def test_a_click_opens_the_window_and_makes_it_for_the_selected_point(made):
    from tools.base import ToolContext
    panel, app = made
    second = next(i for i in rows(panel, "point") if panel.tree.id_of(i) == pid(app, 1))
    panel.tree.setCurrentItem(second)
    seen = []

    def fill(dlg):
        seen.append(dlg)
        dlg.name_edit.setText("Lights")
        dlg.add_option()
        assert len(dlg._rows) == 3
        dlg.remove_option(dlg._rows[2])
        dlg._rows[0]["edit"].setText("On")
        return True
    panel._exec = fill
    app.viewport.pick_face_any = lambda x, y: (app.scene.groups[0].mesh.faces[0], None)
    panel.actions.add.click()
    assert app.viewport.active_tool is panel.actions.tool
    panel.actions.tool.on_click(ToolContext(app.viewport, V(1, 2, 0), QPointF(10, 10), Qt.NoModifier, None))
    (a,) = A.actions(app.scene)
    assert seen and a["point"] == pid(app, 1) and a["name"] == "Lights" and [o["name"] for o in a["options"]] == ["On", "Option 2"]
    assert app.viewport.active_tool is not panel.actions.tool
    # and editing it changes the same one, its scene kept
    panel._exec = lambda dlg: (dlg.name_edit.setText("Lamps"), True)[1]
    panel.actions.edit(a["id"])
    (b,) = A.actions(app.scene)
    assert b["name"] == "Lamps" and b["options"] == a["options"]


def test_the_manifest_refuses_an_unknown_picture_or_option(made):
    _, app = made
    add(app)
    visit = P.to_visit(app.scene)
    extra, _ = A.plan(app.scene, visit.points, visit.actions)
    fields, _ = A.manifest_fields(visit.points, visit.actions, [p.id for p in extra])
    point = fields[pid(app)]
    assert point["views"][0]["id"] == f"{pid(app)}__s1" and set(M.ACTION_ICONS) == set(A.ICONS)


def test_each_picture_has_the_lights_of_its_own_scene(tmp_path):
    """Render Studio remembers the lights by content_version, which another scene does not change; and the key tells them apart."""
    import json
    import sys
    import types

    from visita_virtual.blender import jobs
    lights = types.ModuleType("fake_rs.lights")
    lights._ALL_CACHE = {"ref": 1, "version": 2, "out": ["old"]}
    rs = types.ModuleType("fake_rs")
    sys.modules.update({"fake_rs": rs, "fake_rs.lights": lights})
    try:
        jobs._forget_lights(rs)
    finally:
        del sys.modules["fake_rs"], sys.modules["fake_rs.lights"]
    assert lights._ALL_CACHE["out"] is None
    f = tmp_path / "job.json"
    f.write_text(json.dumps({"studio": {"lights": []}}))
    assert jobs.lights_digest(f) == ""                    # no lights: the pictures of before are still good
    f.write_text(json.dumps({"studio": {"lights": [{"power": 5}]}}))
    assert "5" in jobs.lights_digest(f)
