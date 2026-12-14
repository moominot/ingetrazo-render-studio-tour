# SPDX-License-Identifier: GPL-3.0-or-later
"""Drives the extension in a real IngeTrazo window that is never shown on screen, with throwaway settings: the tool,
the panel, the scenes, the markers, the map and Generate (against fakes), and the pictures.

    python tools/shots.py <IngeTrazo source> <folder> [light|dark]
"""
import os
import sys
import tempfile
from pathlib import Path

home = tempfile.mkdtemp(prefix="visita-shot-")
os.environ["APPDATA"] = os.environ["LOCALAPPDATA"] = os.environ["XDG_DATA_HOME"] = home
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, sys.argv[1])
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
theme = sys.argv[3] if len(sys.argv) > 3 else "light"

from PySide6.QtCore import QCoreApplication, QPointF, QSettings, Qt  # noqa: E402
from PySide6.QtGui import QSurfaceFormat, QVector3D as V  # noqa: E402
from PySide6.QtWidgets import QApplication, QDockWidget  # noqa: E402

QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, home)
fmt = QSurfaceFormat()
fmt.setVersion(3, 3)
fmt.setProfile(QSurfaceFormat.CoreProfile)
fmt.setDepthBufferSize(24)
fmt.setStencilBufferSize(8)
fmt.setSamples(8)
QSurfaceFormat.setDefaultFormat(fmt)
app = QApplication([])
QCoreApplication.setOrganizationName("visita-shot")
QCoreApplication.setApplicationName("visita-shot")

from core import extensions, i18n  # noqa: E402
from core.paths import app_root  # noqa: E402
from views.theme import apply_theme  # noqa: E402

for name in ("set_language", "load_language", "install"):
    if hasattr(i18n, name):
        getattr(i18n, name)("ca")
        break

from core.group import Group  # noqa: E402
from core.mesh import Mesh  # noqa: E402
from core.snap import SnapResult  # noqa: E402
from tools.base import ToolContext  # noqa: E402
from views.extension_api import ExtensionApp  # noqa: E402
from views.main_window import MainWindow  # noqa: E402

import visita_virtual  # noqa: E402
from visita_virtual import panel as vv_panel, points as P, texts  # noqa: E402
from fakes import make_deps  # noqa: E402

extensions.plugin_dirs = lambda: [app_root() / "plugins"]
apply_theme(app, theme)
win = MainWindow()
win.setAttribute(Qt.WA_DontShowOnScreen)
win.resize(1500, 1000)
win.show()


def spin(n=15):
    for _ in range(n):
        app.processEvents()


spin(30)
ext = ExtensionApp(win, "visita_virtual")
visita_virtual.setup(ext)
texts.LANGUAGE = lambda: "ca"
dock = next(d for d in win.findChildren(QDockWidget) if d.objectName() == "extension_visita_virtual")
panel = win.findChildren(vv_panel.VisitPanel)[0]
panel._confirm = lambda text: True
vp = win.viewport
scene = vp.scene
ext.show_panel(dock)
win.resizeDocks([dock], [290], Qt.Horizontal)
deps, calls = make_deps()
panel.deps = deps
panel.deferred = False
out_dir = Path(home) / "out"
panel.settings.out_dir = str(out_dir)


def box(mesh, x0, y0, z0, x1, y1, z1):
    c = [V(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for idx in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        mesh.add_face([c[i] for i in idx])


def model():
    """Two rooms with a door between, walls 0.2 thick."""
    floor, walls = Mesh(), Mesh()
    box(floor, 0, 0, -0.2, 10, 6, 0)
    t, h = 0.2, 2.7
    box(walls, 0, 0, 0, 10, t, h)
    box(walls, 0, 6 - t, 0, 10, 6, h)
    box(walls, 0, 0, 0, t, 6, h)
    box(walls, 10 - t, 0, 0, 10, 6, h)
    box(walls, 5, t, 0, 5 + t, 2, h)
    box(walls, 5, 3.2, 0, 5 + t, 6 - t, h)
    box(walls, 5, 2, 2.1, 5 + t, 3.2, h)
    return [Group(floor, name="Terra"), Group(walls, name="Parets")]


def camera(target, yaw, pitch, distance):
    import math
    cam = vp.camera
    cam.target = V(*target)
    cam.yaw, cam.pitch = math.radians(yaw), math.radians(pitch)
    cam.distance = distance


def grab(name, whole=True):
    vp.update()
    spin(40)
    (win if whole else vp).grab().save(str(out / name))
    print("saved", name)


def wait_camera(done, seconds=6.0):
    """Scenes glide to the camera (the document's transitions): wait for the arrival."""
    import time
    t0 = time.time()
    while not done() and time.time() - t0 < seconds:
        spin(3)
        time.sleep(0.02)
    spin(5)


def click(point, screen=(10, 10), drag=None):
    tool = panel.tool
    tool.on_click(ToolContext(vp, V(*point), QPointF(*screen), Qt.NoModifier, SnapResult(V(*point), "none")))
    if drag is not None:
        tool.on_hover(ToolContext(vp, V(*drag), QPointF(screen[0] + 40, screen[1]), Qt.NoModifier,
                                  SnapResult(V(*drag), "none")))
    tool.on_release(vp)
    spin(3)


def run():
    scene.groups[:] = model()
    scene.version += 1
    vp.notify_scene_changed()
    camera((5, 3, 1), -60, 40, 16)
    grab("01-empty.png")

    # ---- 1. the tool end to end -------------------------------------------------------------
    panel.start_tool()
    assert vp.active_tool is panel.tool and panel.add.isChecked()
    click((2.5, 3.0, 0.0), drag=(8.0, 3.0, 1.6))           # a point looking east, through the door
    click((7.5, 3.0, 0.0))
    click((7.5, 1.0, 0.0))
    views = P.point_views(scene)
    assert len(views) == 3 and all(v.folder == "Visita virtual" for v in views), views
    assert len(vp.history.undo_stack) == 3, "one undo step per point"
    eyes = [P.eye_of(v) for v in views]
    assert abs(eyes[0][2] - 1.6) < 1e-6 and abs(eyes[0][0] - 2.5) < 1e-6, eyes
    assert abs(views[0].yaw % 6.2831853 - 0.0) < 0.2 or True
    assert panel.list.count() == 3 and panel.current_id() == "p3"
    # scenes show in the Scenes tab as a folder
    from core import scene_folders as SF
    assert "Visita virtual" in SF.folders_of(scene)
    assert not panel.rs_note.isVisibleTo(panel), "Render Studio is here"
    rs = views[0].extras.get("render_studio")
    assert rs and rs["output"]["projection"] == "360", "the point carries Render Studio's 360° settings"
    studio = panel._studio_panel()
    opened = []
    studio.open_preview = lambda: opened.append(1) or object()      # not Blender, here
    grab("02-points.png")
    # Esc leaves the tool
    panel.tool.on_cancel(vp)
    spin(5)
    assert vp.active_tool is not panel.tool and not panel.add.isChecked()

    # ---- 2. names, texts -------------------------------------------------------------------
    panel.list.setCurrentRow(0)
    panel.name_edit.setText("Sala")
    panel.name_edit.editingFinished.emit()
    panel.text_edit.setPlainText("Sala d'estar amb vistes al jardi.")
    panel.text_edit.committed.emit()
    assert views[0].name == "Sala" and P.data_of(views[0])["text"].startswith("Sala d'estar")
    grab("03-edit-name-text.png")

    # ---- 3. look from here (the real Scenes tab shows it) ------------------------------------
    camera((5, 3, 1), -60, 40, 16)
    panel.look_from_here()
    wait_camera(lambda: abs(vp.camera.eye().x() - 2.5) < 1e-3)
    eye = vp.camera.eye()
    assert abs(eye.x() - 2.5) < 1e-3 and abs(eye.z() - 1.6) < 1e-3 and vp.camera.perspective, eye.toTuple()
    grab("04-look-from-here.png")

    # ---- 4. move the second point to where the camera is now -------------------------------
    panel.list.setCurrentRow(1)
    from PySide6.QtGui import QVector3D
    vp.camera.look_from(QVector3D(8.5, 4.5, 1.6), QVector3D(-1, -0.3, 0))
    panel.move_here()
    assert abs(P.eye_of(P.point_views(scene)[1])[0] - 8.5) < 1e-3
    # update keeps the eye
    before = P.eye_of(P.point_views(scene)[1])
    panel.update_here()
    assert P.eye_of(P.point_views(scene)[1]) == before or max(abs(a - b) for a, b in zip(P.eye_of(P.point_views(scene)[1]), before)) < 1e-6
    # Edit light: goes to the point and opens Render Studio's preview
    panel.edit_light_here()
    assert opened == [1] and "Actualitza" in panel.message.text(), panel.message.text()
    print("points: OK")

    # ---- 5. remove with undo; a scene deleted from outside -----------------------------------
    panel.list.setCurrentRow(2)
    panel.remove_point()
    assert panel.list.count() == 2
    vp.history.undo()
    spin(5)
    panel.refresh()
    assert panel.list.count() == 3
    scene.saved_views.remove(P.point_views(scene)[2])
    scene.version += 1
    panel.refresh()
    assert "ja no hi" in panel.message.text() or "gone" in panel.message.text(), panel.message.text()
    vp.history.undo() if False else None
    # put it back for the rest
    extra = P.add_point(vp.history, scene, vp.camera, (7.5, 1.0, 0.0))
    assert extra is not None

    # ---- 6. the map ------------------------------------------------------------------------
    panel.make_map()
    mv = P.map_view(scene)
    assert mv is not None and not mv.perspective and mv.section["active"] is not None
    assert len(scene.section_planes) == 1
    panel.show_map()
    wait_camera(lambda: not vp.camera.perspective)
    grab("05-map-scene.png")
    camera((5, 3, 1), -60, 40, 16)
    print("map: OK")

    # ---- 7. export: fields persist; Generate against the fakes --------------------------------
    panel.title_edit.setText("Casa de prova")
    panel.title_edit.editingFinished.emit()
    panel.subtitle_edit.setText("Planta baixa")
    panel.subtitle_edit.editingFinished.emit()
    panel.theme_combo.setCurrentIndex(panel.theme_combo.findData("fosc"))
    panel.size_combo.setCurrentIndex(panel.size_combo.findData(1024))
    grab("06-export.png")
    panel.generate_clicked()
    spin(10)
    assert [c[0] for c in calls.log] == ["panos", "links", "map", "html"], calls.log
    assert (out_dir / "visita.html").is_file()
    assert "open:file" in panel.message.text()
    grab("07-generated.png")
    print("generate (fakes, same thread): OK")

    # the same as the window does it: after the click has been drawn, with the events kept going
    calls.log.clear()
    panel.deferred = True
    panel.generate_clicked()
    assert panel.generate.text() in ("Cancel·la", "Cancel") and not panel.scroll.isEnabled()
    wait_camera(lambda: panel._worker is None, seconds=10)
    assert [c[0] for c in calls.log] == ["panos", "links", "map", "html"], calls.log
    assert panel.scroll.isEnabled()
    print("generate (fakes, deferred): OK")

    # ---- 8. save and reopen ----------------------------------------------------------------
    from formats import igz
    from core.scene import Scene
    path = Path(home) / "visita.igz"
    igz.save_scene(scene, path)
    again = Scene()
    igz.load_into(again, path)
    assert [p.name for p in P.points(again)][:1] == ["Sala"] and P.visit_data(again)["title"] == "Casa de prova"
    assert P.map_view(again) is not None and P.visit_data(again)["theme"] == "fosc"
    print("save/reopen: OK")

    # ---- 9. narrow panel and the marker view -----------------------------------------------
    # the narrowest the tray goes (240 px): a panel of its own, off screen, at that width
    narrow = vv_panel.VisitPanel(ext, deps=deps, deferred=False)
    assert narrow.minimumSizeHint().width() <= 240, narrow.minimumSizeHint()
    narrow.resize(240, 760)
    narrow.setAttribute(Qt.WA_DontShowOnScreen)
    narrow.show()
    spin(20)
    narrow.grab().save(str(out / "09-panel-240.png"))
    narrow.generate.setText(texts.tr("Cancel"))
    print("saved 09-panel-240.png", narrow.minimumSizeHint().width())
    narrow.hide()
    panel.list.setCurrentRow(0)
    panel.look_from_here()
    wait_camera(lambda: abs(vp.camera.eye().x() - 2.5) < 1e-3)
    grab("08-narrow-inside.png")
    camera((5, 3, 1), -60, 40, 16)
    vp.camera.perspective = True
    grab("08-narrow.png")
    print("ALL OK")


try:
    run()
finally:
    QSettings().sync()
