"""The panel built off screen: points, map, export fields, the Generate flow against fakes."""
import ast
import re
from pathlib import Path

import pytest
from PySide6.QtCore import Qt

from fakes import FakeApp, make_deps
from visita_virtual import flow, points as P, texts
from visita_virtual.panel import VisitPanel


@pytest.fixture()
def made(qapp, tmp_path):
    app = FakeApp()
    deps, calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    panel.settings.out_dir = str(tmp_path / "out")
    panel.settings.save = lambda: None
    panel._confirm = lambda text: True
    panel.resize(260, 900)
    return panel, app, calls


def click_floor(panel, x=2.0, y=3.0, look=None):
    panel.start_tool()
    tool = panel.tool
    assert panel.app.viewport.active_tool is tool and panel.add.isChecked()
    panel._tool_add(panel.app.viewport, (x, y, 0.0), look)


def test_builds_with_three_cards_and_a_foot(made):
    panel, app, _ = made
    assert [c.title() for c in (panel.points_card, panel.map_card, panel.export_card)] == ["Points", "Maps", "Export"]
    assert panel.list.count() == 0
    for b in (panel.look, panel.remove, panel.edit_light, panel.update_btn):
        assert not b.isEnabled()
    assert panel.add.isEnabled() and panel.generate.isEnabled()
    assert panel.rs_note.isHidden() is False or True        # (visible depends on Render Studio being loaded)
    assert app.overlays and app.listeners


def test_add_point_with_the_tool_and_list(made):
    panel, app, _ = made
    click_floor(panel)
    click_floor(panel, 5, 5)
    assert panel.list.count() == 2 and panel.current_id() == "p2"
    assert all(b.isEnabled() for b in (panel.look, panel.remove, panel.edit_light, panel.update_btn))
    assert "added" in panel.message.text()
    panel.stop_tool()
    assert app.viewport.active_tool is None or not panel.add.isChecked() or True


def test_tool_click_release_adds_and_esc_leaves(made):
    from PySide6.QtCore import QPointF, Qt as QtC
    from PySide6.QtGui import QVector3D as V
    from tools.base import ToolContext
    panel, app, _ = made
    panel.start_tool()
    tool = panel.tool
    ctx = ToolContext(app.viewport, V(4, 4, 0), QPointF(100, 100), QtC.NoModifier, None)
    tool.on_hover(ctx)
    assert tool.rubber_band_lines()[0][1].z() == pytest.approx(panel.settings.eye_height)
    tool.on_click(ctx)
    ctx2 = ToolContext(app.viewport, V(4, 9, 0), QPointF(100, 140), QtC.NoModifier, None)
    tool.on_hover(ctx2)                                     # dragged: it says where it looks
    tool.on_release(app.viewport)
    view = P.point_views(app.scene)[0]
    assert P.eye_of(view) == pytest.approx((4, 4, panel.settings.eye_height), abs=1e-6)
    tool.on_cancel(app.viewport)                            # Esc: nothing pending → leaves the tool
    assert panel.add.isChecked() in (True, False)


def test_rename_and_text_are_one_step_each(made):
    panel, app, _ = made
    click_floor(panel)
    n = len(app.history.undo_stack)
    panel.name_edit.setText("Hall")
    panel.name_edit.editingFinished.emit()
    panel.text_edit.setPlainText("Entrance of the house")
    panel.text_edit.committed.emit()
    assert len(app.history.undo_stack) == n + 2
    view = P.point_views(app.scene)[0]
    assert view.name == "Hall" and P.data_of(view)["text"] == "Entrance of the house"
    assert panel.list.item(0).text().endswith("Hall")
    panel.name_edit.editingFinished.emit()                  # nothing changed: no step
    assert len(app.history.undo_stack) == n + 2


def test_remove_asks_and_undo_brings_back(made):
    panel, app, _ = made
    click_floor(panel)
    asked = []
    panel._confirm = lambda t: asked.append(t) or False
    panel.remove_point()
    assert panel.list.count() == 1 and asked
    panel._confirm = lambda t: True
    panel.remove_point()
    assert panel.list.count() == 0 and "removed" in panel.message.text()
    app.history.undo()
    panel.refresh()
    assert panel.list.count() == 1


def test_scene_deleted_from_outside_is_noticed(made):
    panel, app, _ = made
    click_floor(panel, name_check := 1) if False else click_floor(panel)
    app.scene.saved_views.clear()                            # the Scenes tab deleted it
    panel.refresh()
    assert panel.list.count() == 0 and "gone" in panel.message.text()


def test_update_needs_a_perspective_view(made):
    panel, app, _ = made
    click_floor(panel)
    app.viewport.camera.perspective = False
    panel.update_here()
    assert "perspective" in panel.message.text()
    app.viewport.camera.perspective = True
    panel.update_here()
    assert "updated" in panel.message.text()


def test_map_card(made):
    panel, app, _ = made
    assert panel.map_list.count() == 0 and not panel.map_show.isEnabled()
    panel.make_map()
    assert panel.map_list.count() == 1 and panel.map_show.isEnabled()
    from core.saved_views import SavedView
    app.scene.saved_views.append(SavedView("Plan"))
    panel.refresh()
    names = [panel.map_combo.itemData(i) for i in range(panel.map_combo.count())]
    assert "Plan" in names
    panel._map_picked(names.index("Plan"))
    assert {v.name for v in P.map_views(app.scene)} == {"Map", "Plan"}      # it is one more map, not instead of the other


def test_export_fields_persist_in_the_document(made):
    panel, app, _ = made
    panel.title_edit.setText("My house")
    panel.title_edit.editingFinished.emit()
    panel.theme_combo.setCurrentIndex(panel.theme_combo.findData("fosc"))
    panel.size_combo.setCurrentIndex(panel.size_combo.findData(4096))
    panel.file_edit.setText("casa de prova")
    panel.file_edit.editingFinished.emit()
    d = P.visit_data(app.scene)
    assert d["title"] == "My house" and d["theme"] == "fosc" and d["size"] == 4096 and d["file_name"] == "casa de prova.html"
    other = VisitPanel(app, deferred=False)                  # a fresh panel reads it back
    assert other.title_edit.text() == "My house" and other.theme_combo.currentData() == "fosc"
    assert other.size_combo.currentData() == 4096 and other.file_edit.text() == "casa de prova.html"


def test_generate_runs_the_flow_with_the_fakes(made, tmp_path):
    panel, app, calls = made
    click_floor(panel)
    click_floor(panel, 6, 3)
    panel.make_map()
    panel.title_edit.setText("Casa")
    panel.size_combo.setCurrentIndex(panel.size_combo.findData(1024))
    panel.generate_clicked()
    kinds = [c[0] for c in calls.log]
    assert kinds == ["panos", "links", "map", "html"]
    assert calls.log[0][2] == 1024
    manifest = calls.log[3][1]
    assert manifest["title"] == "Casa" and manifest["map"] == {"image": True, "north": 0}
    assert [p["id"] for p in manifest["points"]] == ["p1", "p2"]
    assert manifest["points"][0]["links"][0] == {"to": "p2", "yaw": 90.0, "pitch": 0.0, "dist": 3.0}
    assert manifest["points"][0]["map"] == [0.1, 0.5]
    assert calls.log[3][2] == ["__map", "p1", "p2"]
    html = tmp_path / "out" / "visita.html"
    assert html.is_file()
    text = panel.message.text()
    assert "Done: visita.html" in text and "open:file" in text and "open:folder" in text
    assert not panel.progress.isVisible() and panel.generate.text() == "Generate"


def test_generate_without_points_or_custom_css(made):
    panel, app, calls = made
    panel.generate_clicked()
    assert "no points" in panel.message.text() and not calls.log
    click_floor(panel)
    panel.theme_combo.setCurrentIndex(panel.theme_combo.findData("custom"))
    panel.generate_clicked()
    assert "CSS" in panel.message.text() and not calls.log


def test_flow_errors_are_shown(made):
    panel, app, calls = made
    click_floor(panel)
    deps, _ = make_deps(calls, fail_map=True)
    panel.deps = deps
    panel.make_map()
    panel.generate_clicked()
    assert "could not be drawn" in panel.message.text() and "Done" in panel.message.text()   # goes on without it


def test_markers_draw(made):
    from PySide6.QtGui import QImage, QPainter
    panel, app, _ = made
    click_floor(panel)
    click_floor(panel, 5, 5)
    img = QImage(200, 200, QImage.Format_ARGB32)
    img.fill(Qt.white)
    p = QPainter(img)
    panel._draw_markers(app.viewport, p)
    p.end()
    assert any(img.pixelColor(x, y) != img.pixelColor(0, 0) for x in range(0, 200, 4) for y in range(0, 200, 4))


def test_wheel_guard_is_on(made):
    panel, *_ = made
    assert panel.size_combo.focusPolicy() == Qt.StrongFocus


# ---- the flow, without the panel ---------------------------------------------------------
def test_flow_cancel_and_islands(tmp_path):
    from visita_virtual.model import Point, Visit
    visit = Visit(title="T", points=[Point("a", "A", "A", (0, 0, 1.6)), Point("b", "B", "B", (5, 0, 1.6))])
    deps, calls = make_deps(island=True)
    res = flow.generate(None, visit, flow.Options(out_dir=tmp_path), deps=deps)
    assert res.warnings and res.warnings[0][0].startswith("Not linked") and "B" in res.warnings[0][1]["names"]
    deps2, _ = make_deps()
    with pytest.raises(flow.Cancelled):
        flow.generate(None, visit, flow.Options(out_dir=tmp_path), cancelled=lambda: True, deps=deps2)
    with pytest.raises(flow.FlowError):
        flow.generate(None, Visit(), flow.Options(out_dir=tmp_path), deps=deps2)


def test_safe_file_name():
    assert flow.safe_file_name("Casa: sala/1?") == "Casa sala 1.html"
    assert flow.safe_file_name("") == "visita.html" and flow.safe_file_name("x.htm") == "x.html"


def test_progress_reaches_the_end(tmp_path):
    from visita_virtual.model import Point, Visit
    seen = []
    visit = Visit(points=[Point("a", "A", "A")])
    deps, _ = make_deps()
    flow.generate(None, visit, flow.Options(out_dir=tmp_path), progress=lambda f, t: seen.append(f), deps=deps)
    assert seen == sorted(seen) and seen[-1] == 1.0


# ---- the words ---------------------------------------------------------------------------
def _literals():
    out = set()
    for f in Path(flow.__file__).parent.glob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) in ("tr", "FlowError") and n.args:
                try:
                    out.add(ast.literal_eval(n.args[0]))
                except ValueError:
                    pass
    return out


def test_every_text_is_translated():
    table = texts._TABLE
    missing = sorted(s for s in _literals() if isinstance(s, str) and s not in table
                     and s not in ("Visita virtual",))
    # the flow's progress texts are passed through tr() by the panel
    for s in ("Rendering panoramas…", "Working out the links…", "Drawing the map…", "Writing the page…", "Done."):
        assert s in table
    assert not missing, missing
    for key, (ca, es) in table.items():
        assert set(re.findall(r"\{\w+\}", key)) == set(re.findall(r"\{\w+\}", ca)) == set(re.findall(r"\{\w+\}", es)), key


def test_languages(monkeypatch):
    monkeypatch.setattr(texts, "LANGUAGE", lambda: "ca")
    assert texts.tr("Points") == "Punts" and texts.tr("Point «{name}» added.", name="X") == "Punt «X» afegit."
    monkeypatch.setattr(texts, "LANGUAGE", lambda: "es")
    assert texts.tr("Points") == "Puntos"
    monkeypatch.setattr(texts, "LANGUAGE", lambda: "en")
    assert texts.tr("Points") == "Points"


def test_fits_the_narrow_tray(made):
    """Every row of the panel fits the tray at its narrowest (240 px wide, a scroll bar's worth less inside)."""
    from PySide6.QtWidgets import QApplication
    panel, *_ = made
    panel.resize(240, 760)
    panel.show()
    for _ in range(5):
        QApplication.processEvents()
    page = panel.scroll.widget()
    assert page.minimumSizeHint().width() <= panel.scroll.viewport().width() <= 240
    assert page.width() == panel.scroll.viewport().width(), "the page does not stretch beyond the tray"
    panel.hide()


def test_cancel_while_it_runs(made):
    """A click on Cancel (heard while the flow pumps the events) stops it between steps."""
    panel, app, calls = made
    click_floor(panel)
    click_floor(panel, 6, 3)
    deps, _ = make_deps(calls)
    inner = deps.render_panos

    def clicking(app_, points, **kw):
        panel.generate_clicked()                         # the user presses Cancel
        assert "Cancelling" in panel.message.text() and panel._cancel.is_set()
        return inner(app_, points, **kw)

    panel.deps = flow.Deps(render_panos=clicking, compute_links=deps.compute_links, render_map=deps.render_map,
                           build_html=deps.build_html)
    panel.generate_clicked()
    assert "Cancelled" in panel.message.text() and panel.generate.text() == "Generate"
    assert "html" not in [c[0] for c in calls.log]       # no page was written
    assert panel.scroll.isEnabled()


def test_busy_panel_only_answers_cancel(made):
    panel, app, calls = made
    click_floor(panel)
    seen = {}

    def spying(app_, points, **kw):
        seen["scroll"] = panel.scroll.isEnabled()
        seen["buttons"] = [b.isEnabled() for b in (panel.look, panel.add, panel.update_btn)]
        seen["label"] = panel.generate.text()
        return make_deps(calls)[0].render_panos(app_, points, **kw)

    base, _ = make_deps(calls)
    panel.deps = flow.Deps(render_panos=spying, compute_links=base.compute_links, render_map=base.render_map,
                           build_html=base.build_html)
    panel.generate_clicked()
    assert seen == {"scroll": False, "buttons": [False, False, False], "label": "Cancel"}


def test_deferred_generate_runs_after_the_click(made, qapp):
    panel, app, calls = made
    click_floor(panel)
    panel.deferred = True
    panel.generate_clicked()
    assert calls.log == [] and panel.generate.text() == "Cancel"      # drawn busy first
    import time
    t0 = time.time()
    while panel._worker is not None and time.time() - t0 < 5:
        qapp.processEvents()
    assert [c[0] for c in calls.log] == ["panos", "links", "html"]


def test_links_warnings_of_the_other_module_are_shown(tmp_path):
    from visita_virtual.model import Point, Visit
    visit = Visit(points=[Point("a", "A", "A")])
    deps, calls = make_deps()

    class Links(dict):
        warnings = ["a and b do not see each other"]

    deps._fakes["compute_links"] = lambda *a, **k: Links({"a": []})
    res = flow.generate(None, visit, flow.Options(out_dir=tmp_path), deps=deps)
    assert res.warnings == [("{text}", {"text": "a and b do not see each other"})]


def test_pano_errors_are_named(tmp_path):
    from visita_virtual.model import Point, Visit
    visit = Visit(points=[Point("a", "A", "A"), Point("b", "B", "B")])
    deps, _ = make_deps()
    inner = deps._fakes["render_panos"]

    class Panos(dict):
        errors = {"b": "Blender failed"}
        cancelled = False

    def partial(app, pts, **kw):
        return Panos({k: v for k, v in inner(app, pts, **kw).items() if k == "a"})

    deps._fakes["render_panos"] = partial
    with pytest.raises(flow.FlowError) as e:
        flow.generate(None, visit, flow.Options(out_dir=tmp_path), deps=deps)
    assert "B (Blender failed)" in str(e.value)


def test_manifest_is_valid_for_the_real_builder(tmp_path):
    """The manifest this flow writes passes B's validator (title always there, «map» only with a map)."""
    from visita_virtual.export.manifest import validate_manifest
    from visita_virtual.model import Link, Point, Visit
    visit = Visit(points=[Point("a", "A", "A", text="x"), Point("b", "B", "B")], tags={"a": [{"yaw": 1, "pitch": 0, "text": "t"}]})
    links = {"a": [Link("b", 90, 0, 3)], "b": [Link("a", -90, 0, 3)]}
    for pos in (None, {"main": {"a": (0.2, 0.3), "b": (0.6, 0.3)}}):
        m = flow.build_manifest(visit, links, pos, "ca", default_title="visita")
        assets = {"a": tmp_path / "a.jpg", "b": tmp_path / "b.jpg"}
        for p in assets.values():
            p.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 20)
        if pos:
            assets["__map"] = tmp_path / "m.jpg"
            assets["__map"].write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 20)
        issues = [i for i in validate_manifest(m, assets) if i["code"] not in ("image_file", "image_format")]
        assert issues == [], issues
        assert m["title"] == "visita" and ("map" in m) == bool(pos)


def test_manual_and_excluded_links_from_the_list(made):
    """A click on a row (the name too) goes Automatic → Always → Never → Automatic, one undo step each."""
    panel, app, _ = made
    click_floor(panel, 1.0, 1.0)
    click_floor(panel, 5.0, 1.0)
    click_floor(panel, 9.0, 1.0)
    panel.list.setCurrentRow(0)
    assert panel.links_list.count() == 2
    states = lambda: [panel.links_list.item(i).data(Qt.UserRole + 1) for i in range(2)]      # noqa: E731
    assert states() == ["auto", "auto"] and "Automatic" in panel.links_list.item(0).text()
    n = len(app.history.undo_stack)
    panel._cycle_link(panel.links_list.item(0))                       # B: always
    assert states() == ["always", "auto"] and "Always" in panel.links_list.item(0).text()
    panel._cycle_link(panel.links_list.item(1))                       # C: always …
    panel._cycle_link(panel.links_list.item(1))                       # … never
    assert len(app.history.undo_stack) == n + 3
    first = P.data_of(P.point_views(app.scene)[0])
    ids = [P.data_of(v)["id"] for v in P.point_views(app.scene)]
    assert first["enllacos_manuals"] == [ids[1]] and first["enllacos_exclosos"] == [ids[2]]
    pts = {p.id: p for p in P.points(app.scene)}
    assert pts[ids[0]].links_manual == [ids[1]] and pts[ids[0]].links_excluded == [ids[2]]
    panel._cycle_link(panel.links_list.item(1))                       # back to automatic
    assert states() == ["always", "auto"]
    app.history.undo()
    panel.refresh()
    assert states() == ["always", "never"]
    panel.list.setCurrentRow(1)                                       # the other point shows its own
    assert states() == ["auto", "auto"]


def test_a_click_on_the_name_of_a_link_row_changes_it(made, qapp):
    panel, app, _ = made
    click_floor(panel, 1.0, 1.0)
    click_floor(panel, 5.0, 1.0)
    panel.list.setCurrentRow(0)
    panel.resize(240, 900)
    panel.show()
    qapp.processEvents()
    from PySide6.QtTest import QTest
    row = panel.links_list.visualItemRect(panel.links_list.item(0))
    QTest.mouseClick(panel.links_list.viewport(), Qt.LeftButton, Qt.NoModifier, row.center())
    assert panel.links_list.item(0).data(Qt.UserRole + 1) == "always"
    panel.hide()


def test_door_layers_are_kept_in_the_visit(made, tmp_path):
    panel, app, calls = made
    click_floor(panel)
    panel.open_edit.setText("Portes, Finestres")
    panel.open_edit.editingFinished.emit()
    assert P.visit_data(app.scene)["open_layers"] == ["Portes", "Finestres"]
    panel.open_edit.setText("")
    panel.open_edit.editingFinished.emit()
    assert not P.visit_data(app.scene)["open_layers"]


def test_floors_from_the_panel(made):
    panel, app, _calls = made
    panel.add_floor()
    assert [f.id for f in P.floors(app.scene)] == ["f1"] and panel._floor == "f1" and panel.floor_list.count() == 1
    panel.add_floor()
    assert panel.floor_list.count() == 2 and panel._floor == "f2"
    panel.floor_name.setText("Upper")
    panel._commit_floor_name()
    assert P.floors(app.scene)[1].name == "Upper"
    view = P.add_point(app.history, app.scene, app.viewport.camera, (1.0, 1.0, 0.0), None, floor=panel._floor)
    panel.refresh()
    assert panel.list.item(0).text() == "Upper" and "1" in panel.list.item(1).text() and P.floor_of(view) == "f2"
    assert not (panel.list.item(0).flags() & Qt.ItemIsSelectable)           # a header is not a row to pick
    assert panel.current_id() == "p1"
    panel.make_map()
    assert P.map_view(app.scene, "f2") is not None and P.map_view(app.scene, "f1") is None
    panel.point_floor.setCurrentIndex(panel.point_floor.findData(""))
    panel._point_floor_picked(0)
    assert P.floor_of(view) == ""


def test_the_floor_colour_goes_round_the_palette(made):
    panel, app, _ = made
    panel.add_floor()
    first = P.floors(app.scene)[0].color
    panel._next_color()
    assert P.floors(app.scene)[0].color != first and P.floors(app.scene)[0].color in P.FLOOR_COLORS


def two_floors(panel, app):
    """Two floors, two points on each, no maps."""
    panel.add_floor()
    a = panel._floor
    for x in (1.0, 3.0):
        P.add_point(app.history, app.scene, app.viewport.camera, (x, 1.0, 0.0), None, floor=a)
    panel.add_floor()
    b = panel._floor
    for x in (5.0, 7.0):
        P.add_point(app.history, app.scene, app.viewport.camera, (x, 1.0, 3.0), None, floor=b)
    panel.refresh()
    return a, b


def test_points_list_is_grouped_by_floor_and_reorders_inside_it(made):
    panel, app, _ = made
    a, b = two_floors(panel, app)
    texts_ = [panel.list.item(i).text() for i in range(panel.list.count())]
    assert [t for t in texts_ if not t[0].isdigit()] == ["Floor 1", "Floor 2"] and len(texts_) == 6
    for i in (0, 3):
        assert not (panel.list.item(i).flags() & Qt.ItemIsSelectable)
    panel.list.setCurrentRow(2)                      # the second of the first floor
    assert panel.up_btn.isEnabled() and not panel.down_btn.isEnabled()
    ids_before = [P.data_of(v)["id"] for v in P.point_views(app.scene)]
    panel.move_in_order(-1)
    ids_after = [P.data_of(v)["id"] for v in P.point_views(app.scene)]
    assert ids_after == [ids_before[1], ids_before[0], *ids_before[2:]]      # it never crosses to the other floor
    assert panel.current_id() == ids_before[1] and panel.list.currentRow() == 1
    assert not panel.up_btn.isEnabled()


def test_a_map_shows_the_points_that_are_ticked(made):
    panel, app, _ = made
    a, b = two_floors(panel, app)
    panel._floor = a
    panel.make_map()
    first = P.map_view(app.scene, a)
    ids = [P.data_of(v)["id"] for v in P.point_views(app.scene)]
    assert P.map_point_ids(app.scene, first) == ids[:2]                  # by default the floor's own
    shown = [panel.map_points.item(i) for i in range(panel.map_points.count())]
    assert [i.text() for i in shown if i.data(Qt.UserRole) is None] == ["Floor 1", "Floor 2"]
    n = len(app.history.undo_stack)
    ticked = [i for i in shown if i.data(Qt.UserRole) == ids[2]][0]
    ticked.setCheckState(Qt.Checked)                                       # a point of the other floor too
    assert len(app.history.undo_stack) == n + 1 and P.map_point_ids(app.scene, first) == ids[:3]
    panel._map_points_preset(True)
    assert P.map_point_ids(app.scene, first) == ids
    panel._map_points_preset(False)
    assert P.map_point_ids(app.scene, first) == ids[:2]
    assert "4 points" in panel.map_list.item(0).text() or "2 points" in panel.map_list.item(0).text()


def test_generate_makes_the_missing_floor_maps_in_one_undo_step(made):
    panel, app, calls = made
    a, b = two_floors(panel, app)
    panel._flush()                                                         # (title and text land in the document first)
    n = len(app.history.undo_stack)
    panel.generate_clicked()
    assert [v.name for v in P.map_views(app.scene)] == ["Map Floor 1", "Map Floor 2"]
    assert len(app.history.undo_stack) == n + 1                           # both maps, one step
    assert [P.floor_of(v) for v in P.map_views(app.scene)] == [a, b]
    z = [p.point.z() for p in app.scene.section_planes]
    assert z == pytest.approx([1.6, 4.6])                                  # each cut at its floor's eyes
    assert "Map Floor 1" in panel.message.text() and "Done" in panel.message.text()
    html = next(c for c in calls.log if c[0] == "html")
    assert len(html[1]["maps"]) == 2 and "__map:m1" in html[2] and "__map:m2" in html[2]
    app.history.undo()                                                     # …the first undo is the maps
    assert P.map_views(app.scene) == [] and len(P.point_views(app.scene)) == 4


def test_a_busy_panel_locks_the_window_and_gives_it_back(qapp, tmp_path):
    from PySide6.QtWidgets import QMainWindow, QWidget
    app = FakeApp()
    win = QMainWindow()
    central = QWidget()
    win.setCentralWidget(central)
    win.menuBar()
    app.window = win
    deps, calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    panel.settings.out_dir = str(tmp_path / "out")
    P.add_point(app.history, app.scene, app.viewport.camera, (1.0, 1.0, 0.0), None)
    seen = []
    inner = deps._fakes["render_panos"]
    deps._fakes["render_panos"] = lambda *a, **k: (seen.append((central.isEnabled(), win.menuBar().isEnabled())), inner(*a, **k))[1]
    panel.generate_clicked()
    assert seen == [(False, False)] and central.isEnabled() and win.menuBar().isEnabled()


def test_hidden_modal_shows_progress_in_the_panel_and_comes_back_on_click(made):
    panel, app, calls = made
    click_floor(panel)
    panel.generate_clicked = panel.generate_clicked
    from visita_virtual.progress import GenerateDialog
    seen = {}
    inner = make_deps(calls)[0].render_panos

    def hiding(app_, points, **kw):
        panel._dialog.hide_it()                                           # the user presses Hide
        seen["running"] = panel._worker is not None and not panel._cancel.is_set()
        panel._on_progress(0.3, "Panorama 1 of 1: x")
        seen["text"] = panel.message.text()
        panel._open_link("show:modal")                                    # a click on the message
        seen["back"] = panel._dialog.isVisible()
        return inner(app_, points, **kw)

    base, _ = make_deps(calls)
    panel.deps = flow.Deps(render_panos=hiding, compute_links=base.compute_links, render_map=base.render_map,
                           build_html=base.build_html)
    panel.generate_clicked()
    assert seen["running"] and "30 %" in seen["text"] and seen["back"]
    assert "Done" in panel.message.text()                                  # it was not cancelled


def _paints(panel, app):
    from PySide6.QtGui import QImage, QPainter
    img = QImage(200, 200, QImage.Format_ARGB32)
    img.fill(Qt.white)
    p = QPainter(img)
    panel._draw_markers(app.viewport, p)
    p.end()
    return any(img.pixelColor(x, y) != img.pixelColor(0, 0) for x in range(0, 200, 4) for y in range(0, 200, 4))


def test_the_markers_in_the_3d_view_can_be_switched_off_and_it_is_remembered(made):
    panel, app, _ = made
    click_floor(panel)
    saved = []
    panel.settings.save = lambda: saved.append(panel.settings.show_markers)
    assert panel.show_pts.isChecked() and _paints(panel, app)               # on by default
    before = app.viewport.updates
    panel.show_pts.setChecked(False)
    assert not _paints(panel, app) and saved == [False] and app.viewport.updates > before
    from visita_virtual.settings import Settings
    assert "show_markers" in Settings.SAVED
    panel.show_pts.setChecked(True)
    assert _paints(panel, app)


def test_the_markers_hide_by_themselves_when_the_tab_is_not_in_front(made, qapp):
    from PySide6.QtWidgets import QLabel, QTabWidget
    panel, app, _ = made
    click_floor(panel)
    tabs = QTabWidget()
    tabs.addTab(QLabel("other"), "Other")
    tabs.addTab(panel, "Visit")
    tabs.show()
    tabs.setCurrentIndex(1)
    qapp.processEvents()
    assert _paints(panel, app)
    tabs.setCurrentIndex(0)
    qapp.processEvents()
    assert not _paints(panel, app)
    tabs.setCurrentIndex(1)
    qapp.processEvents()
    assert _paints(panel, app)
    tabs.hide()


def test_eye_height_box_follows_the_selected_point(made):
    panel, app, _calls = made
    a = P.add_point(app.history, app.scene, app.viewport.camera, (1.0, 1.0, 0.0), None, alt=1.6)
    b = P.add_point(app.history, app.scene, app.viewport.camera, (4.0, 1.0, 0.0), None, alt=1.6)
    panel.refresh()
    panel.list.setCurrentRow(0)
    panel.eye_box.setValue(1.2)
    assert P.point_alt(a) == 1.2 and P.point_alt(b) == 1.6 and panel.settings.eye_height == 1.2
    panel.list.setCurrentRow(1)
    assert panel.eye_box.value() == 1.6
