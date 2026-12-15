"""The Labels card and its tool, off screen: a click on the model makes a label (one undo step), the list edits it."""
import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QVector3D as V

from fakes import FakeApp, make_deps
from visita_virtual import labels as L, points as P
from visita_virtual.panel import VisitPanel


@pytest.fixture()
def made(qapp, tmp_path):
    app = FakeApp()
    deps, calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    panel.settings.out_dir = str(tmp_path / "out")
    panel.settings.save = lambda: None
    panel.resize(260, 900)
    return panel, app


def click(panel, app, face, group=None, world=(1.0, 2.0, 0.0)):
    from tools.base import ToolContext
    app.viewport.pick_face_any = lambda x, y: (face, group)
    ctx = ToolContext(app.viewport, V(*world), QPointF(10, 10), Qt.NoModifier, None)
    panel.labels.start_tool()
    assert app.viewport.active_tool is panel.labels.tool and panel.labels.add.isChecked()
    panel.labels.tool.on_click(ctx)


def test_card_is_after_points(made):
    panel, _ = made
    assert panel.labels.card.title() == "Labels" and panel.labels.list.count() == 0
    assert not panel.labels.remove_btn.isEnabled() and panel.labels.add.isEnabled()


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
    assert panel.labels.list.count() == 1 and panel.labels.text.toPlainText() == "Oak"
    app.history.undo()
    panel.refresh()
    assert L.labels(app.scene) == [] and panel.labels.list.count() == 0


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


def test_edit_text_icon_show_remove(made):
    panel, app = made
    click(panel, app, app.scene.groups[0].mesh.faces[1], world=(4.0, 0.0, 1.5))
    lc = panel.labels
    lc.text.setPlainText("Lime plaster")
    lc.text.committed.emit()
    lc.icon_box.setCurrentIndex(lc.icon_box.findData("door"))
    lc.icon_box.activated.emit(lc.icon_box.currentIndex())
    a = L.labels(app.scene)[0]
    assert (a["text"], a["icon"]) == ("Lime plaster", "door")
    assert [lc.icon_box.itemData(i) for i in range(lc.icon_box.count())] == list(L.ICONS)
    lc.show_label()
    assert (app.viewport.camera.target.x(), app.viewport.camera.target.z()) == pytest.approx((4.0, 1.5))
    assert app.viewport.camera.distance <= 3.0
    lc.remove_label()
    assert L.labels(app.scene) == [] and not lc.remove_btn.isEnabled()


def test_how_many_points_see_it_and_the_warning(made):
    panel, app = made
    lc = panel.labels
    P.add_point(app.history, app.scene, app.viewport.camera, (2, 3, 0), None, alt=1.6)
    P.add_point(app.history, app.scene, app.viewport.camera, (6, 3, 0), None, alt=1.6)
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), (0, 1, 0), "Wall", "info")
    L.add_label(app.history, app.scene, (60.0, 60.0, 1.5), None, "Lost", "info")
    panel._done()
    lc.count()
    assert lc.list.item(0).text().endswith("·  2") and lc.list.item(1).text().endswith("·  0")
    lc.list.setCurrentRow(1)
    assert "Not seen from any point" in lc.info.text()
    lc.list.setCurrentRow(0)
    assert lc.info.text() == "Seen from 2 of 2 points."


def test_markers_draw(made):
    panel, app = made
    L.add_label(app.history, app.scene, (4.0, 0.0, 1.5), None, "Wall", "star")
    panel._done()
    from PySide6.QtGui import QImage, QPainter
    img = QImage(200, 200, QImage.Format_ARGB32)
    p = QPainter(img)
    panel.show()
    panel.labels._draw_markers(app.viewport, p)
    p.end()


def test_the_card_fits_the_narrow_tray(made):
    panel, _ = made
    assert panel.labels.card.minimumSizeHint().width() <= 226
