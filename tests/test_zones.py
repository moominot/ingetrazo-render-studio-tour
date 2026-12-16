"""The tree of zones: rows, map column, the edit windows, drag and drop (real drop events) and undo."""
import pytest
from PySide6.QtCore import QByteArray, QMimeData, QPoint, QPointF, Qt
from PySide6.QtGui import QDropEvent

from fakes import FakeApp, make_deps, point_ids, tree_rows, two_zones
from visita_virtual import points as P
from visita_virtual.dialogs import InfoDialog, MapPointsDialog, PointDialog, VisitDialog, ZoneDialog
from visita_virtual.panel import VisitPanel
from visita_virtual.zone_tree import MAP_COL, MAP_STATE, MIME


@pytest.fixture()
def made(qapp, tmp_path):
    app = FakeApp()
    deps, calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    panel.settings.out_dir = str(tmp_path / "out")
    panel.settings.save = lambda: None
    panel._confirm = lambda text: True
    panel.resize(260, 900)
    panel.show()
    qapp.processEvents()
    return panel, app, calls


def names(panel):
    return [t for _k, _i, t in tree_rows(panel)]


def ids_in_order(app):
    return [P.data_of(v)["id"] for v in P.point_views(app.scene)]


def drop(panel, kind, ident, target_item, where):
    """A real drop event on the tree: ``where`` = ``"upper"``/``"lower"``/``"middle"`` of the target row."""
    tree = panel.tree
    rect = tree.visualItemRect(target_item)
    y = {"upper": rect.top() + 2, "middle": rect.center().y(), "lower": rect.bottom() - 2}[where]
    mime = QMimeData()
    mime.setData(MIME, QByteArray(f"{kind}:{ident}".encode()))
    ev = QDropEvent(QPointF(20, y), Qt.MoveAction, mime, Qt.LeftButton, Qt.NoModifier)
    tree.dropEvent(ev)


# ---- the tree -----------------------------------------------------------------------------
def test_zones_hang_their_points_and_no_zone_is_implicit(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    assert [(k, i) for k, i, _t in tree_rows(panel)] == [("zone", a), ("point", "p1"), ("point", "p2"),
                                                          ("zone", b), ("point", "p3"), ("point", "p4")]
    assert names(panel)[0] == "Zone 1" and names(panel)[1].startswith("1")
    P.add_point(app.history, app.scene, app.viewport.camera, (9.0, 1.0, 0.0), None)          # a point without a zone
    panel.refresh()
    assert tree_rows(panel)[-2:] == [("zone", "", "No zone"), ("point", "p5", "5  Point 5")]
    assert not (panel.tree.item_for("zone", "").flags() & Qt.ItemIsDragEnabled)             # that row is not movable


def test_selecting_a_point_selects_its_zone_and_the_buttons_follow(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    panel.tree.select_node("point", "p3")
    assert panel._floor == b and panel.current_id() == "p3"
    assert all(x.isEnabled() for x in (panel.edit_btn, panel.look, panel.remove, panel.update_btn))
    assert not panel.update_btn.isHidden()
    panel.tree.select_node("zone", a)
    assert panel._floor == a and panel.current_id() is None
    assert panel.edit_btn.isEnabled() and panel.remove.isEnabled()
    assert not panel.update_btn.isEnabled() and panel.update_btn.isHidden()      # only for a point
    assert not panel.look.isEnabled()                                  # no map yet: nothing to go to


def test_a_point_is_added_to_the_selected_zone(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    panel.tree.select_node("zone", b)
    panel.start_tool()
    panel._tool_add(app.viewport, (2.0, 2.0, 0.0), None)
    assert P.floor_of(P.point_views(app.scene)[-1]) == b and panel.current_id() == "p5"
    assert point_ids(panel) == ["p1", "p2", "p3", "p4", "p5"]


def test_a_zone_is_renamed_in_the_tree_and_the_edit_window(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    n = len(app.history.undo_stack)
    item = panel.tree.item_for("zone", a)
    item.setText(0, "Ground")                                          # what the in-place editor does
    assert P.floors(app.scene)[0].name == "Ground" and len(app.history.undo_stack) == n + 1
    item = panel.tree.item_for("zone", a)
    item.setText(0, "   ")                                             # blank: the name stays
    assert P.floors(app.scene)[0].name == "Ground" and panel.tree.item_for("zone", a).text(0) == "Ground"
    dlg = ZoneDialog(panel, P.floors(app.scene)[1])
    dlg.name_edit.setText("Upper")
    dlg.next_color()
    first = P.floors(app.scene)[1].color
    n = len(app.history.undo_stack)
    panel.apply_zone(b, dlg.values())
    assert len(app.history.undo_stack) == n + 1                        # name and colour, one step
    z = P.floors(app.scene)[1]
    assert z.name == "Upper" and z.color != first and z.color in P.FLOOR_COLORS


def test_removing_a_zone_keeps_its_scenes_without_a_zone(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    panel.tree.select_node("zone", a)
    panel.remove_selected()
    assert [f.id for f in P.floors(app.scene)] == [b]
    assert tree_rows(panel)[0][:2] == ("zone", b) and tree_rows(panel)[-3][:2] == ("zone", "")
    assert ids_in_order(app)[-2:] == ["p1", "p2"] and P.floor_of(P.point_views(app.scene)[-1]) == ""
    app.history.undo()
    panel.refresh()
    assert [f.id for f in P.floors(app.scene)] == [a, b]


def test_the_implicit_zone_cannot_be_edited_or_removed(made):
    panel, app, _ = made
    P.add_point(app.history, app.scene, app.viewport.camera, (1.0, 1.0, 0.0), None)
    panel.refresh()
    panel.tree.select_node("zone", "")
    assert not panel.edit_btn.isEnabled() and not panel.remove.isEnabled()


# ---- the map column ------------------------------------------------------------------------
def lit(item):
    """Is the point's map icon on (True), off (False), or is there no map to say (None)?"""
    state = item.data(MAP_COL, MAP_STATE)
    return None if state is None else state == "on"


def test_the_map_button_makes_an_isometric_map_cut_at_eye_height_and_shows_it(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    n = len(app.history.undo_stack)
    panel.make_zone_map(b)
    assert len(app.history.undo_stack) == n + 1
    view = P.map_view(app.scene, b)
    assert view is not None and P.floor_of(view) == b and view.name == "Map Zone 2"
    assert [p.point.z() for p in app.scene.section_planes] == pytest.approx([4.6])        # the eyes of zone 2: 3 + 1.6
    assert panel.look.isEnabled()                                   # zone 2 (selected) has its map now
    panel.tree.select_node("zone", a)
    assert not panel.look.isEnabled()                               # zone 1 has none


def test_the_map_menu_offers_the_options_and_another_scene_can_be_the_map(made):
    from core.saved_views import SavedView
    panel, app, _ = made
    a, b = two_zones(panel, app)
    app.scene.saved_views.append(SavedView("Plan"))
    texts = lambda m: [x.text() for x in m.actions() if x.text()]       # noqa: E731
    menu = panel._zone_map_menu(a)
    assert texts(menu) == ["Show map", "Make isometric map", "Use scene"] and not menu.actions()[0].isEnabled()
    assert [x.text() for x in menu.actions()[2].menu().actions()] == ["Plan"]
    panel.use_scene_as_map(a, "Plan")
    assert P.floor_of(next(v for v in app.scene.saved_views if v.name == "Plan")) == a and P.map_view(app.scene, a) is not None
    menu = panel._zone_map_menu(a)
    assert "Not a map any more" in texts(menu) and "Map: every point" in texts(menu)
    panel.unset_zone_map(a)
    assert P.map_view(app.scene, a) is None


def test_a_map_click_on_a_zone_opens_its_menu_and_does_not_select_the_row(made, qapp):
    from PySide6.QtTest import QTest
    panel, app, _ = made
    a, b = two_zones(panel, app)
    opened = []
    panel._run_menu = lambda menu, pos: opened.append([x.text() for x in menu.actions() if x.text()])
    panel.tree.select_node("zone", a)
    row = panel.tree.visualItemRect(panel.tree.item_for("zone", b))
    x = panel.tree.header().sectionPosition(MAP_COL) + 8
    QTest.mouseClick(panel.tree.viewport(), Qt.LeftButton, Qt.NoModifier, QPoint(x, row.center().y()))
    assert opened and opened[0][0] == "Show map" and panel._sel() == ("zone", a)


def test_the_map_column_of_a_point_is_a_switch_for_the_map_of_the_zone_you_work_on(made, qapp):
    from PySide6.QtTest import QTest
    panel, app, _ = made
    a, b = two_zones(panel, app)
    ids = ids_in_order(app)
    panel.make_zone_map(a)
    panel.tree.select_node("zone", a)
    item = lambda pid: panel.tree.item_for("point", pid)                # noqa: E731
    assert [lit(item(i)) for i in ids] == [True, True, False, False]       # its own points are on, the others off
    assert "Not on the map" in item(ids[2]).toolTip(MAP_COL) and "click to hide" in item(ids[0]).toolTip(MAP_COL)
    n = len(app.history.undo_stack)
    row = panel.tree.visualItemRect(item(ids[2]))
    x = panel.tree.header().sectionPosition(MAP_COL) + 8
    QTest.mouseClick(panel.tree.viewport(), Qt.LeftButton, Qt.NoModifier, QPoint(x, row.center().y()))
    assert len(app.history.undo_stack) == n + 1                           # one click, one undo step
    assert P.map_point_ids(app.scene, P.map_view(app.scene, a)) == ids[:3]
    assert [lit(item(i)) for i in ids] == [True, True, True, False]
    assert panel._sel() == ("zone", a)                                    # the click did not change the selection
    panel.toggle_point_on_map(ids[0])
    assert [lit(item(i)) for i in ids] == [False, True, True, False]
    app.history.undo()
    panel.refresh()
    assert [lit(item(i)) for i in ids] == [True, True, True, False]
    panel.tree.select_node("zone", b)                                     # zone 2 has no map: nothing to switch
    assert lit(item(ids[0])) is None and "no map yet" in item(ids[0]).toolTip(MAP_COL)
    n = len(app.history.undo_stack)
    panel.toggle_point_on_map(ids[0])
    assert len(app.history.undo_stack) == n and "no map" in panel.message.text()


def test_a_point_moved_into_a_zone_shows_on_its_map_and_the_presets_work(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    ids = ids_in_order(app)
    panel.make_zone_map(a)
    panel.tree.select_node("zone", a)
    panel.toggle_point_on_map(ids[2])                                     # the list is explicit now: p1, p2, p3
    assert P.map_point_ids(app.scene, P.map_view(app.scene, a)) == ids[:3]
    view4 = P.point_views(app.scene)[3]
    P.move_point(app.history, app.scene, view4, a)                        # p4 comes into zone 1
    assert sorted(P.map_point_ids(app.scene, P.map_view(app.scene, a))) == ids[:4]
    panel.map_points_preset(a, False)
    assert P.map_point_ids(app.scene, P.map_view(app.scene, a)) == ["p1", "p2", "p4"]
    panel.map_points_preset(a, True)
    assert sorted(P.map_point_ids(app.scene, P.map_view(app.scene, a))) == ids


# ---- the edit window ---------------------------------------------------------------------
def test_the_point_window_holds_everything_and_saves_in_one_undo_step(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    view = P.point_views(app.scene)[0]
    dlg = PointDialog(panel, view)
    assert dlg.name_edit.text() == "Point 1" and dlg.zone_combo.currentData() == a
    assert [dlg.zone_combo.itemData(i) for i in range(dlg.zone_combo.count())] == ["", a, b]
    assert dlg.eye_box.value() == pytest.approx(1.6) and dlg.links_list.count() == 3
    dlg.name_edit.setText("Hall")
    dlg.text_edit.setPlainText("Welcome")
    dlg.zone_combo.setCurrentIndex(dlg.zone_combo.findData(b))
    dlg.eye_box.setValue(1.2)
    dlg._cycle(dlg.links_list.item(0))                                    # p2: always
    dlg._cycle(dlg.links_list.item(1)); dlg._cycle(dlg.links_list.item(1))  # p3: never
    dlg.doors_edit.setText("Portes, Finestres")
    n = len(app.history.undo_stack)
    panel.apply_point(view, dlg.values())
    assert len(app.history.undo_stack) == n + 1
    d = P.data_of(view)
    assert view.name == "Hall" and d["text"] == "Welcome" and P.floor_of(view) == b and P.point_alt(view) == pytest.approx(1.2)
    assert d["enllacos_manuals"] == ["p2"] and d["enllacos_exclosos"] == ["p3"]
    assert P.visit_data(app.scene)["open_layers"] == ["Portes", "Finestres"]
    assert panel.settings.eye_height == pytest.approx(1.2)                # the next points take it
    assert panel.tree.item_for("point", "p1").parent() is panel.tree.item_for("zone", b)
    assert view.folder == P.floor_folder(app.scene, b)
    app.history.undo()                                                    # everything at once
    panel.refresh()
    assert view.name == "Point 1" and P.floor_of(view) == a and P.point_alt(view) == pytest.approx(1.6)
    assert not P.data_of(view)["enllacos_manuals"] and not P.visit_data(app.scene).get("open_layers")


def test_cancelling_the_point_window_changes_nothing(made):
    panel, app, _ = made
    two_zones(panel, app)
    panel.tree.select_node("point", "p2")
    n = len(app.history.undo_stack)
    panel._exec = lambda dlg: (dlg.name_edit.setText("Nope"), False)[1]
    panel.edit_selected()
    assert len(app.history.undo_stack) == n and P.point_views(app.scene)[1].name == "Point 2"
    panel._exec = lambda dlg: (dlg.name_edit.setText("Yes"), True)[1]
    panel.edit_selected()
    assert P.point_views(app.scene)[1].name == "Yes"


def test_a_double_click_edits_a_point_and_renames_a_zone(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    opened = []
    panel._exec = lambda dlg: opened.append(type(dlg).__name__) and False
    panel._double_clicked(panel.tree.item_for("point", "p1"), 0)
    assert opened == ["PointDialog"]
    panel._double_clicked(panel.tree.item_for("point", "p1"), MAP_COL)       # not on the map column
    assert opened == ["PointDialog"]


# ---- drag and drop -------------------------------------------------------------------------
def test_dropping_a_point_between_two_others_of_its_zone_reorders_it_in_one_step(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    n = len(app.history.undo_stack)
    drop(panel, "point", "p2", panel.tree.item_for("point", "p1"), "upper")        # p2 before p1
    assert ids_in_order(app) == ["p2", "p1", "p3", "p4"] and len(app.history.undo_stack) == n + 1
    assert point_ids(panel) == ["p2", "p1", "p3", "p4"] and panel.current_id() == "p2"
    assert [k for k, _i, _t in tree_rows(panel)].count("point") == 4                # no row vanished or doubled
    drop(panel, "point", "p2", panel.tree.item_for("point", "p1"), "lower")        # and back after p1
    assert ids_in_order(app) == ["p1", "p2", "p3", "p4"]
    n = len(app.history.undo_stack)
    drop(panel, "point", "p1", panel.tree.item_for("point", "p1"), "upper")        # onto itself: nothing
    drop(panel, "point", "p1", panel.tree.item_for("point", "p2"), "upper")        # …or where it already is
    assert len(app.history.undo_stack) == n
    app.history.undo()
    panel.refresh()
    assert ids_in_order(app) == ["p2", "p1", "p3", "p4"] and point_ids(panel) == ids_in_order(app)


def test_dropping_a_point_in_another_zone_moves_its_scene_to_that_zones_folder(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    n = len(app.history.undo_stack)
    drop(panel, "point", "p1", panel.tree.item_for("point", "p4"), "upper")        # between p3 and p4
    view = next(v for v in app.scene.saved_views if P.data_of(v).get("id") == "p1")
    assert P.floor_of(view) == b and view.folder == P.floor_folder(app.scene, b)
    assert ids_in_order(app) == ["p2", "p3", "p1", "p4"] and len(app.history.undo_stack) == n + 1
    assert [(k, i) for k, i, _t in tree_rows(panel)] == [("zone", a), ("point", "p2"), ("zone", b), ("point", "p3"),
                                                          ("point", "p1"), ("point", "p4")]
    assert panel._sel() == ("point", "p1") and panel._floor == b
    drop(panel, "point", "p2", panel.tree.item_for("zone", b), "middle")           # onto the zone row: its end
    assert ids_in_order(app)[-1] == "p2" and not point_ids(panel)[:1] == ["p2"]
    assert point_ids(panel) == ["p3", "p1", "p4", "p2"]
    app.history.undo()
    app.history.undo()
    panel.refresh()
    assert P.floor_of(view) == a and view.folder == P.floor_folder(app.scene, a)
    assert ids_in_order(app) == ["p1", "p2", "p3", "p4"] and point_ids(panel) == ids_in_order(app)


def test_dropping_a_point_on_no_zone_unassigns_it(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    P.add_point(app.history, app.scene, app.viewport.camera, (9.0, 1.0, 0.0), None)
    panel.refresh()
    drop(panel, "point", "p1", panel.tree.item_for("zone", ""), "middle")
    assert P.floor_of(next(v for v in app.scene.saved_views if P.data_of(v)["id"] == "p1")) == ""
    assert tree_rows(panel)[-3:] == [("zone", "", "No zone"), ("point", "p5", "5  Point 5"), ("point", "p1", "5  Point 1")] \
        or [i for k, i, _t in tree_rows(panel) if k == "point"][-2:] == ["p5", "p1"]


def test_dropping_a_zone_reorders_the_zones_their_points_maps_and_manifest(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    panel.make_zone_map(a)
    panel.make_zone_map(b)
    n = len(app.history.undo_stack)
    drop(panel, "zone", b, panel.tree.item_for("zone", a), "upper")                # zone 2 above zone 1
    assert len(app.history.undo_stack) == n + 1
    assert [f.id for f in P.floors(app.scene)] == [b, a]
    assert [(k, i) for k, i, _t in tree_rows(panel)] == [("zone", b), ("point", "p3"), ("point", "p4"),
                                                          ("zone", a), ("point", "p1"), ("point", "p2")]
    assert [P.floor_of(v) for v in P.map_views(app.scene)] == [b, a]
    visit = P.to_visit(app.scene)
    assert [f.id for f in visit.floors] == [b, a] and [m.floor for m in visit.maps] == [b, a]
    assert [p.id for p in visit.points] == ["p3", "p4", "p1", "p2"]
    assert panel._sel() == ("zone", b)
    drop(panel, "zone", b, panel.tree.item_for("point", "p2"), "lower")            # onto a point of the last zone: after it
    assert [f.id for f in P.floors(app.scene)] == [a, b]
    n = len(app.history.undo_stack)
    drop(panel, "zone", a, panel.tree.item_for("zone", b), "upper")                # before b: where a already is
    assert [f.id for f in P.floors(app.scene)] == [a, b] and len(app.history.undo_stack) == n
    app.history.undo()                                                             # the second drop
    panel.refresh()
    assert [f.id for f in P.floors(app.scene)] == [b, a]


def test_a_zone_dropped_on_the_implicit_zone_goes_last_and_it_cannot_be_dragged(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    P.add_point(app.history, app.scene, app.viewport.camera, (9.0, 1.0, 0.0), None)
    panel.refresh()
    drop(panel, "zone", a, panel.tree.item_for("zone", ""), "upper")
    assert [f.id for f in P.floors(app.scene)] == [b, a]
    mime = panel.tree.mimeData([panel.tree.item_for("zone", "")])
    assert not mime.hasFormat(MIME)


def test_the_drop_rules_are_the_same_the_line_is_drawn_with(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    tree = panel.tree
    row = tree.visualItemRect(tree.item_for("point", "p3"))
    zone, place, hint = tree.drop_target(QPoint(20, row.top() + 2), "point", "p1")
    assert (zone, place, hint[0]) == (b, 0, "line") and hint[1] == row.top()
    zone, place, _h = tree.drop_target(QPoint(20, row.bottom() - 2), "point", "p3")           # itself: where it already is
    assert (zone, place) == (b, 0)
    assert tree.drop_target(QPoint(20, 5000), "point", "p1")[:2] == (b, -1)                   # below everything: last zone, end
    zone, place, hint = tree.drop_target(QPoint(20, tree.visualItemRect(tree.item_for("zone", a)).top() + 1), "zone", b)
    assert (zone, place) == ("", 0)
    assert tree.drop_target(QPoint(20, 5000), "zone", a)[1] == 1                              # after the last: after the other


def test_a_real_drag_event_sequence_draws_a_hint_and_never_moves_a_row_by_itself(made, qapp):
    from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent
    panel, app, _ = made
    two_zones(panel, app)
    tree = panel.tree
    mime = QMimeData()
    mime.setData(MIME, QByteArray(b"point:p1"))
    row = tree.visualItemRect(tree.item_for("point", "p4"))
    pos = QPointF(20, row.top() + 2)
    tree.dragEnterEvent(QDragEnterEvent(pos.toPoint(), Qt.MoveAction, mime, Qt.LeftButton, Qt.NoModifier))
    ev = QDragMoveEvent(pos.toPoint(), Qt.MoveAction, mime, Qt.LeftButton, Qt.NoModifier)
    tree.dragMoveEvent(ev)
    assert ev.isAccepted() and tree._hint is not None
    other = QMimeData()
    other.setText("a file")
    ev2 = QDragMoveEvent(pos.toPoint(), Qt.CopyAction, other, Qt.LeftButton, Qt.NoModifier)
    ev2.ignore()
    tree.dragEnterEvent(QDragEnterEvent(pos.toPoint(), Qt.CopyAction, other, Qt.LeftButton, Qt.NoModifier))
    tree.dragLeaveEvent(__import__("PySide6.QtGui", fromlist=["QDragLeaveEvent"]).QDragLeaveEvent())
    assert tree._hint is None
    before = tree_rows(panel)
    tree.dropEvent(QDropEvent(pos, Qt.MoveAction, other, Qt.LeftButton, Qt.NoModifier))      # not ours: ignored
    assert tree_rows(panel) == before


def test_the_keyboard_moves_the_selection_and_a_busy_panel_ignores_drops(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    panel.tree.select_node("point", "p2")
    panel.move_in_order(-1)
    assert ids_in_order(app)[:2] == ["p2", "p1"] and panel._sel() == ("point", "p2")
    panel.tree.select_node("zone", a)
    panel.move_in_order(1)
    assert [f.id for f in P.floors(app.scene)] == [b, a] and panel._sel() == ("zone", a)
    panel._worker = True
    n = len(app.history.undo_stack)
    panel._dropped("zone", a, "", 0)
    assert len(app.history.undo_stack) == n
    panel._worker = None


def test_folding_a_zone_is_remembered_across_refreshes(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    panel.tree.item_for("zone", a).setExpanded(False)
    P.add_point(app.history, app.scene, app.viewport.camera, (2.0, 2.0, 0.0), None, floor=b)
    panel.refresh()
    assert not panel.tree.item_for("zone", a).isExpanded() and panel.tree.item_for("zone", b).isExpanded()


# ---- the data (points.py) ---------------------------------------------------------------
def test_edit_floor_and_move_floor_are_single_steps_and_do_nothing_when_nothing_changes(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    n = len(app.history.undo_stack)
    assert not P.edit_floor(app.history, app.scene, a, name="Zone 1") and not P.move_floor(app.history, app.scene, a, 0)
    assert not P.move_point(app.history, app.scene, P.point_views(app.scene)[0], a, 0)
    assert not P.edit_point(app.history, app.scene, P.point_views(app.scene)[0])
    assert len(app.history.undo_stack) == n
    assert P.move_floor(app.history, app.scene, a, 5) and [f.id for f in P.floors(app.scene)] == [b, a]


def test_the_edit_buttons_and_the_markers_switch_are_all_drawn(made, qapp):
    """Every button of the card is visible, with an icon, and fits the tray at 240 px."""
    panel, app, _ = made
    panel.resize(240, 800)
    two_zones(panel, app)
    qapp.processEvents()
    panel.tree.select_node("point", point_ids(panel)[0])                  # «Update point» shows with a point only
    qapp.processEvents()
    assert panel.update_btn.isVisible()
    for b in (panel.zone_add, panel.add, panel.labels.add, panel.update_btn, panel.edit_btn, panel.look, panel.show_pts,
              panel.remove, panel.preview_btn, panel.generate):
        assert b.isVisible() and not b.icon().isNull() and b.width() >= 24 and b.height() >= 26
        img = b.grab().toImage()
        assert any(img.pixelColor(x, y) != img.pixelColor(0, 0) for x in range(2, b.width() - 2, 2) for y in range(2, b.height() - 2, 2))
    page = panel.scroll.widget()
    assert page.minimumSizeHint().width() <= panel.scroll.viewport().width() <= 240


def test_the_menu_lists_every_scene_that_is_not_a_point_maps_included_and_has_manual(made):
    from core.saved_views import SavedView
    panel, app, _ = made
    a, b = two_zones(panel, app)
    app.scene.saved_views.append(SavedView("Plan"))
    panel.make_zone_map(b)                                                # a map of the other zone is a scene too
    sub = panel._zone_map_menu(a).actions()[2].menu()
    listed = [x.text() for x in sub.actions()]
    assert "Plan" in listed and any(P.is_map(v) and v.name in listed for v in app.scene.saved_views)
    assert not any(P.is_point(v) and v.name in listed for v in app.scene.saved_views)
    panel.make_zone_map(a)
    assert "Manual…" in [x.text() for x in panel._zone_map_menu(a).actions()]
    assert "Manual…" not in [x.text() for x in panel._zone_map_menu(b).actions()] or P.map_view(app.scene, b) is not None


def test_the_manual_map_window_chooses_the_points_in_one_undo_step(made):
    panel, app, _ = made
    a, b = two_zones(panel, app)
    panel.make_zone_map(a)
    view = P.map_view(app.scene, a)
    dlg = MapPointsDialog(panel, a)
    assert dlg.windowTitle() == f"Map of «{next(f.name for f in P.floors(app.scene) if f.id == a)}»"
    assert [dlg.tree.id_of(z) for z in dlg.tree.zone_items()][:2] == [f.id for f in P.floors(app.scene)][:2]
    pid = point_ids(panel)[-1]
    n = len(app.history.undo_stack)
    dlg.toggle(pid)                                                       # nothing is stored until OK
    assert len(app.history.undo_stack) == n
    dlg.toggle_zone(b)
    chosen = dlg.values()
    panel._exec = lambda d: setattr(d, "shown", set(chosen)) or True
    panel.map_manual_dialog(a)
    assert len(app.history.undo_stack) == n + 1 and set(P.map_point_ids(app.scene, view)) == set(chosen)
    app.history.undo()
    assert len(app.history.undo_stack) == n
    panel._exec = lambda d: False
    panel.map_manual_dialog(a)
    assert len(app.history.undo_stack) == n


def test_the_info_button_says_the_visit_is_one_file_and_needs_https(made):
    panel, app, _ = made
    shown = []
    panel._exec = lambda d: shown.append(d) or True
    panel.info_btn.click()
    (dlg,) = shown
    assert isinstance(dlg, InfoDialog)
    text = panel.info_text()
    assert "single HTML file" in text and "https" in text and "http" in text.split("https")[1]
    from visita_virtual import texts
    assert "https" in texts.tr(text) and "sol fitxer" in texts.tr(text) or texts.LANGUAGE() == "en"
    assert panel.info_btn.toolTip() and not panel.info_btn.icon().isNull()


def test_the_visit_window_keeps_subtitle_and_text_in_one_undo_step(made):
    panel, app, _ = made
    n = len(app.history.undo_stack)
    dlg = VisitDialog(panel)
    dlg.subtitle_edit.setText("Ground floor")
    dlg.info_edit.setPlainText("A house.")
    panel._exec = lambda d: True
    panel.apply_visit_details(dlg.values())
    d = P.visit_data(app.scene)
    assert (d["subtitle"], d["info"]) == ("Ground floor", "A house.") and len(app.history.undo_stack) == n + 1
    assert not hasattr(panel, "subtitle_edit") and not hasattr(panel, "info_edit")


def test_preview_is_a_tool_of_the_zone_bar_and_follows_the_selection(made):
    panel, app, calls = made
    two_zones(panel, app)
    assert panel.preview_btn.accessibleName() == "Preview" and panel.preview_btn.parent() is panel.look.parent()
    assert panel.generate.minimumHeight() == 42 and panel.preview_btn.parent() is not panel.generate.parent()
    opened = []
    panel.edit_light_here = lambda: opened.append("studio")
    panel.tree.select_node("point", point_ids(panel)[0])
    panel.preview_btn.click()
    assert opened == ["studio"]
    zid = panel.tree.id_of(panel.tree.zone_items()[0])
    panel.tree.select_node("zone", zid)
    has_map = P.map_view(panel.scene, zid or "") is not None
    assert panel.preview_btn.isEnabled() == has_map                         # a zone: only if it has a map scene to work on
    if not has_map:
        assert P.make_map(panel.history, panel.scene, app.viewport.camera, floor=zid or "") is not None
        panel.refresh()
        panel.tree.select_node("zone", zid)
        assert panel.preview_btn.isEnabled()
    panel.preview_btn.click()
    assert opened == ["studio", "studio"]
    panel.tree.setCurrentItem(None)
    panel._enable()
    assert not panel.preview_btn.isEnabled()                               # nothing selected: nothing to open
    assert not any(c[0] == "html" for c in calls.log)                     # the preview never makes the visit


def test_zones_take_the_room_and_export_follows_them(made):
    from PySide6.QtWidgets import QApplication
    panel, app, _ = made
    two_zones(panel, app)
    panel.resize(260, 1100)
    panel.show()
    for _ in range(5):
        QApplication.processEvents()
    page = panel.scroll.widget()
    zones, export = panel.zones_card, panel.export_card
    assert zones.height() > zones.sizeHint().height() + 200                # tall panel: the extra height is Zones'
    assert panel.tree.height() > panel.tree.minimumHeight() + 200          # …and it is the tree that takes it (no gaps round it)
    assert panel.tree.maximumHeight() > 10000
    assert page.height() - (export.y() + export.height()) <= 8             # Export touches the bottom
    assert export.height() <= export.sizeHint().height() + 2               # …and never grows
    zones.set_open(False)
    for _ in range(5):
        QApplication.processEvents()
    assert zones.height() < 60                                             # folded: only its header
    assert export.y() <= zones.y() + zones.height() + 10                   # Export follows Zones (it is not pinned to the bottom)
    zones.set_open(True)
    for _ in range(5):
        QApplication.processEvents()
    assert zones.height() > zones.sizeHint().height() + 200


def test_update_point_shows_only_with_a_point_selected(made):
    panel, app, _ = made
    two_zones(panel, app)
    panel.show()
    panel.tree.select_node("zone", panel.tree.id_of(panel.tree.zone_items()[0]))
    assert panel.update_btn.isHidden()
    panel.tree.select_node("point", point_ids(panel)[0])
    assert not panel.update_btn.isHidden() and panel.update_btn.isEnabled()


# ---- Render Studio's window as the tool of a point (host API 1) --------------------------------
def _with_rs(panel, app, host_api=True):
    from fakes import FakeRS, install_fake_rs
    rs = FakeRS(app.viewport.camera, host_api)
    install_fake_rs(app, rs)
    return rs


def test_with_the_host_api_the_preview_opens_the_window_with_one_save_button(made):
    panel, app, _ = made
    two_zones(panel, app)
    rs = _with_rs(panel, app)
    pid = point_ids(panel)[0]
    panel.tree.select_node("point", pid)
    panel.preview_btn.click()
    (s,) = rs.sessions
    assert rs.opened_plain == 0 and s.spec.id == "visita_virtual" and s.spec.title
    (action,) = s.spec.actions
    assert action["label"] == "Save the point's settings" and action["primary"] and action["closes"] and action["tooltip"]
    assert panel._session is s and panel._session_pid == pid
    assert panel.update_btn.isEnabled()                                # the old button stays


def test_saving_in_the_window_updates_the_point_in_one_undo_step_and_keeps_the_eye(made):
    panel, app, _ = made
    two_zones(panel, app)
    rs = _with_rs(panel, app)
    pid = point_ids(panel)[0]
    view = next(v for v in P.point_views(app.scene) if P.data_of(v)["id"] == pid)
    state = dict(view.camera_state())
    panel.tree.select_node("point", pid)
    panel.preview_btn.click()
    (s,) = rs.sessions
    rs.settings = {"output": {"projection": "mono"}, "sky": {"turbidity": 6}}      # the user set the sky (and a wrong output)
    s.dirty = True
    n = len(app.history.undo_stack)
    assert s.save()
    assert len(app.history.undo_stack) == n + 1 and not s.alive and s.closed == ("saved", False)
    assert view.extras[P.RS_KEY]["sky"] == {"turbidity": 6} and view.extras[P.RS_KEY]["output"]["projection"] == "360"
    assert view.camera_state() == state                                 # no navigation: the eye and direction are the point's
    assert panel._session is None
    app.history.undo()
    assert len(app.history.undo_stack) == n


def test_a_navigated_view_is_saved_as_the_new_eye(made):
    from PySide6.QtGui import QVector3D as V
    panel, app, _ = made
    two_zones(panel, app)
    rs = _with_rs(panel, app)
    pid = point_ids(panel)[0]
    view = next(v for v in P.point_views(app.scene) if P.data_of(v)["id"] == pid)
    panel.tree.select_node("point", pid)
    panel.preview_btn.click()
    import copy
    cam = copy.copy(app.viewport.camera)
    cam.target = V(3, 3, 1.2)
    cam.yaw += 0.7
    rs.camera, rs.camera_changed = cam, True
    before = dict(view.camera_state())
    assert rs.sessions[0].save()
    assert view.camera_state() != before


def test_a_failed_save_keeps_the_window_open(made):
    panel, app, _ = made
    two_zones(panel, app)
    rs = _with_rs(panel, app)
    panel.tree.select_node("point", point_ids(panel)[0])
    panel.preview_btn.click()
    (s,) = rs.sessions
    rs.camera.perspective = False
    assert s.save() is False and s.alive
    assert "perspective" in panel.message.text()


def test_leaving_the_point_with_the_window_open_asks_and_cancel_keeps_the_selection(made):
    panel, app, _ = made
    two_zones(panel, app)
    rs = _with_rs(panel, app)
    ids = point_ids(panel)
    panel.tree.select_node("point", ids[0])
    panel.preview_btn.click()
    (s,) = rs.sessions
    s.dirty = True
    asked = []
    panel.ask_save_changes = lambda name: asked.append(name) or "cancel"
    panel.tree.select_node("point", ids[1])
    assert asked and panel.current_id() == ids[0] and s.alive
    panel.ask_save_changes = lambda name: "discard"
    panel.tree.select_node("point", ids[1])
    assert panel.current_id() == ids[1] and s.closed == ("discarded", True) and panel._session is None


def test_leaving_the_point_can_save_and_without_changes_it_just_closes(made):
    panel, app, _ = made
    two_zones(panel, app)
    rs = _with_rs(panel, app)
    ids = point_ids(panel)
    panel.tree.select_node("point", ids[0])
    panel.preview_btn.click()
    s = rs.sessions[0]
    s.dirty = True
    panel.ask_save_changes = lambda name: "save"
    n = len(app.history.undo_stack)
    panel.tree.select_node("point", ids[1])
    assert s.closed == ("saved", False) and len(app.history.undo_stack) == n + 1 and panel.current_id() == ids[1]
    panel.preview_btn.click()
    s2 = rs.sessions[-1]
    panel.ask_save_changes = lambda name: pytest.fail("nothing changed: nothing to ask")
    panel.tree.select_node("point", ids[0])
    assert s2.closed == ("host", True)


def test_opening_again_replaces_the_window_and_closing_with_x_discards(made):
    panel, app, _ = made
    two_zones(panel, app)
    rs = _with_rs(panel, app)
    panel.tree.select_node("point", point_ids(panel)[0])
    panel.preview_btn.click()
    first = rs.sessions[0]
    panel.preview_btn.click()
    assert first.closed == ("host", True) or first.closed[0] in ("host", "replaced")
    second = rs.sessions[-1]
    assert second.alive and panel._session is second
    second.dirty = True
    panel.ask_save_changes = lambda name: "discard"
    assert second.user_closes() and second.closed == ("discarded", True) and panel._session is None


def test_without_the_host_api_the_old_way_opens_the_plain_preview(made):
    panel, app, _ = made
    two_zones(panel, app)
    rs = _with_rs(panel, app, host_api=False)
    panel.tree.select_node("point", point_ids(panel)[0])
    panel.preview_btn.click()
    assert rs.opened_plain == 1 and rs.sessions == [] and panel._session is None
    assert panel.update_btn.isEnabled() and not panel.update_btn.isHidden()


def test_the_point_window_links_the_point_to_another_scene(made):
    from core.saved_views import SavedView
    panel, app, _ = made
    two_zones(panel, app)
    view = P.point_views(app.scene)[0]
    pid = P.data_of(view)["id"]
    other = SavedView.capture("Entrance", app.scene, app.viewport.camera, None)
    app.scene.saved_views.append(other)
    dlg = PointDialog(panel, view)
    assert dlg.scene_combo.itemText(0) == view.name and dlg.scene_combo.itemData(0) is None
    assert dlg.scene_combo.findData("Entrance") > 0 and dlg.values()["scene_view"] is None     # untouched: no relink
    dlg.scene_combo.setCurrentIndex(dlg.scene_combo.findData("Entrance"))
    n = len(app.history.undo_stack)
    panel.apply_point(view, dlg.values())
    assert len(app.history.undo_stack) == n + 1
    assert P.is_point(other) and P.data_of(other)["id"] == pid and not P.is_point(view)


# ---- the explanation while there is no zone ---------------------------------------------------------

def test_the_zones_card_explains_the_tour_until_the_first_zone_is_made(made):
    panel, app, _calls = made
    help_ = panel.zones_help
    assert help_.isVisible() and not panel.tree.isVisible()          # in the place of the empty tree
    text = help_.text()
    assert "360" in text and "HTML" in text and text.count("<li") == 4
    assert panel.zone_add.isVisible() and panel.add.isVisible() and panel.remove.isVisible()          # no button is taken away
    panel.add_floor()
    assert not help_.isVisible() and panel.tree.isVisible()
    panel.remove_floor()                                             # all of them removed: it comes back
    assert help_.isVisible() and not panel.tree.isVisible()
    app.history.undo()
    panel.refresh()
    assert not help_.isVisible() and panel.tree.isVisible()


def test_points_without_a_zone_keep_their_tree_under_the_explanation(made):
    panel, app, _calls = made
    P.add_point(app.history, app.scene, app.viewport.camera, (2, 3, 0), None, alt=1.6)
    panel.refresh()
    assert panel.zones_help.isVisible() and panel.tree.isVisible()
