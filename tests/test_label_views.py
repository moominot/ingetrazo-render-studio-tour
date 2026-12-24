"""The buttons of a label that take to another view of the visit: ``[view ID]`` in its text, a named button in the page."""
import pytest

from test_labels_panel import made, two_points_and_a_wall_label  # noqa: F401 (the fixture)
from visita_virtual import icons, labels as L, points as P, rich_text as R
from visita_virtual.export import manifest as M
from visita_virtual.label_editor import ICON_NAMES

NAMES = {"p1": "Hall", "p2": "Roof <1>"}


def test_the_marker_becomes_a_named_button_and_a_lost_one_goes_with_its_line():
    out = R.export_fields("Lift\n[view p1]\n[view p9]\n[view p2]", views=NAMES)
    assert out["html"] == 'Lift<br><a data-view="p1">Hall</a><br><a data-view="p2">Roof &lt;1&gt;</a>'
    assert out["text"] == "Lift\nHall\nRoof <1>"
    assert R.view_refs("[view p1] [view p9] [view p1]") == ["p1", "p9"]
    assert R.first_line("[view p1]", views=NAMES) == "Hall" and R.first_line("[view p1]\nLift") == "Lift"


def test_a_hand_written_button_to_nowhere_is_only_its_text():
    assert "data-view" not in R.export_fields('<a data-view="p9">x</a> <b>y</b>', views=NAMES)["html"]
    assert "data-view" not in R.clean_html('<a data-view="p1">x</a>')


def test_every_icon_is_known_everywhere(qapp):
    assert set(M.TAG_ICONS) == set(L.ICONS) == {k for k, _n in ICON_NAMES}
    assert all("tag_" + k in icons._DRAW for k in L.ICONS)


@pytest.fixture()
def form(made):  # noqa: F811
    panel, app = made
    two_points_and_a_wall_label(panel, app)
    lid = L.labels(app.scene)[0]["id"]
    panel.labels.edit_label(lid)
    return panel, app, lid, panel.labels.popover.form


def test_the_menu_puts_a_button_and_the_text_keeps_the_marker(form):
    panel, app, lid, f = form
    ids = list(P.names(app.scene))
    acts = [a for a in f.view_menu().actions() if not a.isSeparator()]
    assert [a.text() for a in acts] == list(P.names(app.scene).values()) and all(a.isEnabled() for a in acts)
    acts[0].trigger()
    assert f.insert_view(ids[1]) and not f.insert_view("nowhere")
    assert f.source() == f"Wall\n[view {ids[0]}]\n[view {ids[1]}]"
    assert not any(a.isEnabled() for a in f.view_menu().actions() if not a.isSeparator())
    n = len(app.history._undo) if hasattr(app.history, "_undo") else None
    panel.labels.popover.accept()
    assert L.get(app.scene, lid)["text"] == f"Wall\n[view {ids[0]}]\n[view {ids[1]}]"
    assert n is None or len(app.history._undo) == n + 1
    panel.labels.edit_label(lid)                                   # opened again: the same, with the names
    assert f.source() == f"Wall\n[view {ids[0]}]\n[view {ids[1]}]"
    assert P.names(app.scene)[ids[0]] in f.text.toPlainText()
    panel.labels.popover.reject()


def test_a_deleted_view_is_said_and_its_id_is_not_given_again(form):
    panel, app, lid, f = form
    panel.labels.popover.reject()
    gone = list(P.names(app.scene))[1]
    L.set_label(app.history, app.scene, lid, text=f"Wall\n[view {gone}]")
    view = next(v for v in P.point_views(app.scene) if P.data_of(v)["id"] == gone)
    app.scene.saved_views.remove(view)
    assert P._next_id(app.scene) != gone
    names = P.names(app.scene)
    found = L.warnings_for(L.labels(app.scene), {lid: ["p1"]}, names)
    assert len(found) == 1 and found[0][1] == {"name": "Wall"}
    panel.labels.edit_label(lid)
    assert f.source() == f"Wall\n[view {gone}]"                    # kept until the person takes it off
    panel.labels.popover.reject()


def test_the_page_refuses_a_button_to_a_point_that_is_not_there():
    point = {"id": "p1", "name": "Hall", "tags": [{"yaw": 0, "pitch": 0, "text": "x", "html": '<a data-view="p7">x</a>'}]}
    codes = [i["code"] for i in M.validate_manifest({"title": "t", "points": [point]})]
    assert "view_unknown" in codes
