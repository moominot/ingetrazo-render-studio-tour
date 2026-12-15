# SPDX-License-Identifier: GPL-3.0-or-later
"""Pictures of the panel at the real tray width (240 px): the tree of zones with maps, the map column on and off, a drag in
progress, the two edit windows; light and dark. Off screen, against a bare application (no IngeTrazo window).

    INGETRAZO_SRC=<IngeTrazo source> QT_QPA_PLATFORM=offscreen python tools/shots_zones.py <folder>
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(ROOT), str(ROOT / "tests")]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)

from PySide6.QtCore import QByteArray, QMimeData, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QPalette  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])
app.setStyle("Fusion")
from PySide6.QtGui import QFont, QFontDatabase  # noqa: E402

FONT = QFont()
for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):       # off screen Qt may find no font at all
    if Path(f).exists():
        fam = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(f))
        if fam:
            FONT = QFont(fam[0], 9)
            app.setFont(FONT)
            break

from fakes import FakeApp, make_deps  # noqa: E402
from visita_virtual import panel as vv_panel, points as P, texts  # noqa: E402
from visita_virtual import labels as L  # noqa: E402
from visita_virtual.dialogs import InfoDialog, LabelDialog, MapPointsDialog, PointDialog, VisitDialog, ZoneDialog  # noqa: E402
from visita_virtual.zone_tree import MIME  # noqa: E402


def palette(dark: bool) -> QPalette:
    p = app.style().standardPalette()
    if dark:
        for role, c in ((QPalette.Window, "#2b2d30"), (QPalette.Base, "#232427"), (QPalette.WindowText, "#e6e6e6"),
                        (QPalette.Text, "#e6e6e6"), (QPalette.Button, "#3a3c40"), (QPalette.ButtonText, "#e6e6e6"),
                        (QPalette.Mid, "#8a8d91"), (QPalette.ToolTipBase, "#3a3c40"), (QPalette.ToolTipText, "#e6e6e6")):
            p.setColor(role, QColor(c))
    return p


def build(dark: bool):
    texts.LANGUAGE = lambda: "ca"
    from views.theme import apply_theme
    apply_theme(app, "dark" if dark else "light")
    app.setFont(FONT)
    fa = FakeApp()
    deps, _ = make_deps()
    panel = vv_panel.VisitPanel(fa, deps=deps, deferred=False)
    panel.settings.save = lambda: None
    cam = fa.viewport.camera
    a = P.add_floor(fa.history, fa.scene, "Planta baixa")
    b = P.add_floor(fa.history, fa.scene, "Primera planta")
    for n, (x, y, z, f) in enumerate([(1, 1, 0, a), (4, 2, 0, a), (7, 2, 0, a), (2, 5, 3, b), (6, 5, 3, b)]):
        P.add_point(fa.history, fa.scene, cam, (x, y, z), None, alt=1.6,
                    name=["Entrada", "Menjador", "Cuina", "Dormitori", "Bany"][n], floor=f)
    P.add_point(fa.history, fa.scene, cam, (9, 9, 0), None, alt=1.6, name="Jardí")          # a point without a zone
    panel.refresh()
    panel.make_zone_map(a)
    panel.tree.select_node("zone", a)
    ids = [P.data_of(v)["id"] for v in P.point_views(fa.scene)]
    panel.toggle_point_on_map(ids[3])                                                         # a point of the other zone, on
    for pos, text, icon in (((3.0, 0.0, 1.5), "Revoc de calç", "material"), ((5.0, 0.0, 1.2), "Finestra al jardí", "window"),
                            ((30.0, 40.0, 1.0), "Sense veure", "star")):
        L.add_label(fa.history, fa.scene, pos, (0, 1, 0), text, icon)
    L.set_visible(fa.history, fa.scene, "e2", False)
    panel._done()
    panel.labels.count()
    panel.tree.select_node("point", ids[1])
    panel.resize(240, 3000)
    panel.setAttribute(Qt.WA_DontShowOnScreen, True)
    panel.show()
    for _ in range(5):
        app.processEvents()
    return panel, fa, a, b


for dark in (False, True):
    panel, fa, a, b = build(dark)
    tag = "fosc" if dark else "clar"
    h = panel.scroll.widget().sizeHint().height()
    panel.resize(240, min(3000, h + 120))
    app.processEvents()
    panel.zones_card.grab().save(str(out / f"zones-{tag}.png"))
    panel.grab().save(str(out / f"tauler-{tag}.png"))
    for b_ in (panel.zone_add, panel.add, panel.labels.add, panel.update_btn, panel.edit_btn, panel.look, panel.show_pts,
               panel.remove, panel.preview_btn, panel.generate):
        assert b_.isVisible() and b_.width() > 20 and not b_.icon().isNull(), b_.toolTip()
    assert panel.scroll.widget().width() <= 240
    # a drag in progress: the line says where the point would land
    tree = panel.tree
    mime = QMimeData()
    mime.setData(MIME, QByteArray(b"point:p1"))
    from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent
    pos = tree.visualItemRect(tree.item_for("point", "p3")).center()
    pos.setY(tree.visualItemRect(tree.item_for("point", "p3")).bottom() - 1)
    tree.dragEnterEvent(QDragEnterEvent(pos, Qt.MoveAction, mime, Qt.LeftButton, Qt.NoModifier))
    tree.dragMoveEvent(QDragMoveEvent(pos, Qt.MoveAction, mime, Qt.LeftButton, Qt.NoModifier))
    tree.grab().save(str(out / f"arrossegant-{tag}.png"))
    tree._hint = None
    views = P.point_views(fa.scene)
    dlg = PointDialog(panel, views[1])
    dlg.resize(300, 480)
    dlg._cycle(dlg.links_list.item(0))
    dlg.grab().save(str(out / f"punt-{tag}.png"))
    zd = ZoneDialog(panel, P.floors(fa.scene)[0])
    zd.grab().save(str(out / f"zona-{tag}.png"))
    menu = panel._zone_map_menu(a)
    menu.grab().save(str(out / f"menu-mapa-{tag}.png"))
    md = MapPointsDialog(panel, a)
    md.resize(300, 380)
    md.grab().save(str(out / f"mapa-manual-{tag}.png"))
    panel.export_card.grab().save(str(out / f"exporta-{tag}.png"))
    vd = VisitDialog(panel)
    vd.grab().save(str(out / f"visita-{tag}.png"))
    idlg = InfoDialog(panel, texts.tr("About the visit"), panel.info_text())
    idlg.grab().save(str(out / f"info-{tag}.png"))
    ld = LabelDialog(panel, L.get(fa.scene, "e1"))
    ld.resize(320, 420)
    ld.grab().save(str(out / f"etiqueta-{tag}.png"))
    panel.tree.select_node("label", [i for i in (f"{x}|e1" for x in (P.data_of(v)["id"] for v in P.point_views(fa.scene))) if panel.tree.item_for("label", i)][0])
    app.processEvents()
    panel.zones_card.grab().save(str(out / f"zones-etiqueta-{tag}.png"))
print("ok", out)
