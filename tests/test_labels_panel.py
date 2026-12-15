"""Labels in the tree: a click on the model makes a label (one undo step), the tree shows it under the points that see it,
its eye hides it from the page and from the 3D view, its edit window changes it."""
import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QVector3D as V

from fakes import FakeApp, label_rows, make_deps
from visita_virtual import flow, labels as L, points as P
from visita_virtual.panel import VisitPanel
from visita_virtual.zone_tree import MAP_COL, MAP_STATE


@pytest.fixture()
def made(qapp, tmp_path):
    app = FakeApp()
    deps, calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    panel.settings.out_dir = str(tmp_path / "out")
    panel.settings.save = lambda: None
    panel.resize(260, 900)
    panel.calls = calls
    return panel, app


def click(panel, app, face, group=None, world=(1.0, 2.0, 0.0)):
    from tools.base import ToolContext
    app.viewport.pick_face_any = lambda x, y: (face, group)
    ctx = ToolContext(app.viewport, V(*world), QPointF(10, 10), Qt.NoModifier, None)
    panel.labels.start_tool()
    assert app.viewport.active_tool is panel.labels.tool and panel.labels.add.isChecked()
    panel.labels.tool.on_click(ctx)


def two_points_and_a_wall_label(panel, app):
    P.add_point(app.history, app.scene, app.viewport.camera, (2, 3, 0), None, alt=1.6)
    P.add_point(app.history, app.scene, app.viewport.camera, (6, 3, 0), None, alt=1.6)
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), "Wall", "info")
    panel._done()
    panel.labels.count()


def test_there_is_no_labels_card_any_more(made):
    panel, _ = made
    assert not hasattr(panel.labels, "card") and not hasattr(panel.labels, "list")
    assert panel.labels.add.isEnabled() and not panel.labels.add.isChecked()


def test_click_on_a_painted_face_makes_a_material_label_in_one_step(made):
    panel, app = made
    face = app.scene.groups[0].mesh.faces[0]
    face.attrs["color"] = (0.4, 0.3, 0.2, 1.0)
    face.attrs["mat"] = "Oak"
    n = len(app.history.undo_stack)
    click(panel, app, face)
    assert len(app.history.undo_stack) == n + 1
    (a,) = L.labels(app.scene)
    assert (a["text"], a["icon"], a["pos"]) == ("Oak", "material", [1.0, 2.0, 0.0])
    app.history.undo()
    panel.refresh()
    assert L.labels(app.scene) == []


def test_a_face_without_material_starts_empty_with_info(made):
    panel, app = made
    click(panel, app, app.scene.groups[0].mesh.faces[1])
    (a,) = L.labels(app.scene)
    assert (a["text"], a["icon"]) == ("", "info")
    assert "write" in panel.message.text()


def test_a_click_in_the_void_makes_nothing(made):
    panel, app = made
    click(panel, app, None)
    assert L.labels(app.scene) == [] and "nothing" in panel.message.text()


def test_a_label_hangs_under_each_point_that_sees_it_and_not_under_the_zone(made):
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    tree = panel.tree
    rows = label_rows(panel)
    assert [(k, t) for k, _i, t in rows] == [("label", "Wall"), ("label", "Wall")]
    assert [i.split("|")[0] for _k, i, _t in rows] == ["p1", "p2"]
    for _k, ident, _t in rows:
        item = tree.item_for("label", ident)
        assert tree.kind_of(item.parent()) == "point"
        assert not item.icon(0).isNull()
    for z in tree.zone_items():
        assert all(tree.kind_of(z.child(k)) == "point" for k in range(z.childCount()))


def test_a_label_no_point_sees_goes_to_the_unseen_group(made):
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    L.add_label(app.history, app.scene, (60.0, 60.0, 1.5), None, "Lost", "info")
    panel._done()
    panel.labels.count()
    (top,) = [t for t in panel.tree.top_items() if panel.tree.kind_of(t) == "unseen"]
    assert top.text(0) == "Not seen" and top.childCount() == 1 and top.child(0).text(0) == "Lost"
    assert panel.tree.zone_items()                                    # the zones are still there


def test_the_eye_hides_a_label_in_one_undo_step_and_it_leaves_the_page(made):
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    n = len(app.history.undo_stack)
    eye = panel.tree.item_for("label", "p1|e1")
    assert eye.data(MAP_COL, MAP_STATE) == "show"
    panel._map_clicked(eye, None)
    assert len(app.history.undo_stack) == n + 1
    assert L.is_visible(L.get(app.scene, "e1")) is False
    assert [t for _k, _i, t in label_rows(panel)] == ["Wall", "Wall"]              # still listed, so it can be shown again
    assert panel.tree.item_for("label", "p1|e1").data(MAP_COL, MAP_STATE) == "hide"
    app.history.undo()
    assert L.is_visible(L.get(app.scene, "e1"))


def test_a_hidden_label_is_not_in_the_exported_page(made, tmp_path):
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    deps, calls = make_deps()
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    shown = next(c for c in calls.log if c[0] == "html")[1]
    assert sum(len(p["tags"]) for p in shown["points"]) == 2
    L.set_visible(app.history, app.scene, "e1", False)
    deps, calls = make_deps()
    flow.generate(app, P.to_visit(app.scene), flow.Options(out_dir=tmp_path), deps=deps)
    hidden = next(c for c in calls.log if c[0] == "html")[1]
    assert sum(len(p["tags"]) for p in hidden["points"]) == 0


def test_set_visible_is_one_step_and_keeps_the_label_clean(made):
    panel, app = made
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), None, "Wall", "info")
    n = len(app.history.undo_stack)
    assert L.set_visible(app.history, app.scene, "e1", False) and len(app.history.undo_stack) == n + 1
    assert not L.set_visible(app.history, app.scene, "e1", False) and len(app.history.undo_stack) == n + 1
    assert L.visible_labels(L.labels(app.scene)) == []
    assert L.set_visible(app.history, app.scene, "e1", True)
    assert "visible" not in L.get(app.scene, "e1")
    assert not L.set_visible(app.history, app.scene, "nope", False)


def test_edit_opens_the_window_and_every_change_is_one_undo_step(made):
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    panel.tree.select_node("label", "p1|e1")
    assert panel.edit_btn.isEnabled() and panel.look.isEnabled() and panel.remove.isEnabled()
    win = panel.labels.popover
    assert not win.isVisible()
    n = len(app.history.undo_stack)
    panel.edit_selected()
    assert win.isVisible() and win.windowTitle() == "Edit label" and win.label_id == "e1"      # the same window that opens when a label is made
    win.form.text.setPlainText("Lime plaster")
    win.form.icon_box.setCurrentIndex(win.form.icon_box.findData("door"))
    win.form.icon_box.activated.emit(win.form.icon_box.currentIndex())
    win.finish()
    a = L.get(app.scene, "e1")
    assert (a["text"], a["icon"]) == ("Lime plaster", "door") and len(app.history.undo_stack) == n + 1       # text and icon together
    panel.edit_selected()
    win.finish()                                                         # nothing was changed: no step
    assert len(app.history.undo_stack) == n + 1


def test_double_click_edits_and_look_and_remove_work_on_a_label(made):
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    item = panel.tree.item_for("label", "p2|e1")
    panel._double_clicked(item, 0)
    assert panel.labels.popover.isVisible() and panel.labels.popover.label_id == "e1"
    panel.labels.popover.finish()
    panel.tree.select_node("label", "p2|e1")
    panel.look_selected()
    assert (app.viewport.camera.target.x(), app.viewport.camera.target.z()) == pytest.approx((4.0, 1.5))
    panel.remove_selected()
    assert L.labels(app.scene) == [] and label_rows(panel) == []


def test_markers_draw_only_the_visible_labels(made):
    panel, app = made
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), None, "Wall", "star")
    panel._done()
    from PySide6.QtGui import QImage, QPainter
    img = QImage(200, 200, QImage.Format_ARGB32)
    p = QPainter(img)
    panel.show()
    drawn = []
    app.world_to_pixels = lambda pts: (drawn.append(len(pts)) or [10.0] * len(pts), [10.0] * len(pts), [True] * len(pts))
    panel.labels._draw_markers(app.viewport, p)
    L.set_visible(app.history, app.scene, "e1", False)
    panel.labels._draw_markers(app.viewport, p)
    p.end()
    assert drawn == [1]


def test_the_toolbar_fits_the_narrow_tray(made):
    panel, _ = made
    panel.resize(240, 760)
    assert panel.zones_card.minimumSizeHint().width() <= 226


def test_a_new_label_seen_by_two_points_is_never_shown_as_unseen(made):
    panel, app = made
    P.add_point(app.history, app.scene, app.viewport.camera, (2, 3, 0), None, alt=1.6)
    P.add_point(app.history, app.scene, app.viewport.camera, (6, 3, 0), None, alt=1.6)
    panel.refresh()
    panel.labels.count()                                   # the count is up to date (and empty)
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), "Wall", "info")      # as the tool does
    panel._done()
    assert not [t for t in panel.tree.top_items() if panel.tree.kind_of(t) == "unseen"]    # right after the add
    panel.labels.count()
    assert [i.split("|")[0] for _k, i, _t in label_rows(panel)] == ["p1", "p2"]
    assert not [t for t in panel.tree.top_items() if panel.tree.kind_of(t) == "unseen"]


def test_editing_a_point_does_not_collect_the_triangles_again(made):
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    idx = panel.labels.index
    assert idx.ready and idx.tris is not None and idx.stats["builds"] == 1
    view = P.point_views(app.scene)[0]
    other = P.data_of(P.point_views(app.scene)[1])["id"]
    panel.apply_point(view, dict(name="Entrance"))
    panel.apply_point(view, dict(text="The way in"))
    P.set_links(app.history, app.scene, view, manual=[other], excluded=[]) if hasattr(P, "set_links") else None
    P.set_point(app.history, app.scene, view, text="Another text", links_manual=[other], links_excluded=[])
    panel._done()
    assert idx.tris is not None and idx.tris_version == app.scene.version
    panel.labels.count()
    assert idx.stats["builds"] == 1 and idx.ready
    app.history.undo()
    app.history.redo()
    panel.labels.count()
    assert idx.stats["builds"] == 1 and idx.tris_version == app.scene.version
    assert [i.split("|")[0] for _k, i, _t in label_rows(panel)] == ["p1", "p2"]


def test_a_change_of_the_model_still_collects_them_again(made):
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    idx = panel.labels.index
    app.scene.version += 1                      # the geometry changed outside the visit
    panel.refresh()
    panel.labels.count()
    assert idx.stats["builds"] == 2
